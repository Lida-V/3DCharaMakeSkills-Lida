# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Bring the bones and weights of an auto-rig return (for example Tripo's VRM 1.0 FBX) into your own model.

Run in Blender with ``--background --factory-startup --python THIS.py -- COMMAND ...``.

inspect:      --returned RETURN.fbx --sent SENT.fbx --report NEW.json [--branch-share 0.02]
apply:        --input MODEL.blend --returned RETURN.fbx --sent SENT.fbx --map MAP.json --out NEW.blend --report NEW.json
rigid-follow: --input MODEL.blend --rig Armature --bone Head --object Face [--object Hair ...] --report NEW.json
              [--below 0.08] [--band 0.02]
bands:        --input MODEL.blend --object Hair [--object Body@SleeveMaterial ...] --report NEW.json [--step 0.02]

An auto-rig service often returns the model scaled to a height of 1 and centred, with the part names and
vertex order you sent. ``inspect`` fits the return back onto the FBX you sent (one uniform scale, the x/y
centre and the floor), checks whether each part kept its vertex order, lists the bones, and for each part
names the bone that carries most of its weight and the share of weight on bones outside that bone's
branch (for example shoulder or arm weight on hair). ``apply`` opens your model, imports the return,
moves the armature onto the fitted frame with an identity object matrix, copies weights to the parts
listed in MAP.json (by vertex index when the order and positions match, otherwise by the nearest point,
with the distance reported), runs optional clean-up rules and binds each part with an Armature
modifier. The model's own meshes are never replaced. ``rigid-follow`` turns one bone (a head bone)
alone and reports how far each vertex strays from moving rigidly with that bone, by height band.
``bands`` lists the mean bone weights in height bands.

MAP.json: {"armature_name": "Armature", "collection": "Rig", "fallback": "Hips",
           "parts": {"ModelObject": [["ReturnedPart", null], ["OtherPart", "MaterialName"]]},
           "weight_cleanup": {"ModelObject": [rule, ...]}}
A part entry with a material copies only to the vertices used by faces of that material. Clean-up rules
(applied in order; strings are comments): {"remove": [bones]}, {"move": {bone: to_bone}},
{"only_above": {"z": height, "bones": [bones]}}, {"only": {bone: weight}},
{"blend_above": {"z0": h0, "z1": h1, "to": {bone: weight}}},
{"copy_from": {"object": name, "material": name|null, "d0": metres, "d1": metres}}; any rule may carry
"where": {"z_below"|"z_above"|"abs_x_below"|"abs_x_above"|"vert_index_at_least"|"material": value}.
After each rule weights are renormalised to 1 (at most 4 bones); a vertex left with nothing gets the
fallback bone. Heights and distances are in metres in world space.

The numeric core needs numpy only. Inputs are opened read-only; ``apply`` writes a new blend and never
overwrites. Exit codes: 0 done without warnings; 2 done with warnings (order lost, far nearest points,
fallback used, weight outside the main branch); 1 invalid input, I/O or execution error.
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


REPORT_SCHEMA = "lida.rig-return.report.v1"
MAX_INFLUENCES = 4
ORDER_TOLERANCE_M = 1e-5
UNVERIFIED = [
    "whether the returned bones sit at the right joints (check with the hand and joint tools and with poses)",
    "deformation quality in real poses and animation",
    "spring bones, constraints and VRM settings (not imported)",
]


# ---------------------------------------------------------------- numeric core

def fit_frame(sent_points, returned_points):
    """Scale and offset that put the returned points onto the sent points.

    One uniform scale from the longest bounding-box edge, the x/y centre and the floor (lowest z).
    Returns (scale, offset) with sent = returned * scale + offset.
    """
    sent = np.asarray(sent_points, float)
    ret = np.asarray(returned_points, float)
    lo_s, hi_s = sent.min(0), sent.max(0)
    lo_r, hi_r = ret.min(0), ret.max(0)
    span_r = (hi_r - lo_r).max()
    if span_r <= 0:
        raise ValueError("Returned points have no extent")
    scale = (hi_s - lo_s).max() / span_r
    offset = np.array([(lo_s[0] + hi_s[0]) / 2 - scale * (lo_r[0] + hi_r[0]) / 2,
                       (lo_s[1] + hi_s[1]) / 2 - scale * (lo_r[1] + hi_r[1]) / 2,
                       lo_s[2] - scale * lo_r[2]])
    return float(scale), offset


