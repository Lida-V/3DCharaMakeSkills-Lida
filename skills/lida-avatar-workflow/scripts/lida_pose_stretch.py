# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Pose the whole body, count stretched edges per object, and smooth weights only around them.

Run in Blender with ``--background --factory-startup --python THIS.py -- COMMAND ...``.

check:  --input MODEL.blend --report NEW.json [--poses POSES.json] [--humanoid MAP.json] [--rig NAME]
        [--objects A,B] [--render-dir NEW_DIR]
smooth: --input MODEL.blend --out NEW.blend --report NEW.json (--seeds-report CHECK.json --pose NAME [--pose ...]
        | --seeds SEEDS.json) [--poses POSES.json] [--humanoid MAP.json] [--rig NAME] [--objects A,B]
        [--rings 3] [--iterations 6]

Poses (POSES.json): {"poses": {"name": [{"bone": "J_Bip_L_UpperArm", "axis": [0, 1, 0], "deg": 60},
{"chain": "J_Sec_Hair_", "axis": [1, 0, 0], "deg": -10}, ...]}}. Each step turns a bone about a world axis
through the bone's head; "chain" turns every bone of each chain named <prefix>..._<n> by the same angle.
A bone written "@leftUpperArm" is looked up in the humanoid map (MAP.json: {"human_bones": {vrm name: bone}}
or a flat dict). Without POSES.json a built-in set (arms down, head turn and tilt, legs, spine) is used,
which needs the humanoid map; it assumes the model faces -Y with +Z up.

For every pose and object the report gives:
- edges_out: edges whose length ratio to rest is above 1.6 or below 0.5 (edges shorter than 0.5 mm skipped);
- long_edges: edges that changed by 10 mm or more and are above 1.5 or below 0.6 of rest;
- the largest ratio, the largest vertex movement, and where the stretched edges gather (6 cm cells) with
  the strongest bone at each end of one edge per cell;
- long_verts: the vertices at both ends of the long edges (the seeds for ``smooth``).

smooth grows the seeds by --rings edge rings, then --iterations times mixes each selected vertex's weights
half-and-half with the mean of its neighbours. Vertices at the same position (split seams) are averaged
together every time so a seam does not open. Weights below 0.01 are dropped and the rows renormalised.
Only vertex groups named after armature bones are touched. With poses available it counts every pose
before and after and warns when any object gets worse in any pose; check other poses before adopting.

Modifiers after the Armature modifier that change the vertex count (an outline Solidify, for example) are
switched off while measuring and restored before saving. The numeric core needs numpy only. Inputs are
read; results go to new paths only. Exit codes: 0 nothing stretched (check) or no pose got worse (smooth);
2 stretched edges found, a pose got worse, or other warnings; 1 invalid input, I/O or execution error.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np


REPORT_SCHEMA = "lida.pose-stretch.report.v1"
RATIO_OUT = (0.5, 1.6)
LONG = (0.010, 0.6, 1.5)
MIN_EDGE = 0.0005
CELL = 0.06
MERGE = 0.00005
CUT = 0.01
UNVERIFIED = [
    "whether the stretched places look broken (look at posed images, especially from the back and below)",
    "poses outside the listed ones and the spring simulation",
    "playback in the target application",
]
DEFAULT_POSES = {
    "arms_down": [{"bone": "@leftUpperArm", "axis": [0, 1, 0], "deg": 60}, {"bone": "@rightUpperArm", "axis": [0, 1, 0], "deg": -60},
                  {"bone": "@leftLowerArm", "axis": [0, 0, 1], "deg": -50}, {"bone": "@rightLowerArm", "axis": [0, 0, 1], "deg": 50}],
    "head_turn": [{"bone": "@neck", "axis": [0, 0, 1], "deg": 20}, {"bone": "@head", "axis": [0, 0, 1], "deg": 30},
                  {"bone": "@head", "axis": [1, 0, 0], "deg": 15}],
    "head_tilt": [{"bone": "@neck", "axis": [0, 1, 0], "deg": 12}, {"bone": "@head", "axis": [0, 1, 0], "deg": 15},
                  {"bone": "@head", "axis": [1, 0, 0], "deg": -20}],
    "legs": [{"bone": "@leftUpperLeg", "axis": [1, 0, 0], "deg": -40}, {"bone": "@leftLowerLeg", "axis": [1, 0, 0], "deg": 50},
             {"bone": "@rightUpperLeg", "axis": [1, 0, 0], "deg": 15}],
    "spine": [{"bone": "@spine", "axis": [1, 0, 0], "deg": 20}, {"bone": "@chest", "axis": [0, 0, 1], "deg": 20}],
}
DEFORM_TYPES = {"ARMATURE", "CORRECTIVE_SMOOTH", "SMOOTH", "LAPLACIANSMOOTH", "DATA_TRANSFER", "SHRINKWRAP",
                "DISPLACE", "HOOK", "SURFACE_DEFORM", "MESH_DEFORM", "LATTICE", "CAST", "WARP", "WAVE",
                "SIMPLE_DEFORM", "LAPLACIANDEFORM"}


