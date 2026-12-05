# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Retexture kit: export one-object, one-material parts with guides; fit reference images; bring the return back.

Run in Blender with ``--background --factory-startup --python THIS.py -- COMMAND ...``.

export:   --input MODEL.blend --groups GROUPS.json --out-dir NEW_DIR --report NEW.json [--format fbx|glb]
fit-refs: --kit NEW_DIR/kit.json --refs DIR --out-dir NEW_DIR --report NEW.json [--max-change 0.12]
import:   --input MODEL.blend --kit KIT.json --return GROUP=PATH [...] --out NEW.blend --report NEW.json
          [--tol-mm 0.6] [--keep-old-uv]

GROUPS.json: {"groups": {"head": {"objects": ["Head"]}, "lower_body": {"objects": ["Dress#SkirtMat", "Sash"],
"cull_back": false}}}. "Object#Material" takes only the faces of that material.

export writes, per group, <group>/<group>.fbx (or .glb) as ONE object with ONE material: the evaluated shape
in world space (modifiers that change the vertex count, such as an outline Solidify, are switched off), only
the render UV layer (renamed UVMap), and one Principled material with the first base-colour image found.
A service may read only the first image of a part, or treat each material as a separate part. The file is
read back and objects, materials, vertices, faces and UV layers are counted. It also renders, from the front
and back with the same orthographic frame: guide_<view>.png (grey shading with the wireframe, transparent),
guide_<view>_bg.png (the same on a light background, for an image generator) and current_<view>.png (the
current colours, flat light, transparent). kit.json lists the groups, objects and files.

fit-refs fits each <group>_front.png / <group>_back.png in --refs to the guide: the bounding box of the
drawing (thin lines under 9 px removed first) is scaled to the guide's bounding box, separately in x and y.
The picture is not redrawn; only its placement changes. A change larger than --max-change is refused.
Outputs are 2048 px transparent PNGs with the silhouette overlap (IoU) before and after.

import reads each returned file (FBX or GLB). If its frame differs from the sent file (a service may move the
centre to the origin, the bottom to 0 and the longest side to 1), it is fitted back by bounding box, and every
returned vertex is checked against the sent vertices. When the returned UVs equal the sent ones, only the image
changes. Otherwise each face of the model is matched to a returned face (all corners within --tol-mm, normals
agreeing, same corner count) and the UVs are written per loop into a new layer; faces left unmatched take the
centre UV of the nearest returned face. By default the old UV layers are then removed and the new one takes the
old render layer's name, so materials keep working; layers that other materials name are kept with a warning.
--keep-old-uv keeps every old layer and names the new one UVMap_retex. Materials are copied with the returned
image; the shape is never changed (checked).