def nearest_brute(targets, donors, chunk=2048):
    """Index of and distance to the nearest donor for each target (numpy only; fine for tests and small parts)."""
    targets = np.asarray(targets, float)
    donors = np.asarray(donors, float)
    idx = np.empty(len(targets), int)
    dist = np.empty(len(targets))
    for start in range(0, len(targets), chunk):
        block = targets[start:start + chunk]
        d2 = ((block[:, None, :] - donors[None, :, :]) ** 2).sum(-1)
        k = d2.argmin(1)
        idx[start:start + chunk] = k
        dist[start:start + chunk] = np.sqrt(d2[np.arange(len(block)), k])
    return idx, dist


def map_points(targets, donors, nearest=nearest_brute, tolerance=ORDER_TOLERANCE_M):
    """Map each target vertex to a donor vertex: by index when count and positions agree, else nearest.

    Returns (indices, how, max_distance) with how in {"index", "nearest"}.
    """
    targets = np.asarray(targets, float)
    donors = np.asarray(donors, float)
    if len(targets) == len(donors) and len(targets):
        gap = np.linalg.norm(targets - donors, axis=1)
        if gap.max() < tolerance:
            return np.arange(len(targets)), "index", float(gap.max())
    idx, dist = nearest(targets, donors)
    return np.asarray(idx, int), "nearest", float(np.max(dist)) if len(dist) else 0.0


def branch_of(parents, bone):
    """The bone, its ancestors and its descendants (a dict name -> parent name or None)."""
    up = set()
    node = bone
    while node is not None:
        up.add(node)
        node = parents.get(node)
    down = {bone}
    changed = True
    while changed:
        changed = False
        for name, parent in parents.items():
            if parent in down and name not in down:
                down.add(name)
                changed = True
    return up, down


def branch_shares(parents, weights):
    """Main bone of a part and the share of weight that lies outside each vertex's own branch.

    For every vertex, the bone with its largest weight defines a branch (that bone, its ancestors and its
    descendants). Weight on any other bone of that vertex counts as outside: shoulder weight on hair under
    the head bone, thigh weight on a sleeve under the forearm, the right foot on the left shoe. A part that
    spans both legs is not flagged, because each vertex is judged against its own leg.
    """
    totals = {}
    outside = {}
    cache = {}
    total = 0.0
    for row in weights:
        if not row:
            continue
        for name, value in row.items():
            totals[name] = totals.get(name, 0.0) + value
            total += value
        own = max(row, key=row.get)
        if own not in cache:
            up, down = branch_of(parents, own)
            cache[own] = up | down
        for name, value in row.items():
            if name not in cache[own]:
                outside[name] = outside.get(name, 0.0) + value
    if total <= 0:
        return {"main_bone": None, "main_share": 0.0, "outside": {}, "outside_share": 0.0}
    main = max(totals, key=totals.get)
    outside = {name: value / total for name, value in outside.items()}
    return {"main_bone": main, "main_share": totals[main] / total, "outside_share": sum(outside.values()),
            "outside": dict(sorted(outside.items(), key=lambda kv: -kv[1]))}


def _normalise(row, fallback, max_influences=MAX_INFLUENCES):
    total = sum(row.values())
    if total <= 1e-6:
        return {fallback: 1.0}, True
    row = {k: v / total for k, v in row.items() if v / total > 1e-5}
    if len(row) > max_influences:
        row = dict(sorted(row.items(), key=lambda kv: -kv[1])[:max_influences])
    total = sum(row.values())
    return {k: v / total for k, v in row.items()}, False


def _where(where, index, co, material_sets):
    if not where:
        return True
    ok = True
    if "material" in where:
        ok &= index in material_sets.get(where["material"], set())
    if "z_below" in where:
        ok &= co[2] < where["z_below"]
    if "z_above" in where:
        ok &= co[2] > where["z_above"]
    if "abs_x_below" in where:
        ok &= abs(co[0]) < where["abs_x_below"]
    if "abs_x_above" in where:
        ok &= abs(co[0]) > where["abs_x_above"]
    if "vert_index_at_least" in where:
        ok &= index >= where["vert_index_at_least"]
    return bool(ok)