# ---------------------------------------------------------------- numeric core

def edge_lengths(points, edges):
    P = np.asarray(points, float)
    E = np.asarray(edges, int).reshape(-1, 2)
    return np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)


def classify(rest_len, posed_len, ratio_out=RATIO_OUT, long=LONG, min_edge=MIN_EDGE):
    """(ratio, out mask, long mask). out ignores edges shorter than min_edge at rest."""
    l0 = np.asarray(rest_len, float)
    l1 = np.asarray(posed_len, float)
    ratio = l1 / np.maximum(l0, 1e-9)
    out = (l0 > min_edge) & ((ratio > ratio_out[1]) | (ratio < ratio_out[0]))
    change, lo, hi = long
    longm = (np.abs(l1 - l0) > change) & ((ratio > hi) | (ratio < lo))
    return ratio, out, longm


def cells(rest_points, edges, mask, size=CELL):
    """{cell key: [edge indices]} for the masked edges, by the midpoint of the rest edge."""
    P = np.asarray(rest_points, float)
    E = np.asarray(edges, int).reshape(-1, 2)
    out = {}
    for e in np.where(mask)[0]:
        key = tuple(int(x) for x in np.floor((P[E[e, 0]] + P[E[e, 1]]) / 2 / size))
        out.setdefault(key, []).append(int(e))
    return out


def merge_groups(points, tolerance=MERGE):
    """Index of the coincident-position group of each vertex, and the group sizes."""
    key = np.round(np.asarray(points, float) / tolerance).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    return inv, np.bincount(inv).astype(float)


def grow(selected, edges, rings, inv):
    sel = np.asarray(selected, bool).copy()
    E = np.asarray(edges, int).reshape(-1, 2)
    for _ in range(rings):
        nxt = sel.copy()
        nxt[E[sel[E[:, 0]], 1]] = True
        nxt[E[sel[E[:, 1]], 0]] = True
        sel = np.bincount(inv, nxt.astype(float))[inv] > 0
    return sel


def smooth_weights(weights, edges, points, seeds, rings=3, iterations=6, columns=None, cut=CUT, tolerance=MERGE):
    """Mix the weights of the grown seed region with their neighbours; returns (new weights, selected mask).

    columns limits the mixing to those weight columns (deforming bones); others are left as they are.
    """
    W0 = np.asarray(weights, float)
    n = len(W0)
    cols = np.arange(W0.shape[1]) if columns is None else np.asarray(columns, int)
    W = W0[:, cols].copy()
    E = np.asarray(edges, int).reshape(-1, 2)
    inv, cnt = merge_groups(points, tolerance)
    sel = np.zeros(n, bool)
    sel[np.asarray(list(seeds), int)] = True
    sel = grow(sel, E, rings, inv)
    deg = np.bincount(E.ravel(), minlength=n).astype(float)
    for _ in range(iterations):
        S = np.zeros_like(W)
        np.add.at(S, E[:, 0], W[E[:, 1]])
        np.add.at(S, E[:, 1], W[E[:, 0]])
        A = S / np.maximum(deg, 1)[:, None]
        W[sel] = 0.5 * W[sel] + 0.5 * A[sel]
        G = np.zeros((len(cnt), W.shape[1]))
        np.add.at(G, inv, W)
        G /= cnt[:, None]
        W[sel] = G[inv][sel]
    W[W < cut] = 0
    W[sel] /= np.maximum(W[sel].sum(1, keepdims=True), 1e-9)
    out = W0.copy()
    out[np.ix_(sel, cols)] = W[sel]
    return out, sel


def chain_bones(bone_names, prefix):
    chains = {}
    for name in bone_names:
        if not name.startswith(prefix):
            continue
        base, _, num = name.rpartition("_")
        if num.isdigit():
            chains.setdefault(base, []).append(name)
    return [sorted(v, key=lambda x: int(x.rpartition("_")[2])) for _, v in sorted(chains.items())]