Inputs are read; results go to new paths only. The numeric core needs numpy only. Exit codes: 0 done without
warnings; 2 done with warnings (several images in a group, too many triangles, unmatched faces, a return that
does not match the sent file, a fit out of range); 1 invalid input, I/O or execution error.
"""

import argparse
import glob
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np


REPORT_SCHEMA = "lida.retexture-kit.report.v1"
TRI_LIMIT = 80000
MERGE_TOL = 1e-5
KEEP_TYPES = {"ARMATURE", "CORRECTIVE_SMOOTH", "SMOOTH", "LAPLACIANSMOOTH", "DATA_TRANSFER", "SHRINKWRAP",
              "DISPLACE", "HOOK", "SURFACE_DEFORM", "MESH_DEFORM", "LATTICE", "CAST", "WARP", "WAVE",
              "SIMPLE_DEFORM", "LAPLACIANDEFORM", "NODES", "UV_PROJECT", "UV_WARP", "NORMAL_EDIT",
              "WEIGHTED_NORMAL", "VERTEX_WEIGHT_EDIT", "VERTEX_WEIGHT_MIX", "VERTEX_WEIGHT_PROXIMITY"}
UNVERIFIED = [
    "how the service handles the file (it may still re-unwrap or treat parts differently)",
    "the colours of the returned image and seams between groups (look at renders)",
    "colour match with parts that were not retextured",
]


# ---------------------------------------------------------------- numeric core

def frame_fit(sent, returned, tol):
    """(scale, offset, moved): identity when the bounding boxes already agree within tol, else fit by box."""
    s = np.asarray(sent, float)
    r = np.asarray(returned, float)
    slo, shi = s.min(0), s.max(0)
    rlo, rhi = r.min(0), r.max(0)
    if np.abs(slo - rlo).max() <= tol and np.abs(shi - rhi).max() <= tol:
        return 1.0, np.zeros(3), False
    k = float((shi - slo).max() / max((rhi - rlo).max(), 1e-12))
    off = (shi + slo) / 2 - (rhi + rlo) / 2 * k
    return k, off, True


def nearest_dist(points, cloud):
    """Distance from each point to the nearest point of cloud (chunked brute force)."""
    P = np.asarray(points, float)
    C = np.asarray(cloud, float)
    out = np.empty(len(P))
    step = max(1, 4000000 // max(len(C), 1))
    for i in range(0, len(P), step):
        d = ((P[i:i + step, None, :] - C[None, :, :]) ** 2).sum(2)
        out[i:i + step] = np.sqrt(d.min(1))
    return out


def face_normal(points):
    P = np.asarray(points, float)
    n = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n += np.cross(a, b)
    return n / max(np.linalg.norm(n), 1e-12)


def match_face(corners, normal, candidates, tol, min_dot=0.5):
    """Pick the candidate face whose corners all lie within tol of ours and whose normal agrees.

    candidates: [(index, corner points (k,3), normal)]. Returns (index, corner order, worst distance) or None.
    """
    Q = np.asarray(corners, float)
    best = None
    for idx, C, nrm in candidates:
        C = np.asarray(C, float)
        if len(C) != len(Q) or float(np.dot(normal, nrm)) < min_dot:
            continue
        d = np.linalg.norm(Q[:, None, :] - C[None, :, :], axis=2)
        order = d.argmin(1)
        worst = float(d[np.arange(len(Q)), order].max())
        if worst <= tol and len(set(order.tolist())) == len(Q) and (best is None or worst < best[2]):
            best = (idx, order, worst)
    return best


def mask_box(mask, thin=9, min_count=3):
    """Bounding box (x0, y0, x1, y1) of a mask after removing lines thinner than `thin` pixels."""
    m = np.asarray(mask, bool)
    if thin > 1:
        m = _dilate(_erode(m, thin), thin)
    cols = np.nonzero(m.sum(0) >= min_count)[0]
    rows = np.nonzero(m.sum(1) >= min_count)[0]
    if not len(cols) or not len(rows):
        return None
    return int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1


def _window(m, size, fn, pad):
    r = size // 2
    a = np.pad(m, ((0, 0), (r, r)), constant_values=pad)
    a = fn(np.lib.stride_tricks.sliding_window_view(a, size, axis=1), axis=2)
    a = np.pad(a, ((r, r), (0, 0)), constant_values=pad)
    return fn(np.lib.stride_tricks.sliding_window_view(a, size, axis=0), axis=2)


def _erode(m, size):
    return _window(m, size, np.min, True)


def _dilate(m, size):
    return _window(m, size, np.max, False)


def resize(img, height, width):
    """Bilinear resample of an (h, w, c) float array (pixel centres aligned)."""
    h, w = img.shape[:2]
    ys = (np.arange(height) + 0.5) * h / height - 0.5
    xs = (np.arange(width) + 0.5) * w / width - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None]
    fx = np.clip(xs - x0, 0, 1)[None, :, None]
    top = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    bottom = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return top * (1 - fy) + bottom * fy


def silhouette(img, threshold=40 / 255):
    """Mask of the drawing: alpha if the image has any transparency, else difference from the corner colour."""
    a = img[:, :, 3]
    if (a < 0.99).any():
        return a > threshold, "alpha"
    corners = np.array([img[0, 0, :3], img[0, -1, :3], img[-1, 0, :3], img[-1, -1, :3]])
    bg = np.median(corners, axis=0)
    return np.abs(img[:, :, :3] - bg).max(2) > threshold, "background colour"


def fit_reference(ref, guide_mask, size=2048, max_change=0.12):
    """Place the drawing's box onto the guide's box. Returns (image, info) or (None, info) if out of range."""
    rmask, how = silhouette(ref)
    gb = mask_box(guide_mask)
    rb = mask_box(rmask)
    if gb is None or rb is None:
        return None, {"error": "empty silhouette"}
    sx = (gb[2] - gb[0]) / (rb[2] - rb[0])
    sy = (gb[3] - gb[1]) / (rb[3] - rb[1])
    info = {"scale_x": round(float(sx), 3), "scale_y": round(float(sy), 3), "mask_from": how}
    if not (1 - max_change < sx < 1 + max_change and 1 - max_change < sy < 1 + max_change):
        info["error"] = "change beyond --max-change"
        return None, info
    crop = ref[rb[1]:rb[3], rb[0]:rb[2]]
    if how != "alpha":
        crop = crop.copy()
        crop[:, :, 3] = rmask[rb[1]:rb[3], rb[0]:rb[2]].astype(float)
    out = np.zeros((size, size, 4))
    out[gb[1]:gb[3], gb[0]:gb[2]] = resize(crop, gb[3] - gb[1], gb[2] - gb[0])
    after = out[:, :, 3] > 40 / 255
    info["iou_before"] = round(float((rmask & guide_mask).sum() / max((rmask | guide_mask).sum(), 1)), 3)
    info["iou_after"] = round(float((after & guide_mask).sum() / max((after | guide_mask).sum(), 1)), 3)
    return out, info


# ---------------------------------------------------------------- Blender adapter

def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command needs Blender Python; the numeric core works in ordinary Python") from error
    return bpy


def _split(entry):
    name, _, mat = entry.partition("#")
    return name, (mat or None)


def _evaluated(bpy, obj):
    """World-space evaluated mesh copy with vertex-count-changing modifiers off (restored afterwards)."""
    off = []
    for m in obj.modifiers:
        if m.type not in KEEP_TYPES and m.show_viewport:
            m.show_viewport = False
            off.append(m)
    try:
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    finally:
        for m in off:
            m.show_viewport = True
        bpy.context.view_layer.update()
    me.transform(obj.matrix_world)
    return me


def _render_layer(me):
    for layer in me.uv_layers:
        if layer.active_render:
            return layer
    return me.uv_layers.active


def _base_image(material):
    if not material or not material.use_nodes:
        return None
    nodes = material.node_tree.nodes
    for n in nodes:
        if n.type == "BSDF_PRINCIPLED":
            links = n.inputs[0].links
            if links and links[0].from_node.type == "TEX_IMAGE" and links[0].from_node.image:
                return links[0].from_node.image
    for n in nodes:
        if n.type == "TEX_IMAGE" and n.image:
            return n.image
    return None


def build_group(bpy, name, entries):
    """One mesh from the group's objects/materials; returns (object, info, warnings)."""
    import bmesh
    bm = bmesh.new()
    images, warnings, parts = [], [], []
    for entry in entries:
        oname, mat = _split(entry)
        obj = bpy.data.objects.get(oname)
        if obj is None or obj.type != "MESH":
            raise ValueError("Mesh not found: " + oname)
        me = _evaluated(bpy, obj)
        if len(me.vertices) != len(obj.data.vertices):
            warnings.append("%s: vertex count changes in evaluation" % oname)
        layer = _render_layer(me)
        if layer is None:
            raise ValueError("%s has no UV layer" % oname)
        for other in [u.name for u in me.uv_layers if u.name != layer.name]:
            me.uv_layers.remove(me.uv_layers[other])
        me.uv_layers[0].name = "UVMap"
        keep = None
        if mat:
            slots = [i for i, m in enumerate(obj.data.materials) if m and m.name == mat]
            if not slots:
                raise ValueError("Material %s not on %s" % (mat, oname))
            keep = set(slots)
        used = {p.material_index for p in me.polygons if keep is None or p.material_index in keep}
        for i in sorted(used):
            img = _base_image(obj.data.materials[i]) if i < len(obj.data.materials) else None
            if img and img.name not in [x.name for x in images]:
                images.append(img)
        if keep is not None:
            tmp = bmesh.new()
            tmp.from_mesh(me)
            bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f.material_index not in keep], context="FACES")
            tmp.to_mesh(me)
            tmp.free()
        for p in me.polygons:
            p.material_index = 0
        parts.append({"entry": entry, "faces": len(me.polygons)})
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    if images:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = images[0]
        nt.links.new(tex.outputs[0], bsdf.inputs[0])
    if len(images) > 1:
        warnings.append("%s uses %d base-colour images (%s); the part carries only the first" % (name, len(images), ", ".join(i.name for i in images)))
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    if tris > TRI_LIMIT:
        warnings.append("%s has %d triangles (some preprocessing stops near %d)" % (name, tris, TRI_LIMIT))
    info = {"parts": parts, "vertices": len(mesh.vertices), "faces": len(mesh.polygons), "triangles": tris,
            "image": images[0].name if images else None}
    return obj, info, warnings