def _blend(row, target, t):
    total = sum(row.values()) or 1.0
    out = {k: v / total * (1 - t) for k, v in row.items()}
    for k, v in target.items():
        out[k] = out.get(k, 0.0) + v * t
    return out


def apply_rules(weights, coords, rules, fallback, material_sets=None, sample=None):
    """Apply clean-up rules in order. weights: list of {bone: weight}; coords: world positions.

    sample(rule, index, co) -> (weights_dict, distance) or None is used by copy_from rules.
    Returns (new_weights, stats).
    """
    material_sets = material_sets or {}
    weights = [dict(row) for row in weights]
    stats = []
    for rule in rules:
        if isinstance(rule, str):
            continue
        hit = used_fallback = copied = 0
        far = []
        copy_rule = rule.get("copy_from")
        for i, co in enumerate(coords):
            if not _where(rule.get("where"), i, co, material_sets):
                continue
            hit += 1
            row = weights[i]
            if "only" in rule:
                row = dict(rule["only"])
            if "remove" in rule:
                row = {k: v for k, v in row.items() if k not in rule["remove"]}
            if "move" in rule:
                moved = {}
                for k, v in row.items():
                    k2 = rule["move"].get(k, k)
                    moved[k2] = moved.get(k2, 0.0) + v
                row = moved
            if "only_above" in rule and co[2] > rule["only_above"]["z"]:
                row = {k: v for k, v in row.items() if k in rule["only_above"]["bones"]}
            if copy_rule and sample is not None:
                found = sample(rule, i, co)
                if found is not None:
                    source, dist = found
                    d0, d1 = copy_rule["d0"], copy_rule["d1"]
                    f = 1.0 if dist <= d0 else (0.0 if dist >= d1 else (d1 - dist) / (d1 - d0))
                    if f > 0:
                        row = _blend(row, source, f)
                        copied += 1
                        far.append(dist)
            if "blend_above" in rule:
                spec = rule["blend_above"]
                t = (co[2] - spec["z0"]) / (spec["z1"] - spec["z0"])
                t = min(1.0, max(0.0, t))
                t = t * t * (3 - 2 * t)
                if t > 0:
                    row = _blend(row, spec["to"], t)
            row, fell = _normalise(row, fallback)
            used_fallback += fell
            weights[i] = row
        entry = {"rule": rule, "verts_in_where": hit, "fallback": used_fallback}
        if copy_rule:
            entry["copied"] = copied
            entry["copy_distance_mm_max"] = round(max(far) * 1000, 2) if far else None
        stats.append(entry)
    return weights, stats


def band_table(z, matrix, names, step=0.02, minimum=0.01):
    """Mean weight per bone in height bands, top band first."""
    z = np.asarray(z, float)
    matrix = np.asarray(matrix, float)
    rows = []
    if not len(z):
        return rows
    start = math.floor(z.min() / step) * step
    edges = np.arange(start, z.max() + 1e-9, step)[::-1]
    for z0 in edges:
        mask = (z >= z0) & (z < z0 + step)
        if not mask.any():
            continue
        mean = matrix[mask].mean(0)
        rows.append({"z": round(float(z0), 3), "verts": int(mask.sum()),
                     "weights": {names[j]: round(float(mean[j]), 3) for j in np.argsort(-mean) if mean[j] > minimum}})
    return rows


def rigid_deviation(rest, posed, matrix):
    """Distance of each posed point from rest moved rigidly by the 4x4 matrix."""
    rest = np.asarray(rest, float)
    ideal = (np.c_[rest, np.ones(len(rest))] @ np.asarray(matrix, float).T)[:, :3]
    return np.linalg.norm(np.asarray(posed, float) - ideal, axis=1)


def deviation_bands(z, deviation, start, step):
    """Max and median deviation (mm) per height band from start upward, top band first."""
    z = np.asarray(z, float)
    deviation = np.asarray(deviation, float)
    rows = []
    mask_all = z >= start
    if not mask_all.any():
        return rows
    top = z[mask_all].max()
    edges = np.arange(start, top + 1e-9, step)[::-1]
    for z0 in edges:
        mask = (z >= z0) & (z < z0 + step)
        if not mask.any():
            continue
        rows.append({"z": round(float(z0), 3), "verts": int(mask.sum()),
                     "max_mm": round(float(deviation[mask].max()) * 1000, 2),
                     "median_mm": round(float(np.median(deviation[mask])) * 1000, 2)})
    return rows