def resolve_steps(steps, bone_names, humanoid):
    """Expand chains and @humanoid names; returns ([(bone, axis, deg)], [warnings])."""
    out, warnings = [], []
    names = set(bone_names)
    for step in steps:
        axis = tuple(float(x) for x in step["axis"])
        deg = float(step["deg"])
        if "chain" in step:
            found = chain_bones(bone_names, step["chain"])
            if not found:
                warnings.append("no chain bones for prefix %s" % step["chain"])
            out += [(b, axis, deg) for c in found for b in c]
            continue
        bone = step["bone"]
        if bone.startswith("@"):
            mapped = (humanoid or {}).get(bone[1:])
            if not mapped:
                warnings.append("humanoid bone not mapped: %s" % bone[1:])
                continue
            bone = mapped
        if bone not in names:
            warnings.append("bone not found: %s" % bone)
            continue
        out.append((bone, axis, deg))
    return out, warnings


# ---------------------------------------------------------------- Blender adapter

def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command needs Blender Python; the numeric core works in ordinary Python") from error
    return bpy


class Scene:
    def __init__(self, bpy, rig, objects):
        self.bpy, self.rig, self.objects = bpy, rig, objects
        self.disabled = []
        self.edges = {o.name: np.array([e.vertices[:] for e in o.data.edges], int).reshape(-1, 2) for o in objects}
        rig.data.pose_position = "POSE"
        self.saved_pose = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        for o in objects:
            seen = False
            for m in o.modifiers:
                if m.type == "ARMATURE":
                    seen = True
                elif seen and m.type not in DEFORM_TYPES and m.show_viewport:
                    m.show_viewport = False
                    self.disabled.append(m)
        self.reset()
        self.rest = {o.name: self.points(o) for o in objects}

    def restore(self):
        for m in self.disabled:
            m.show_viewport = True
        for b in self.rig.pose.bones:
            b.matrix_basis = self.saved_pose[b.name]
        self.bpy.context.view_layer.update()

    def reset(self):
        from mathutils import Matrix
        for b in self.rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        self.bpy.context.view_layer.update()

    def points(self, obj):
        dg = self.bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            if len(me.vertices) != len(obj.data.vertices):
                return None
            P = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", P)
        finally:
            ev.to_mesh_clear()
        P = P.reshape(-1, 3)
        M = np.array(obj.matrix_world)
        return P @ M[:3, :3].T + M[:3, 3]

    def pose(self, steps):
        from mathutils import Matrix, Vector
        self.reset()
        inv = self.rig.matrix_world.to_3x3().inverted()
        for bone, axis, deg in steps:
            pb = self.rig.pose.bones[bone]
            M = pb.matrix.copy()
            h = M.translation.copy()
            ax = (inv @ Vector(axis)).normalized()
            pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h) @ M
            self.bpy.context.view_layer.update()


def _strongest(obj, vi):
    names = [g.name for g in obj.vertex_groups]
    best = max(((g.weight, names[g.group]) for g in obj.data.vertices[vi].groups), default=(0.0, "-"))
    return [best[1], round(float(best[0]), 3)]


def measure(scene, poses, keep_edges=False):
    result = {}
    for name, steps in poses.items():
        scene.pose(steps)
        per = {}
        for o in scene.objects:
            R = scene.rest[o.name]
            P = scene.points(o)
            E = scene.edges[o.name]
            if R is None or P is None or not len(E):
                continue
            ratio, out, longm = classify(edge_lengths(R, E), edge_lengths(P, E))
            if not (out.any() or longm.any()):
                continue
            entry = {"edges_out": int(out.sum()), "long_edges": int(longm.sum()),
                     "max_ratio": round(float(ratio[edge_lengths(R, E) > MIN_EDGE].max()), 2),
                     "moved_max_mm": round(float(np.linalg.norm(P - R, axis=1).max()) * 1000, 1)}
            groups = cells(R, E, out | longm)
            top = []
            for key, es in sorted(groups.items(), key=lambda t: -len(t[1]))[:8]:
                e = max(es, key=lambda k: ratio[k])
                top.append({"center_m": [round((k + 0.5) * CELL, 2) for k in key], "edges": len(es),
                            "max_ratio": round(float(ratio[es].max()), 2),
                            "ends": [_strongest(o, int(E[e, 0])), _strongest(o, int(E[e, 1]))]})
            entry["where"] = top
            entry["long_verts"] = sorted({int(v) for v in E[longm].ravel()})
            if keep_edges:
                entry["_posed"] = P
                entry["_long"] = np.where(longm)[0]
            per[o.name] = entry
        result[name] = per
    scene.reset()
    return result