def _import(bpy, path):
    before = set(bpy.data.objects)
    if str(path).lower().endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        bpy.ops.import_scene.fbx(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    return new, meshes


def _read_mesh(objs):
    P, F, U, N, base = [], [], [], [], 0
    image = None
    for o in objs:
        me = o.data
        pts = np.array([tuple(o.matrix_world @ v.co) for v in me.vertices])
        uv = _render_layer(me)
        for p in me.polygons:
            F.append([base + v for v in p.vertices])
            U.append([tuple(uv.data[l].uv) if uv else (0.0, 0.0) for l in p.loop_indices])
        P.append(pts)
        base += len(pts)
        for m in me.materials:
            image = image or _base_image(m)
    P = np.vstack(P) if P else np.zeros((0, 3))
    N = [face_normal(P[f]) for f in F]
    return P, F, U, N, image


def _remove(bpy, objs):
    for o in objs:
        data = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)


def _render(bpy, obj, folder, cull_back):
    from mathutils import Vector
    sc = bpy.context.scene
    hidden = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = o is not obj
    pts = np.array([tuple(v.co) for v in obj.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    size = float(max(hi[0] - lo[0], hi[2] - lo[2])) * 1.12
    wire = obj.copy()
    wire.data = obj.data.copy()
    sc.collection.objects.link(wire)
    wm = wire.modifiers.new("lida_wire", "WIREFRAME")
    wm.thickness, wm.use_even_offset, wm.use_replace = size * 0.0007, False, True
    cd = bpy.data.cameras.new("lida_kit_cam")
    cd.type, cd.ortho_scale, cd.clip_end = "ORTHO", size, size * 20
    cam = bpy.data.objects.new("lida_kit_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("lida_kit_world")
    sh = sc.display.shading
    files = []
    try:
        for view, d in (("front", Vector((0, -1, 0))), ("back", Vector((0, 1, 0)))):
            cam.location = Vector(c) + d * size * 5
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            cull = bool(cull_back and view == "back")
            sh.show_backface_culling = cull
            wire.hide_render = cull
            sh.light, sh.color_type, sh.show_cavity = "STUDIO", "OBJECT", False
            obj.color, wire.color = (0.62, 0.62, 0.62, 1), (0.2, 0.2, 0.2, 1)
            for suffix, transparent in (("", True), ("_bg", False)):
                sc.render.film_transparent = transparent
                sc.world.color = (0.86, 0.86, 0.86)
                sc.render.filepath = str(folder / ("guide_%s%s.png" % (view, suffix)))
                bpy.ops.render.render(write_still=True)
                files.append("guide_%s%s.png" % (view, suffix))
            wire.hide_render = True
            sh.light, sh.color_type = "FLAT", "TEXTURE"
            sc.render.film_transparent = True
            sc.render.filepath = str(folder / ("current_%s.png" % view))
            bpy.ops.render.render(write_still=True)
            files.append("current_%s.png" % view)
    finally:
        bpy.data.objects.remove(wire)
        bpy.data.objects.remove(cam)
        for name, value in hidden.items():
            if name in bpy.data.objects:
                bpy.data.objects[name].hide_render = value
    return files, {"center": [round(float(x), 5) for x in c], "ortho_scale": round(size, 5)}


def run_export(bpy, args, report):
    spec = json.loads(Path(args.groups).read_text(encoding="utf-8")).get("groups")
    if not spec:
        raise ValueError("GROUPS.json has no 'groups'")
    out = Path(args.out_dir).expanduser()
    if out.exists():
        raise ValueError("Refusing to reuse an existing folder: " + out.name)
    out.mkdir()
    warnings, groups, kit = [], {}, {"groups": {}}
    for name, g in spec.items():
        obj, info, w = build_group(bpy, name, g["objects"])
        warnings += w
        folder = out / name
        folder.mkdir()
        ext = "glb" if args.format == "glb" else "fbx"
        path = folder / ("%s.%s" % (name, ext))
        for o in bpy.context.view_layer.objects:
            o.select_set(o is obj)
        bpy.context.view_layer.objects.active = obj
        if ext == "glb":
            bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=False)
        else:
            bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                                     axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE",
                                     use_mesh_modifiers=False, add_leaf_bones=False, path_mode="COPY", embed_textures=True)
        built = np.array([tuple(v.co) for v in obj.data.vertices])
        new, meshes = _import(bpy, path)
        back = {"objects": len(meshes), "materials": sorted({m.name for o in meshes for m in o.data.materials if m}),
                "vertices": sum(len(o.data.vertices) for o in meshes), "faces": sum(len(o.data.polygons) for o in meshes),
                "uv_layers": sorted({u.name for o in meshes for u in o.data.uv_layers})}
        if meshes:
            P = np.vstack([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in meshes])
            back["max_position_diff_mm"] = round(float(nearest_dist(P, built).max()) * 1000, 4)
        _remove(bpy, new)
        if back["objects"] != 1 or len(back["materials"]) != 1:
            warnings.append("%s reads back as %d objects / %d materials" % (name, back["objects"], len(back["materials"])))
        if back["faces"] < info["faces"]:
            warnings.append("%s lost faces on read-back (%d -> %d): look for overlapping or zero-area faces" % (name, info["faces"], back["faces"]))
        files, frame = _render(bpy, obj, folder, g.get("cull_back", False))
        (folder / "frame.json").write_text(json.dumps(frame, indent=1), encoding="utf-8")
        info.update(file=str(path.relative_to(out)).replace("\\", "/"), read_back=back, images=files, frame=frame,
                    size_mb=round(path.stat().st_size / 1e6, 2))
        groups[name] = info
        kit["groups"][name] = {"objects": g["objects"], "sent": info["file"], "cull_back": bool(g.get("cull_back", False))}
        data = obj.data
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(data)
    (out / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False), encoding="utf-8")
    report.update(groups=groups, warnings=warnings, kit="kit.json")
    return 2 if warnings else 0