# ---------------------------------------------------------------- Blender adapter

def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command needs Blender Python; the numeric core works in ordinary Python") from error
    return bpy


def _import_fbx(bpy, path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def _world_points(obj):
    mw = obj.matrix_world
    return np.array([tuple(mw @ v.co) for v in obj.data.vertices])


def _read_weights(obj):
    names = [g.name for g in obj.vertex_groups]
    return [{names[g.group]: g.weight for g in v.groups if g.weight > 0} for v in obj.data.vertices]


def _base(name):
    return name.split(".")[0]


def _kd_nearest():
    from mathutils.kdtree import KDTree

    def nearest(targets, donors):
        tree = KDTree(len(donors))
        for i, p in enumerate(donors):
            tree.insert(p, i)
        tree.balance()
        found = [tree.find(p) for p in targets]
        return np.array([f[1] for f in found], int), np.array([f[2] for f in found])
    return nearest


def _material_vertices(obj, material):
    slots = [i for i, s in enumerate(obj.material_slots) if s.material and s.material.name == material]
    if not slots:
        raise ValueError("Material not found on %s: %s" % (obj.name, material))
    return sorted({v for p in obj.data.polygons if p.material_index == slots[0] for v in p.vertices})


def _parents(arm):
    return {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}


def inspect(bpy, returned, sent, branch_share=0.02):
    ret = _import_fbx(bpy, returned)
    arms = [o for o in ret if o.type == "ARMATURE"]
    if len(arms) != 1:
        raise ValueError("The returned FBX must contain exactly one armature (found %d)" % len(arms))
    arm = arms[0]
    ret_meshes = {_base(o.name): o for o in ret if o.type == "MESH"}
    sent_objs = _import_fbx(bpy, sent)
    sent_meshes = {_base(o.name): o for o in sent_objs if o.type == "MESH"}
    if not sent_meshes or not ret_meshes:
        raise ValueError("Both FBX files must contain meshes")
    scale, offset = fit_frame(np.vstack([_world_points(o) for o in sent_meshes.values()]),
                              np.vstack([_world_points(o) for o in ret_meshes.values()]))
    parents = _parents(arm)
    nearest = _kd_nearest()
    warnings = []
    parts = {}
    for name, so in sent_meshes.items():
        ro = ret_meshes.get(name)
        if ro is None:
            warnings.append("Sent part missing in the return: " + name)
            continue
        a = _world_points(so)
        b = _world_points(ro) * scale + offset
        idx, how, dist = map_points(a, b, nearest)
        entry = {"sent_verts": len(a), "returned_verts": len(b), "mapping": how, "max_distance_mm": round(dist * 1000, 4)}
        if len(a) != len(b):
            entry["note"] = "vertex count differs (often coincident vertices merged); weights are copied by the nearest point"
        if how != "index" and dist > 0.001:
            warnings.append("%s: vertex order not kept and nearest points up to %.2f mm away" % (name, dist * 1000))
        weights = _read_weights(ro)
        shares = branch_shares(parents, weights)
        entry["branch"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in shares.items() if k != "outside"}
        entry["branch"]["outside"] = {k: round(v, 4) for k, v in shares["outside"].items() if v >= 0.001}
        if shares["outside_share"] >= branch_share:
            warnings.append("%s: %.1f%% of weight outside each vertex's own branch (main bone %s): %s" % (
                name, shares["outside_share"] * 100, shares["main_bone"],
                ", ".join(list(entry["branch"]["outside"])[:5])))
        parts[name] = entry
    extra = sorted(set(ret_meshes) - set(sent_meshes))
    if extra:
        warnings.append("Returned parts not in the sent FBX: " + ", ".join(extra))
    mw = arm.matrix_world
    bones = []
    for bone in arm.data.bones:
        h = np.array(mw @ bone.head_local) * scale + offset
        t = np.array(mw @ bone.tail_local) * scale + offset
        bones.append({"name": bone.name, "parent": parents[bone.name], "deform": bone.use_deform,
                      "head": [round(float(x), 4) for x in h], "tail": [round(float(x), 4) for x in t]})
    return {"fit": {"scale": scale, "offset": [float(x) for x in offset]}, "parts": parts, "bones": bones,
            "warnings": warnings}


def apply(bpy, returned, sent, spec, cleanup=True):
    if "parts" not in spec or "fallback" not in spec:
        raise ValueError("MAP.json needs 'parts' and 'fallback'")
    sent_objs = _import_fbx(bpy, sent)
    sent_points = np.vstack([_world_points(o) for o in sent_objs if o.type == "MESH"])
    for o in sent_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    new = _import_fbx(bpy, returned)
    arms = [o for o in new if o.type == "ARMATURE"]
    if len(arms) != 1:
        raise ValueError("The returned FBX must contain exactly one armature (found %d)" % len(arms))
    arm = arms[0]
    scale, offset = fit_frame(sent_points, np.vstack([_world_points(o) for o in new if o.type == "MESH"]))
    from mathutils import Matrix, Vector
    fit = Matrix.Translation(Vector(offset)) @ Matrix.Scale(scale, 4)
    donors = {}
    for o in new:
        if o.type == "MESH":
            donors[_base(o.name)] = {"points": np.array([tuple(fit @ (o.matrix_world @ v.co)) for v in o.data.vertices]),
                                     "weights": _read_weights(o)}
    world = arm.matrix_world.copy()
    arm.parent = None
    arm.matrix_world = fit @ world
    bpy.context.view_layer.update()
    for o in new:
        if o is not arm:
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    with bpy.context.temp_override(active_object=arm, selected_objects=[arm], selected_editable_objects=[arm]):
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    name = spec.get("armature_name", "Armature")
    arm.name = name
    arm.data.name = name
    collection = bpy.data.collections.get(spec.get("collection", "Rig")) or bpy.data.collections.new(spec.get("collection", "Rig"))
    if collection.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(collection)
    for c in list(arm.users_collection):
        c.objects.unlink(arm)
    collection.objects.link(arm)
    parents = _parents(arm)
    nearest = _kd_nearest()
    warnings = []

    def write(obj, rows):
        obj.vertex_groups.clear()
        groups = {}
        for vi, row in enumerate(rows):
            for bone, value in row.items():
                g = groups.get(bone) or obj.vertex_groups.new(name=bone)
                groups[bone] = g
                g.add([vi], value, "REPLACE")
        return sorted(groups)

    parts = {}
    for obj_name, sources in spec["parts"].items():
        obj = bpy.data.objects.get(obj_name)
        if obj is None or obj.type != "MESH":
            raise ValueError("Mesh object not found in the model: " + obj_name)
        points = _world_points(obj)
        rows = [None] * len(points)
        info = []
        for donor_name, material in sources:
            donor = donors.get(donor_name)
            if donor is None:
                raise ValueError("Returned part not found: " + donor_name)
            ids = _material_vertices(obj, material) if material else list(range(len(points)))
            idx, how, dist = map_points(points[ids], donor["points"], nearest)
            for k, vi in enumerate(ids):
                rows[vi] = donor["weights"][idx[k]]
            info.append({"donor": donor_name, "material": material, "verts": len(ids),
                         "donor_verts": len(donor["points"]), "mapping": how, "max_distance_mm": round(dist * 1000, 4)})
            if how != "index" and dist > 0.001:
                warnings.append("%s <- %s: nearest points up to %.2f mm away" % (obj_name, donor_name, dist * 1000))
        missing = sum(1 for r in rows if r is None)
        if missing:
            raise ValueError("%s: %d vertices got no weights; list every material or the whole object" % (obj_name, missing))
        rows = [_normalise(r, spec["fallback"])[0] for r in rows]
        write(obj, rows)
        for m in list(obj.modifiers):
            if m.type == "ARMATURE":
                obj.modifiers.remove(m)
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        if len(obj.modifiers) > 1:
            obj.modifiers.move(len(obj.modifiers) - 1, 0)
        keep = obj.matrix_world.copy()
        obj.parent = arm
        obj.matrix_parent_inverse = arm.matrix_world.inverted()
        obj.matrix_world = keep
        shares = branch_shares(parents, rows)
        parts[obj_name] = {"sources": info, "main_bone": shares["main_bone"],
                           "outside_share": round(shares["outside_share"], 4)}
    cleanup_report = {}
    if cleanup:
        from mathutils.bvhtree import BVHTree
        from mathutils.interpolate import poly_3d_calc
        for obj_name, rules in spec.get("weight_cleanup", {}).items():
            if obj_name.startswith("_"):
                continue
            obj = bpy.data.objects.get(obj_name)
            if obj is None:
                raise ValueError("Clean-up object not found: " + obj_name)
            before = _read_weights(obj)
            coords = [tuple(c) for c in _world_points(obj)]
            materials = {s.material.name: {v for p in obj.data.polygons if p.material_index == i for v in p.vertices}
                         for i, s in enumerate(obj.material_slots) if s.material}
            samplers = {}

            def sample(rule, index, co, obj=obj):
                cf = rule["copy_from"]
                key = (cf["object"], cf.get("material"))
                if key not in samplers:
                    src = bpy.data.objects.get(cf["object"])
                    if src is None:
                        raise ValueError("copy_from object not found: " + cf["object"])
                    src.data.calc_loop_triangles()
                    verts = [src.matrix_world @ v.co for v in src.data.vertices]
                    slot = None
                    if cf.get("material"):
                        slot = [i for i, s in enumerate(src.material_slots) if s.material and s.material.name == cf["material"]][0]
                    tris = [tuple(t.vertices) for t in src.data.loop_triangles if slot is None or t.material_index == slot]
                    samplers[key] = (BVHTree.FromPolygons(verts, tris), verts, tris, _read_weights(src))
                tree, verts, tris, src_w = samplers[key]
                from mathutils import Vector as V
                loc, _n, ti, dist = tree.find_nearest(V(co))
                if loc is None:
                    return None
                tv = tris[ti]
                bary = poly_3d_calc([verts[i] for i in tv], loc)
                mixed = {}
                for i, b in zip(tv, bary):
                    for k, v in src_w[i].items():
                        mixed[k] = mixed.get(k, 0.0) + v * b
                return mixed, dist

            rows, stats = apply_rules(before, coords, rules, spec["fallback"], materials, sample)
            changed = sum(1 for x, y in zip(before, rows) if any(abs(x.get(k, 0) - y.get(k, 0)) > 1e-6 for k in set(x) | set(y)))
            groups = write(obj, rows)
            fell = sum(s["fallback"] for s in stats)
            if fell:
                warnings.append("%s: %d vertices fell back to %s" % (obj_name, fell, spec["fallback"]))
            cleanup_report[obj_name] = {"rules": stats, "verts_changed": changed, "groups_after": groups}
    for bone in arm.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    arm.data.pose_position = "POSE"
    unrigged = [o.name for o in bpy.data.objects if o.type == "MESH" and not any(m.type == "ARMATURE" for m in o.modifiers)]
    identity = all(abs(arm.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-9 for i in range(4) for j in range(4))
    return {"fit": {"scale": scale, "offset": [float(x) for x in offset]},
            "armature": {"name": arm.name, "bones": len(arm.data.bones), "matrix_identity": identity},
            "parts": parts, "weight_cleanup": cleanup_report, "meshes_without_armature": unrigged,
            "warnings": warnings}


def rigid_follow(bpy, rig, bone_name, objects, below=0.08, band=0.02):
    from mathutils import Matrix, Vector
    pose = rig.pose.bones.get(bone_name)
    if pose is None:
        raise ValueError("Bone not found: " + bone_name)
    rig.data.pose_position = "POSE"

    def reset():
        for b in rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

    def coords(obj):
        depsgraph = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(depsgraph)
        return np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices])

    reset()
    base = {o.name: coords(o) for o in objects}
    head_z = float((rig.matrix_world @ pose.head)[2])
    result = {}
    warnings = []
    for label, axis, degrees in (("turn", (0, 0, 1), 40), ("nod", (1, 0, 0), 25), ("tilt", (0, 1, 0), 20)):
        reset()
        m0 = pose.matrix.copy()
        h = (rig.matrix_world @ m0.translation)
        rot = Matrix.Translation(h) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-h)
        pose.matrix = rig.matrix_world.inverted() @ rot @ rig.matrix_world @ m0
        bpy.context.view_layer.update()
        result[label] = {}
        for obj in objects:
            dev = rigid_deviation(base[obj.name], coords(obj), np.array(rot))
            rows = deviation_bands(base[obj.name][:, 2], dev, head_z - below, band)
            result[label][obj.name] = rows
            above = base[obj.name][:, 2] >= head_z
            if above.any() and dev[above].max() > 0.002:
                warnings.append("%s/%s: up to %.1f mm off rigid above the bone head" % (label, obj.name, dev[above].max() * 1000))
    reset()
    return {"bone": bone_name, "bone_head_z": round(head_z, 4), "angles": {"turn": 40, "nod": 25, "tilt": 20},
            "bands": result, "warnings": warnings}