def _render(bpy, scene, poses, measured, folder):
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling = "STUDIO", "OBJECT", False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 900, 1100
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.color = (0.78, 0.8, 0.84, 1)
    cd = bpy.data.cameras.new("lida_pose_cam")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("lida_pose_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    curve_data = bpy.data.curves.new("lida_pose_long", "CURVE")
    curve_data.dimensions, curve_data.bevel_depth = "3D", 0.0025
    curve = bpy.data.objects.new("lida_pose_long", curve_data)
    curve.color = (0.85, 0.1, 0.15, 1)
    sc.collection.objects.link(curve)
    images = []
    for name, steps in poses.items():
        scene.pose(steps)
        curve_data.splines.clear()
        pts = []
        for o in scene.objects:
            P = scene.points(o)
            if P is None:
                continue
            pts.append(P)
            entry = measured.get(name, {}).get(o.name)
            if not entry:
                continue
            E = scene.edges[o.name]
            R = scene.rest[o.name]
            _, _, longm = classify(edge_lengths(R, E), edge_lengths(P, E))
            for e in np.where(longm)[0][:3000]:
                s = curve_data.splines.new("POLY")
                s.points.add(1)
                for k in range(2):
                    x, y, z = P[E[e, k]]
                    s.points[k].co = (x, y, z, 1)
        allp = np.vstack(pts)
        lo, hi = allp.min(0), allp.max(0)
        c = (lo + hi) / 2
        size = float((hi - lo).max()) * 1.08
        cd.ortho_scale = size
        for view, direction in (("front", (0, -1, 0)), ("left", (1, 0, 0)), ("back", (0, 1, 0))):
            d = Vector(direction)
            cam.location = Vector(c) + d * size * 3
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            cd.clip_end = size * 8
            path = folder / ("%s_%s.png" % (name, view))
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            images.append(path.name)
    scene.reset()
    return images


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
    descriptor, temporary = tempfile.mkstemp(prefix=".lida-pose-stretch-", suffix=".blend", dir=path.parent)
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


def _load_poses(args, bone_names):
    humanoid = None
    if args.humanoid:
        data = json.loads(Path(args.humanoid).read_text(encoding="utf-8"))
        humanoid = data.get("human_bones", data)
    if args.poses:
        raw = json.loads(Path(args.poses).read_text(encoding="utf-8")).get("poses")
        if not raw:
            raise ValueError("POSES.json has no 'poses'")
    elif humanoid:
        raw = DEFAULT_POSES
    else:
        return None, []
    poses, warnings = {}, []
    for name, steps in raw.items():
        poses[name], w = resolve_steps(steps, bone_names, humanoid)
        warnings += ["%s: %s" % (name, x) for x in w]
    return poses, warnings


def _objects(bpy, rig, names):
    if names:
        out = []
        for n in names.split(","):
            o = bpy.data.objects.get(n)
            if o is None or o.type != "MESH":
                raise ValueError("Mesh not found: " + n)
            out.append(o)
        return out
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
            and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]


def _strip(measured):
    return {p: {o: {k: v for k, v in e.items() if not k.startswith("_")} for o, e in per.items()} for p, per in measured.items()}


def _totals(measured):
    return {p: {o: {"edges_out": e["edges_out"], "long_edges": e["long_edges"]} for o, e in per.items()} for p, per in measured.items()}


def run_check(bpy, rig, args, report):
    poses, warnings = _load_poses(args, [b.name for b in rig.data.bones])
    if poses is None:
        raise ValueError("Give --poses, or --humanoid for the built-in poses")
    objects = _objects(bpy, rig, args.objects)
    scene = Scene(bpy, rig, objects)
    try:
        for o in objects:
            if scene.rest[o.name] is None:
                warnings.append("%s: vertex count changes in evaluation; skipped" % o.name)
        measured = measure(scene, poses)
        if args.render_dir:
            folder = Path(args.render_dir).expanduser()
            if folder.exists():
                raise ValueError("Refusing to reuse an existing render folder: " + folder.name)
            folder.mkdir(parents=False)
            report["images"] = _render(bpy, scene, poses, measured, folder)
    finally:
        scene.restore()
    found = any(e["edges_out"] or e["long_edges"] for per in measured.values() for e in per.values())
    report.update(poses=_strip(measured), objects=[o.name for o in objects], warnings=warnings,
                  thresholds={"ratio_out": RATIO_OUT, "long_change_m": LONG[0], "long_ratio": LONG[1:]})
    return 2 if (found or warnings) else 0