def _load_image(bpy, path):
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1].astype(float)


def _save_image(bpy, arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("lida_fit", w, h, alpha=True)
    img.pixels.foreach_set(np.clip(arr[::-1], 0, 1).astype(np.float32).ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def run_fit(bpy, args, report):
    kit_path = Path(args.kit).expanduser().resolve()
    kit = json.loads(kit_path.read_text(encoding="utf-8"))
    out = Path(args.out_dir).expanduser()
    if out.exists():
        raise ValueError("Refusing to reuse an existing folder: " + out.name)
    out.mkdir()
    refs = Path(args.refs)
    result, warnings = {}, []
    for name, g in kit["groups"].items():
        folder = (kit_path.parent / g["sent"]).parent if g.get("sent") else kit_path.parent / name
        for view in ("front", "back"):
            ref_path = refs / ("%s_%s.png" % (name, view))
            guide_path = folder / g.get("guide_%s" % view, "guide_%s.png" % view)
            if not ref_path.is_file() or not guide_path.is_file():
                warnings.append("%s %s: missing %s" % (name, view, "reference" if not ref_path.is_file() else "guide"))
                continue
            guide = resize(_load_image(bpy, guide_path), 2048, 2048)
            gmask, _ = silhouette(guide)
            ref = resize(_load_image(bpy, ref_path), 2048, 2048)
            img, info = fit_reference(ref, gmask, 2048, args.max_change)
            if img is None:
                warnings.append("%s %s: %s" % (name, view, info.get("error")))
            else:
                _save_image(bpy, img, out / ("%s_%s.png" % (name, view)))
                if info["mask_from"] != "alpha":
                    warnings.append("%s %s: no transparency; the drawing was found by the background colour" % (name, view))
            result["%s_%s" % (name, view)] = info
    report.update(fits=result, warnings=warnings)
    return 2 if warnings else 0


def _faces_in_scope(obj, mat):
    if not mat:
        return list(range(len(obj.data.polygons)))
    slots = {i for i, m in enumerate(obj.data.materials) if m and m.name == mat}
    return [p.index for p in obj.data.polygons if p.material_index in slots]


def _copy_material(bpy, material, image, uv_name, suffix):
    m = material.copy()
    m.name = material.name + suffix
    nt = m.node_tree
    target = None
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED" and n.inputs[0].links and n.inputs[0].links[0].from_node.type == "TEX_IMAGE":
            target = n.inputs[0].links[0].from_node
    if target is None:
        target = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None)
    if target is None:
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            return m, False
        target = nt.nodes.new("ShaderNodeTexImage")
        nt.links.new(target.outputs[0], bsdf.inputs[0])
    target.image = image
    if uv_name:
        for link in list(target.inputs[0].links):
            nt.links.remove(link)
        node = nt.nodes.new("ShaderNodeUVMap")
        node.uv_map = uv_name
        nt.links.new(node.outputs[0], target.inputs[0])
    return m, True


def run_import(bpy, args, report):
    from mathutils import kdtree, Vector
    kit_path = Path(args.kit).expanduser().resolve()
    kit = json.loads(kit_path.read_text(encoding="utf-8"))["groups"]
    returns = {}
    for item in args.returned:
        name, _, path = item.partition("=")
        p = Path(path)
        if p.is_dir():
            found = sorted(glob.glob(str(p / "*.fbx")) + glob.glob(str(p / "*.glb")))
            if not found:
                raise ValueError("No FBX/GLB in " + p.name)
            p = Path(found[0])
        if name not in kit:
            raise ValueError("Group not in the kit: " + name)
        returns[name] = p
    tol = args.tol_mm / 1000
    warnings, groups = [], {}
    shape0 = {o.name: np.array([tuple(v.co) for v in o.data.vertices]) for o in bpy.data.objects if o.type == "MESH"}
    claims = {}                                   # object -> {face: (worst, group, uvs)}
    scope = {}                                    # object -> set of faces in some group
    for name, path in returns.items():
        g = kit[name]
        sent_path = Path(g["sent"]) if Path(g["sent"]).is_absolute() else kit_path.parent / g["sent"]
        new, meshes = _import(bpy, sent_path)
        SP, SF, SU, _, _ = _read_mesh(meshes)
        _remove(bpy, new)
        new, meshes = _import(bpy, path)
        RP, RF, RU, _, image = _read_mesh(meshes)
        _remove(bpy, new)
        if image is None:
            raise ValueError("No base-colour image in the return of " + name)
        image.name = "%s_retex" % name
        image.pack()
        k, off, moved = frame_fit(SP, RP, tol)
        RP = RP * k + off
        RN = [face_normal(RP[f]) for f in RF]
        dist = nearest_dist(RP, SP)
        info = {"return": path.name, "image": [image.name, image.size[0], image.size[1]], "fitted_frame": moved,
                "scale": round(k, 6), "return_vertex_to_sent_mm": {"max": round(float(dist.max()) * 1000, 4),
                "p99": round(float(np.percentile(dist, 99)) * 1000, 4)}, "objects": {}}
        if np.percentile(dist, 99) > tol:
            warnings.append("%s: the return does not match the sent file (p99 %.2f mm); was it made from another version?" % (name, np.percentile(dist, 99) * 1000))
        C = np.array([RP[f].mean(0) for f in RF])
        kd = kdtree.KDTree(len(C))
        for i, c in enumerate(C):
            kd.insert(Vector(c), i)
        kd.balance()
        same = total = 0
        sent_c = np.array([SP[f].mean(0) for f in SF])
        kds = kdtree.KDTree(len(sent_c))
        for i, c in enumerate(sent_c):
            kds.insert(Vector(c), i)
        kds.balance()
        for i, f in enumerate(RF):
            _, j, d = kds.find(Vector(C[i]))
            if d <= tol and len(SF[j]) == len(f):
                order = [int(np.argmin([np.linalg.norm(SP[w] - RP[v]) for w in SF[j]])) for v in f]
                total += len(f)
                same += sum(np.abs(np.array(RU[i][a]) - np.array(SU[j][order[a]])).max() < 1e-4 for a in range(len(f)))
        uv_same = same / max(total, 1)
        info["uv_kept_ratio"] = round(uv_same, 5)
        info["uv"] = "kept as sent" if uv_same >= 0.999 else "re-unwrapped"
        for entry in g["objects"]:
            oname, mat = _split(entry)
            obj = bpy.data.objects.get(oname)
            if obj is None:
                warnings.append("%s: object %s not found" % (name, oname))
                continue
            me = _evaluated(bpy, obj)
            if len(me.polygons) != len(obj.data.polygons):
                bpy.data.meshes.remove(me)
                warnings.append("%s: %s changes face count in evaluation; skipped" % (name, oname))
                continue
            P = np.array([tuple(v.co) for v in me.vertices])
            faces = _faces_in_scope(obj, mat)
            scope.setdefault(oname, set()).update(faces)
            cl = claims.setdefault(oname, {})
            matched = 0
            for fi in faces:
                vs = list(me.polygons[fi].vertices)
                Q = P[vs]
                cands = [(j, RP[RF[j]], RN[j]) for _, j, d in kd.find_n(Vector(Q.mean(0)), 8) if d <= tol * 2]
                m = match_face(Q, face_normal(Q), cands, tol)
                if m is None:
                    continue
                j, order, worst = m
                matched += 1
                if fi not in cl or worst < cl[fi][0]:
                    cl[fi] = (worst, name, [RU[j][o] for o in order], uv_same >= 0.999)
            for fi in faces:
                if fi not in cl:
                    _, j, _ = kd.find(Vector(P[list(me.polygons[fi].vertices)].mean(0)))
                    cl.setdefault(-1 - fi, (None, name, [tuple(np.mean(RU[j], axis=0))] * len(me.polygons[fi].vertices), uv_same >= 0.999))
            info["objects"][oname] = {"faces_in_scope": len(faces), "matched": matched,
                                      "matched_ratio": round(matched / max(len(faces), 1), 5)}
            bpy.data.meshes.remove(me)
        groups[name] = info
    objects = {}
    for oname, cl in claims.items():
        obj = bpy.data.objects[oname]
        me = obj.data
        names = sorted({v[1] for v in cl.values()})
        uv_change = any(not v[3] for v in cl.values())
        old_render = _render_layer(me)
        old_names = [u.name for u in me.uv_layers]
        new_name = "UVMap_retex" if args.keep_old_uv else "lida_retex_tmp"
        filled = 0
        if uv_change:
            layer = me.uv_layers.new(name=new_name, do_init=True)
            for p in me.polygons:
                hit = cl.get(p.index)
                if hit is None and (-1 - p.index) in cl:
                    hit = cl[-1 - p.index]
                    filled += 1
                if hit is None or hit[3]:
                    continue
                for li, uv in zip(p.loop_indices, hit[2]):
                    layer.data[li].uv = uv
        group_of = {}
        for fi in scope.get(oname, ()):
            hit = cl.get(fi) or cl.get(-1 - fi)
            group_of[fi] = hit[1]
        by_slot = {}
        for fi, gname in group_of.items():
            by_slot.setdefault(me.polygons[fi].material_index, set()).add(gname)
        uv_for_nodes = new_name if (uv_change and args.keep_old_uv) else None
        changed = []
        for slot, gnames in sorted(by_slot.items()):
            src = me.materials[slot] if slot < len(me.materials) else None
            if src is None:
                continue
            others = any(p.material_index == slot and p.index not in group_of for p in me.polygons)
            for k, gname in enumerate(sorted(gnames)):
                img = bpy.data.images["%s_retex" % gname]
                mat, ok = _copy_material(bpy, src, img, uv_for_nodes, "_retex_" + gname)
                if not ok:
                    warnings.append("%s: material %s has no Principled BSDF; image not set" % (oname, src.name))
                if k == 0 and not others:
                    me.materials[slot] = mat
                else:
                    me.materials.append(mat)
                    idx = len(me.materials) - 1
                    for fi, gn in group_of.items():
                        if gn == gname and me.polygons[fi].material_index == slot:
                            me.polygons[fi].material_index = idx
                    warnings.append("%s: slot %d is shared, so a slot was appended (check outline material offsets)" % (oname, slot))
                changed.append(mat.name)
        kept = []
        if uv_change and not args.keep_old_uv:
            referenced = set()
            for m in bpy.data.materials:
                if m.use_nodes and m.users and m.name not in changed:
                    for n in m.node_tree.nodes:
                        if n.type == "UVMAP" and n.uv_map:
                            referenced.add(n.uv_map)
                        if n.type == "NORMAL_MAP" and n.uv_map:
                            referenced.add(n.uv_map)
            render_name = old_render.name if old_render else "UVMap"
            for nm in old_names:
                if nm != render_name and nm in referenced:
                    kept.append(nm)
                    continue
                me.uv_layers.remove(me.uv_layers[nm])
            me.uv_layers[new_name].name = render_name
            if kept:
                warnings.append("%s: kept UV layers named by other materials: %s" % (oname, ", ".join(kept)))
            final = render_name
        else:
            final = new_name if uv_change else (old_render.name if old_render else None)
        if uv_change:
            me.uv_layers[final].active = True
            me.uv_layers[final].active_render = True
        unmatched = sum(1 for fi in scope.get(oname, ()) if fi not in cl)
        if unmatched and uv_change:
            warnings.append("%s: %d faces had no matching returned face and took the nearest face's centre UV" % (oname, unmatched))
        objects[oname] = {"groups": names, "uv_changed": uv_change, "unmatched_filled": unmatched,
                          "uv_layers_before": old_names, "uv_layers_after": [u.name for u in me.uv_layers],
                          "render_uv": final, "materials": [m.name if m else None for m in me.materials]}
    moved = max((float(np.abs(np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices]) - p).max()) if len(p) else 0.0)
                for n, p in shape0.items() if n in bpy.data.objects)
    if moved > 0:
        raise RuntimeError("A vertex moved during import (%.6f m)" % moved)
    report.update(groups=groups, objects=objects, warnings=warnings, tol_mm=args.tol_mm, max_vertex_move_m=moved)
    return 2 if warnings else 0