def bands(bpy, targets, step=0.02):
    out = {}
    for obj, material in targets:
        ids = _material_vertices(obj, material) if material else list(range(len(obj.data.vertices)))
        names = [g.name for g in obj.vertex_groups]
        mw = obj.matrix_world
        z = np.array([(mw @ obj.data.vertices[i].co)[2] for i in ids])
        matrix = np.zeros((len(ids), len(names)))
        for k, i in enumerate(ids):
            for g in obj.data.vertices[i].groups:
                matrix[k, g.group] = g.weight
        out[obj.name + ("@" + material if material else "")] = band_table(z, matrix, names, step)
    return {"bands": out, "warnings": []}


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
    descriptor, temporary = tempfile.mkstemp(prefix=".lida-rig-return-", suffix=".blend", dir=path.parent)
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


def _existing(path, suffix):
    path = Path(path).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() != suffix:
        raise ValueError("Input must be an existing %s file: %s" % (suffix, path.name))
    return path


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("inspect")
    sub.add_argument("--returned", required=True, type=Path)
    sub.add_argument("--sent", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--branch-share", type=float, default=0.02)
    sub = commands.add_parser("apply")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--returned", required=True, type=Path)
    sub.add_argument("--sent", required=True, type=Path)
    sub.add_argument("--map", required=True, type=Path)
    sub.add_argument("--out", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--no-cleanup", action="store_true")
    sub = commands.add_parser("rigid-follow")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--rig", required=True)
    sub.add_argument("--bone", required=True)
    sub.add_argument("--object", action="append", required=True)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--below", type=float, default=0.08)
    sub.add_argument("--band", type=float, default=0.02)
    sub = commands.add_parser("bands")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--object", action="append", required=True, help="Object or Object@Material")
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--step", type=float, default=0.02)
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
        out_path = _new_output(args.out) if args.command == "apply" else None
        inputs = []
        if args.command in ("inspect", "apply"):
            inputs += [_existing(args.returned, ".fbx"), _existing(args.sent, ".fbx")]
        if args.command != "inspect":
            inputs.append(_existing(args.input, ".blend"))
        hashes = {p: _file_hash(p) for p in inputs}
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        if args.command == "inspect":
            bpy.ops.wm.read_factory_settings(use_empty=True)
            report = inspect(bpy, inputs[0], inputs[1], args.branch_share)
        else:
            bpy.ops.wm.open_mainfile(filepath=str(args.input.expanduser().resolve()), load_ui=False, use_scripts=False)

            def find(name):
                obj = bpy.data.objects.get(name)
                if obj is None:
                    raise ValueError("Object not found: " + name)
                return obj

            if args.command == "apply":
                spec = json.loads(Path(args.map).read_text(encoding="utf-8"))
                report = apply(bpy, inputs[0], inputs[1], spec, cleanup=not args.no_cleanup)
                _save_candidate(bpy, out_path)
                report["out"] = out_path.name
            elif args.command == "rigid-follow":
                report = rigid_follow(bpy, find(args.rig), args.bone, [find(n) for n in args.object], args.below, args.band)
            else:
                targets = []
                for text in args.object:
                    name, _, material = text.partition("@")
                    targets.append((find(name), material or None))
                report = bands(bpy, targets, args.step)
        for p, h in hashes.items():
            if _file_hash(p) != h:
                raise RuntimeError("Input SHA changed during command: " + p.name)
        report = {"schema": REPORT_SCHEMA, "command": args.command,
                  "status": "warning" if report["warnings"] else "ok",
                  "inputs": [{"name": p.name, "sha256": h, "unchanged_after_command": True} for p, h in hashes.items()],
                  "unverified": UNVERIFIED, **report}
        code = 2 if report["warnings"] else 0
        _write_report(report_path, report)
        print(json.dumps({"command": args.command, "status": report["status"], "warnings": len(report["warnings"]),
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