def run_smooth(bpy, rig, args, report):
    if args.seeds:
        seeds = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    elif args.seeds_report and args.pose:
        source = json.loads(Path(args.seeds_report).read_text(encoding="utf-8"))
        seeds = {}
        for p in args.pose:
            if p not in source.get("poses", {}):
                raise ValueError("Pose not in the seeds report: " + p)
            for obj, e in source["poses"][p].items():
                seeds.setdefault(obj, set()).update(e.get("long_verts", []))
        seeds = {k: sorted(v) for k, v in seeds.items()}
    else:
        raise ValueError("Give --seeds, or --seeds-report with --pose")
    poses, warnings = _load_poses(args, [b.name for b in rig.data.bones])
    objects = _objects(bpy, rig, args.objects)
    scene = Scene(bpy, rig, objects) if poses else None
    try:
        before = measure(scene, poses) if poses else None
        changes = {}
        bones = {b.name for b in rig.data.bones}
        for name, ids in seeds.items():
            o = bpy.data.objects.get(name)
            if o is None or o.type != "MESH":
                warnings.append("seed object not found: %s" % name)
                continue
            if not ids:
                continue
            me = o.data
            names = [g.name for g in o.vertex_groups]
            W = np.zeros((len(me.vertices), len(names)))
            for v in me.vertices:
                for g in v.groups:
                    W[v.index, g.group] = g.weight
            cols = [j for j, n in enumerate(names) if n in bones]
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            E = np.array([e.vertices[:] for e in me.edges], int).reshape(-1, 2)
            new, sel = smooth_weights(W, E, co.reshape(-1, 3), ids, args.rings, args.iterations, cols)
            for i in np.where(sel)[0]:
                for j in cols:
                    w = new[i, j]
                    if w > 0:
                        o.vertex_groups[j].add([int(i)], float(w), "REPLACE")
                    elif W[i, j] > 0:
                        o.vertex_groups[j].remove([int(i)])
            changes[name] = {"seeds": len(ids), "changed_vertices": int(sel.sum()),
                             "max_weight_change": round(float(np.abs(new - W).max()), 3)}
        if scene:
            scene.restore()
            scene = Scene(bpy, rig, objects)
            after = measure(scene, poses)
            tb, ta = _totals(before), _totals(after)
            worse = []
            for p in poses:
                for o in objects:
                    b = tb[p].get(o.name, {"edges_out": 0, "long_edges": 0})
                    a = ta[p].get(o.name, {"edges_out": 0, "long_edges": 0})
                    if a["long_edges"] > b["long_edges"] or a["edges_out"] > b["edges_out"]:
                        worse.append("%s / %s: %s -> %s" % (p, o.name, b, a))
            report["recount"] = {"before": tb, "after": ta, "worse": worse}
            warnings += ["got worse: " + w for w in worse]
        else:
            warnings.append("no poses given; nothing was recounted")
    finally:
        if scene:
            scene.restore()
    report.update(changes=changes, warnings=warnings, rings=args.rings, iterations=args.iterations)
    return 2 if warnings else 0


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "smooth"):
        sub = commands.add_parser(name)
        sub.add_argument("--input", required=True, type=Path)
        sub.add_argument("--report", required=True, type=Path)
        sub.add_argument("--rig", default=None, help="armature object name (default: the only armature)")
        sub.add_argument("--poses", type=Path)
        sub.add_argument("--humanoid", type=Path)
        sub.add_argument("--objects", default=None, help="comma-separated meshes (default: visible meshes on the rig)")
        if name == "check":
            sub.add_argument("--render-dir", type=Path)
        else:
            sub.add_argument("--out", required=True, type=Path)
            sub.add_argument("--seeds", type=Path)
            sub.add_argument("--seeds-report", type=Path)
            sub.add_argument("--pose", action="append")
            sub.add_argument("--rings", type=int, default=3)
            sub.add_argument("--iterations", type=int, default=6)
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
        out_path = _new_output(args.out) if args.command == "smooth" else None
        source = args.input.expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".blend":
            raise ValueError("Input must be an existing .blend file")
        before = _file_hash(source)
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
        rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        rig = bpy.data.objects.get(args.rig) if args.rig else (rigs[0] if len(rigs) == 1 else None)
        if rig is None or rig.type != "ARMATURE":
            raise ValueError("Armature not found; give --rig")
        report = {"schema": REPORT_SCHEMA, "command": args.command,
                  "input": {"name": source.name, "sha256": before}, "rig": rig.name, "unverified": UNVERIFIED}
        code = run_check(bpy, rig, args, report) if args.command == "check" else run_smooth(bpy, rig, args, report)
        if out_path is not None:
            _save_candidate(bpy, out_path)
            report["out"] = out_path.name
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