# ---------------------------------------------------------------- CLI

def _new_output(path):
    path = Path(path).expanduser()
    if path.exists() or path.is_symlink():
        raise ValueError("Refusing to overwrite an existing output: " + path.name)
    path = path.resolve()
    if not path.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    return path


def _file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_report(path, report):
    with Path(path).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, indent=2, ensure_ascii=False, allow_nan=False)
        output.write("\n")


def _save_candidate(bpy, path):
    """Blender writes an owned temporary copy; the final file is created exclusively (never overwritten)."""
    descriptor, temporary = tempfile.mkstemp(prefix=".lida-retexture-kit-", suffix=".blend", dir=path.parent)
    os.close(descriptor)
    temporary = Path(temporary)
    temporary.unlink()
    try:
        result = bpy.ops.wm.save_as_mainfile(filepath=str(temporary), check_existing=False, compress=True, copy=True)
        if result != {"FINISHED"} or not temporary.is_file():
            raise RuntimeError("Blender did not save the candidate")
        with temporary.open("rb") as source, path.open("xb") as output:
            shutil.copyfileobj(source, output)
    finally:
        if temporary.exists():
            temporary.unlink()


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    e = commands.add_parser("export")
    e.add_argument("--input", required=True, type=Path)
    e.add_argument("--groups", required=True, type=Path)
    e.add_argument("--out-dir", required=True, type=Path)
    e.add_argument("--report", required=True, type=Path)
    e.add_argument("--format", choices=("fbx", "glb"), default="fbx")
    f = commands.add_parser("fit-refs")
    f.add_argument("--kit", required=True, type=Path)
    f.add_argument("--refs", required=True, type=Path)
    f.add_argument("--out-dir", required=True, type=Path)
    f.add_argument("--report", required=True, type=Path)
    f.add_argument("--max-change", type=float, default=0.12)
    i = commands.add_parser("import")
    i.add_argument("--input", required=True, type=Path)
    i.add_argument("--kit", required=True, type=Path)
    i.add_argument("--return", dest="returned", action="append", required=True, help="GROUP=PATH (file or folder)")
    i.add_argument("--out", required=True, type=Path)
    i.add_argument("--report", required=True, type=Path)
    i.add_argument("--tol-mm", type=float, default=0.6)
    i.add_argument("--keep-old-uv", action="store_true")
    return parser


def _safe_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass


def _clean_argv(argv):
    return [text.rstrip("\r\n") if isinstance(text, str) else text for text in argv]


def main(argv=None):
    _safe_console()
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = _parser().parse_args(_clean_argv(argv))
    report_path = None
    try:
        report_path = _new_output(args.report)
        out_path = _new_output(args.out) if args.command == "import" else None
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        report = {"schema": REPORT_SCHEMA, "command": args.command, "unverified": UNVERIFIED}
        source = before = None
        if args.command in ("export", "import"):
            source = args.input.expanduser().resolve()
            if not source.is_file() or source.suffix.lower() != ".blend":
                raise ValueError("Input must be an existing .blend file")
            before = _file_hash(source)
            bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
            report["input"] = {"name": source.name, "sha256": before}
        if args.command == "export":
            code = run_export(bpy, args, report)
        elif args.command == "fit-refs":
            code = run_fit(bpy, args, report)
        else:
            code = run_import(bpy, args, report)
            _save_candidate(bpy, out_path)
            report["out"] = out_path.name
        if source is not None:
            if _file_hash(source) != before:
                raise RuntimeError("Input SHA changed during command")
            report["input"]["unchanged_after_command"] = True
        report["status"] = "warning" if code == 2 else "ok"
        report["exit_code"] = code
        _write_report(report_path, report)
        print(json.dumps({"command": args.command, "status": report["status"], "warnings": len(report.get("warnings", [])),
                          "report": report_path.name, "exit_code": code}, ensure_ascii=False))
        return code
    except Exception as error:
        report = {"schema": REPORT_SCHEMA, "command": getattr(args, "command", None), "status": "error",
                  "error_type": type(error).__name__, "message": str(error)}
        if report_path is not None and not report_path.exists():
            try:
                _write_report(report_path, report)
            except OSError:
                pass
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
