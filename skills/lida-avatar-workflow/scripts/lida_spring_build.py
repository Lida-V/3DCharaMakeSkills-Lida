# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Add spring-bone chains with smooth weights, then VRM 1.0 spring settings, from a JSON table.

Run in Blender with ``--background --factory-startup --python THIS.py -- COMMAND ...``.

build: --input MODEL.blend --spec SPEC.json --out NEW.blend --report NEW.json
vrm:   --input MODEL.blend --spec SPEC.json --out NEW.blend --report NEW.json [--vrm-addon bl_ext.user_default.vrm]

``build`` reads SPEC["chains"] and adds bones and weights for each entry. Bone heads sit at the centre of
the vertices at each height (or along the axis), and weights blend smoothly between neighbouring columns
and neighbouring bones, so the cloth does not tear at a bone boundary. Four kinds:

- radial  {"kind": "radial", "object", "material"?, "prefix", "center_bone", "parents": bone|[bone per column],
           "columns", "bones", "top_z", "blend"}: hair or a skirt around a vertical axis through center_bone.
           Only vertices below top_z; over the top "blend" metres the current weights fade into the chain.
- linear  {"kind": "linear", "object", "material"?, "prefix", "axis": "x", "side": 1|-1, "from", "to",
           "edge", "parents": [bone per column], "columns", "bones", "top_z", "blend"}: a sleeve bag in
           columns along the arm (|x| from..to); "edge" fades the chain in across the inner edge.
- axis    {"kind": "axis", "object", "prefix", "parent", "bones", "select"?, "root_hold"?: [s0, s1]}:
           one chain along the principal axis (a tail); the end nearer the parent bone is the root.
           root_hold keeps the first s0 of the length on the parent and blends to the chain until s1.
- hanging {"kind": "hanging", "object", "prefix", "parent", "pivot_z", "bones", "select"?, "rigid_size"?,
           "rest_to"?}: dangling ornaments below pivot_z. Connected pieces smaller than rigid_size get one
           weight per piece so beads do not deform. rest_to sets every other vertex to that bone.
"select" filters vertices: {"x_min", "x_max", "abs_x_max"} in world metres.

``vrm`` needs the VRM Add-on. It adds a non-deforming end bone to each chain (the last joint must move),
optional humanoid mapping (SPEC["vrm"]["humanoid"]: {vrm bone: bone}), colliders, collider groups and one
spring per chain from SPEC["vrm"]: {"kinds": [{"prefix", "stiffness", "gravity", "drag", "hit_radius",
"groups": [..]}], "colliders": [{"name", "bone", "shape": "sphere"|"capsule", "start", "end"?, "radius"}],
"groups": {name: [collider names]}}. start/end are fractions of the bone length. Chains are found from
bones named <prefix>..._<n>. A chain whose rest shape lies inside a collider will be pushed at rest; check
with lida_spring_check.py.

The numeric core needs numpy only. Inputs are read; the result is written to a new blend, never over an
existing file. Exit codes: 0 done without warnings; 2 done with warnings (columns with too few vertices,
vertices left unweighted, missing bones); 1 invalid input, I/O or execution error.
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


REPORT_SCHEMA = "lida.spring-build.report.v1"
MIN_BONE = 0.004
UNVERIFIED = [
    "how the chains move (run lida_spring_check.py and look at posed images)",
    "whether the rest shape lies inside a collider",
    "VRM export and playback in the target application",
]


# ---------------------------------------------------------------- numeric core

def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def chain_weights(t, n):
    """Weights along a chain at position t (0..n; bone i spans i..i+1): 1.0 at a bone's middle, half at a joint."""
    k = int(min(n - 1, max(0, math.floor(t))))
    f = t - k
    if f > 0.5 and k < n - 1:
        return {k: 1.5 - f, k + 1: f - 0.5}
    if f < 0.5 and k > 0:
        return {k: 0.5 + f, k - 1: 0.5 - f}
    return {k: 1.0}


def radial_coordinate(points, center_xy, columns):
    p = np.asarray(points, float)
    angle = np.arctan2(p[:, 1] - center_xy[1], p[:, 0] - center_xy[0]) % (2 * math.pi)
    return angle / (2 * math.pi) * columns


def linear_coordinate(points, axis_value_from, axis_value_to, columns, side=1.0, edge=0.0, axis=0):
    ax = np.asarray(points, float)[:, axis] * side
    u = (ax - axis_value_from) / (axis_value_to - axis_value_from) * (columns - 1)
    extra = np.array([smoothstep((a - (axis_value_from - edge)) / edge) if edge > 0 else 1.0 for a in ax])
    return u, extra, ax


def grid_chains(points, mask, u, columns, cyclic, bones, top_z, blend, extra=None):
    """Joints (columns, bones+1, 3), bottom heights per column, and per-vertex chain weights.

    Returns (joints, bottoms, assign, sparse) where assign is [(vertex, a, {(column, bone): weight})]:
    a is how much of the vertex moves to the chain (0..1), the dict sums to 1.
    """
    P = np.asarray(points, float)
    idx = np.where(mask)[0]
    zb = np.zeros(columns)
    sparse = []

    def column_members(c):
        d = np.abs(u[idx] - c)
        if cyclic:
            d = np.minimum(d, columns - d)
        return idx[d < 0.5]

    for c in range(columns):
        m = column_members(c)
        if len(m) >= 10:
            zb[c] = np.percentile(P[m][:, 2], 1)
        else:
            zb[c] = np.nan
            sparse.append(c)
    if np.isnan(zb).all():
        raise ValueError("No column has enough vertices")
    zb = np.where(np.isnan(zb), np.nanmean(zb), zb)
    joints = np.zeros((columns, bones + 1, 3))
    for c in range(columns):
        mc = column_members(c)
        for k in range(bones + 1):
            zz = top_z + (zb[c] - top_z) * k / bones
            h = abs(zb[c] - top_z) / bones * 0.6
            m = mc[np.abs(P[mc][:, 2] - zz) < h]
            if len(m) >= 5:
                xy = P[m][:, :2].mean(0)
            elif len(mc):
                xy = P[mc][:, :2].mean(0)
            else:
                xy = (0.0, 0.0)
            joints[c, k] = (xy[0], xy[1], zz)
    assign = []
    for i in idx:
        c0 = int(math.floor(u[i]))
        f = u[i] - c0
        if cyclic:
            ca, cb = c0 % columns, (c0 + 1) % columns
        else:
            ca, cb = min(columns - 1, max(0, c0)), min(columns - 1, max(0, c0 + 1))
            f = 0.0 if c0 < 0 else (0.0 if c0 >= columns - 1 else f)
        z0 = zb[ca] * (1 - f) + zb[cb] * f
        t = (top_z - P[i, 2]) / max(1e-6, top_z - z0) * bones
        a = smoothstep((top_z - P[i, 2]) / blend) * (extra[i] if extra is not None else 1.0)
        if a <= 0:
            continue
        row = {}
        for k, w in chain_weights(t, bones).items():
            row[(ca, k)] = row.get((ca, k), 0.0) + w * (1 - f)
            row[(cb, k)] = row.get((cb, k), 0.0) + w * f
        assign.append((int(i), a, row))
    return joints, zb, assign, sparse


def axis_chain(points, parent_head, bones):
    """Joints along the principal axis (root end nearer parent_head) and each vertex's position 0..bones."""
    P = np.asarray(points, float)
    c = P.mean(0)
    ax = np.linalg.svd(P - c, full_matrices=False)[2][0]
    t = (P - c) @ ax
    hi = P[t > np.percentile(t, 98)].mean(0)
    lo = P[t < np.percentile(t, 2)].mean(0)
    if np.linalg.norm(hi - parent_head) < np.linalg.norm(lo - parent_head):
        ax, t = -ax, -t
    t0, t1 = np.percentile(t, 1), np.percentile(t, 99.5)
    u = (t - t0) / (t1 - t0) * bones
    joints = []
    for k in range(bones + 1):
        m = np.abs(u - k) < 0.35
        joints.append(P[m].mean(0) if m.sum() >= 8 else c + ax * (t0 + (t1 - t0) * k / bones))
    return np.array(joints), u


def hanging_chain(points, components, mask_fn, pivot_z, bones, rigid_size=0.022):
    """Joints and per-vertex positions for ornaments hanging below pivot_z.

    components: lists of vertex indices (connected pieces). Pieces smaller than rigid_size use the piece's
    mean height and x for every vertex. Returns (joints, mask, t) or (None, mask, None) if too few vertices.
    """
    P = np.asarray(points, float)
    cz = np.zeros(len(P))
    cx = np.zeros(len(P))
    for comp in components:
        q = P[comp]
        rigid = (q.max(0) - q.min(0)).max() < rigid_size
        cz[comp] = q[:, 2].mean() if rigid else q[:, 2]
        cx[comp] = q[:, 0].mean() if rigid else q[:, 0]
    px = P.copy()
    px[:, 0] = cx
    mask = mask_fn(px) & (cz < pivot_z)
    if mask.sum() < 10:
        return None, mask, None
    zb = np.percentile(P[mask][:, 2], 0.5)
    joints = []
    for k in range(bones + 1):
        zz = pivot_z + (zb - pivot_z) * k / bones
        mm = mask & (np.abs(cz - zz) < (pivot_z - zb) / bones * 0.6)
        xy = P[mm][:, :2].mean(0) if mm.sum() >= 5 else P[mask][:, :2].mean(0)
        joints.append(np.array([xy[0], xy[1], zz]))
    t = (pivot_z - cz) / (pivot_z - zb) * bones
    return np.array(joints), mask, t


def select_mask(points, select):
    P = np.asarray(points, float)
    m = np.ones(len(P), bool)
    if not select:
        return m
    if "x_min" in select:
        m &= P[:, 0] > select["x_min"]
    if "x_max" in select:
        m &= P[:, 0] < select["x_max"]
    if "abs_x_max" in select:
        m &= np.abs(P[:, 0]) <= select["abs_x_max"]
    return m


def blend_into(matrix, n_old, assign, column_index):
    """Fade existing weights (first n_old columns) by (1 - a) and add the chain weights."""
    for i, a, row in assign:
        matrix[i, :n_old] *= (1 - a)
        for key, w in row.items():
            matrix[i, column_index[key]] += a * w
    return matrix


def collect_chains(bone_names, prefixes):
    """Group bones named <chain>_<n> whose name starts with a prefix; returns {chain: [bones in order]}."""
    chains = {}
    for name in bone_names:
        if name.endswith("_end") or not any(name.startswith(p) for p in prefixes):
            continue
        base, _, num = name.rpartition("_")
        if not num.isdigit():
            continue
        chains.setdefault(base, []).append(name)
    return {k: sorted(v, key=lambda n: int(n.rpartition("_")[2])) for k, v in sorted(chains.items())}


# ---------------------------------------------------------------- Blender adapter

def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command needs Blender Python; the numeric core works in ordinary Python") from error
    return bpy


def _read(obj):
    names = [g.name for g in obj.vertex_groups]
    matrix = np.zeros((len(obj.data.vertices), len(names)))
    for v in obj.data.vertices:
        for g in v.groups:
            matrix[v.index, g.group] = g.weight
    points = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
    return names, matrix, points


def _write(obj, names, matrix):
    for g in list(obj.vertex_groups):
        obj.vertex_groups.remove(g)
    total = matrix.sum(1, keepdims=True)
    matrix = matrix / np.where(total > 1e-9, total, 1)
    for j, name in enumerate(names):
        rows = np.where(matrix[:, j] > 1e-4)[0]
        if not len(rows):
            continue
        group = obj.vertex_groups.new(name=name)
        for i in rows:
            group.add([int(i)], float(matrix[i, j]), "REPLACE")


def _material_mask(obj, material, count):
    if not material:
        return np.ones(count, bool)
    slots = [i for i, s in enumerate(obj.material_slots) if s.material and s.material.name == material]
    if not slots:
        raise ValueError("Material not found on %s: %s" % (obj.name, material))
    mask = np.zeros(count, bool)
    for p in obj.data.polygons:
        if p.material_index == slots[0]:
            mask[list(p.vertices)] = True
    return mask


def _components(obj):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen = set()
    out = []
    for v in bm.verts:
        if v in seen:
            continue
        stack, comp = [v], []
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x.index)
            stack.extend(e.other_vert(x) for e in x.link_edges)
        out.append(comp)
    bm.free()
    return out


def build(bpy, rig, spec):
    from mathutils import Vector
    chains = spec.get("chains") or []
    if not chains:
        raise ValueError("SPEC has no 'chains'")
    world = rig.matrix_world

    def head(name):
        bone = rig.data.bones.get(name)
        if bone is None:
            raise ValueError("Bone not found: " + name)
        return np.array(world @ bone.head_local)

    jobs = {}
    new_bones = []
    report = {"chains": [], "warnings": []}

    def job(obj_name):
        if obj_name not in jobs:
            obj = bpy.data.objects.get(obj_name)
            if obj is None or obj.type != "MESH":
                raise ValueError("Mesh object not found: " + obj_name)
            names, matrix, points = _read(obj)
            jobs[obj_name] = {"obj": obj, "names": names, "matrix": matrix, "points": points}
        return jobs[obj_name]

    for entry in chains:
        kind = entry.get("kind")
        j = job(entry["object"])
        P = j["points"]
        prefix = entry["prefix"]
        info = {"prefix": prefix, "kind": kind, "object": entry["object"]}
        if kind in ("radial", "linear"):
            C, n = int(entry["columns"]), int(entry["bones"])
            mask = _material_mask(j["obj"], entry.get("material"), len(P)) & (P[:, 2] < entry["top_z"])
            parents = entry["parents"] if isinstance(entry["parents"], list) else [entry["parents"]] * C
            if len(parents) != C:
                raise ValueError("%s: give one parent per column" % prefix)
            extra = None
            if kind == "radial":
                u = radial_coordinate(P, head(entry["center_bone"])[:2], C)
                cyclic = True
            else:
                axis = "xyz".index(entry.get("axis", "x"))
                u, extra, ax = linear_coordinate(P, entry["from"], entry["to"], C, entry.get("side", 1), entry.get("edge", 0.0), axis)
                mask &= ax > entry["from"] - entry.get("edge", 0.0)
                cyclic = False
            joints, zb, assign, sparse = grid_chains(P, mask, u, C, cyclic, n, entry["top_z"], entry["blend"], extra)
            names = [["%s_%d_%d" % (prefix, c + 1, k + 1) for k in range(n)] for c in range(C)]
            for c in range(C):
                for k in range(n):
                    new_bones.append((names[c][k], parents[c] if k == 0 else names[c][k - 1], joints[c, k], joints[c, k + 1]))
            n_old = len(j["names"])
            cols = {}
            for c in range(C):
                for k in range(n):
                    j["names"].append(names[c][k])
                    cols[(c, k)] = len(j["names"]) - 1
            j["matrix"] = blend_into(np.hstack([j["matrix"], np.zeros((len(P), C * n))]), n_old, assign, cols)
            info.update(verts=int(mask.sum()), columns=C, bones_per_column=n, top_z=entry["top_z"],
                        bottom_z=[round(float(x), 3) for x in zb])
            if sparse:
                report["warnings"].append("%s: columns with fewer than 10 vertices: %s" % (prefix, [c + 1 for c in sparse]))
        elif kind == "axis":
            n = int(entry["bones"])
            sel = select_mask(P, entry.get("select"))
            ids = np.where(sel)[0]
            joints, u = axis_chain(P[ids], head(entry["parent"]), n)
            names = ["%s_%d" % (prefix, k + 1) for k in range(n)]
            for k in range(n):
                new_bones.append((names[k], entry["parent"] if k == 0 else names[k - 1], joints[k], joints[k + 1]))
            hold = entry.get("root_hold")
            rows = {}
            for vi, x in zip(ids, u):
                s = x / n
                if hold and s < hold[0]:
                    rows[vi] = {entry["parent"]: 1.0}
                elif hold and s < hold[1]:
                    f = (s - hold[0]) / (hold[1] - hold[0])
                    rows[vi] = {entry["parent"]: 1 - f, names[0]: f}
                else:
                    rows[vi] = {names[k]: w for k, w in chain_weights(float(x), n).items()}
            _replace_rows(j, rows)
            info.update(verts=int(len(ids)), bones=n, root=[round(float(v), 3) for v in joints[0]],
                        tip=[round(float(v), 3) for v in joints[-1]])
        elif kind == "hanging":
            n = int(entry["bones"])
            comps = _components(j["obj"])
            joints, mask, t = hanging_chain(P, comps, lambda px: select_mask(px, entry.get("select")),
                                            entry["pivot_z"], n, entry.get("rigid_size", 0.022))
            rows = {}
            if entry.get("rest_to"):
                rows = {i: {entry["rest_to"]: 1.0} for i in range(len(P))}
            if joints is None:
                report["warnings"].append("%s: fewer than 10 vertices below pivot_z; no chain made" % prefix)
            else:
                names = ["%s_%d" % (prefix, k + 1) for k in range(n)]
                for k in range(n):
                    new_bones.append((names[k], entry["parent"] if k == 0 else names[k - 1], joints[k], joints[k + 1]))
                for i in np.where(mask)[0]:
                    rows[int(i)] = {names[k]: w for k, w in chain_weights(float(t[i]), n).items()}
                info.update(verts=int(mask.sum()), bones=n, top_z=entry["pivot_z"], bottom_z=round(float(joints[-1][2]), 3))
            _replace_rows(j, rows)
        else:
            raise ValueError("Unknown chain kind: %s" % kind)
        report["chains"].append(info)

    existing = {b.name for b in rig.data.bones}
    clash = [b[0] for b in new_bones if b[0] in existing]
    if clash:
        raise ValueError("Bones already exist: " + ", ".join(clash[:5]))
    for o in bpy.context.view_layer.objects:
        o.select_set(o == rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    inv = world.inverted()
    for name, parent, h, t in new_bones:
        if parent not in eb:
            raise ValueError("Parent bone not found: " + parent)
        b = eb.new(name)
        b.head = inv @ Vector(h)
        b.tail = inv @ Vector(t)
        b.parent = eb[parent]
        b.use_connect = False
        if (b.tail - b.head).length < MIN_BONE:
            b.tail = b.head + Vector((0, 0, -MIN_BONE))
    bpy.ops.object.mode_set(mode="OBJECT")
    for j in jobs.values():
        _write(j["obj"], j["names"], j["matrix"])
        unweighted = int((j["matrix"].sum(1) <= 1e-9).sum())
        if unweighted:
            report["warnings"].append("%s: %d vertices have no weight" % (j["obj"].name, unweighted))
        if not any(m.type == "ARMATURE" for m in j["obj"].modifiers):
            mod = j["obj"].modifiers.new("Armature", "ARMATURE")
            mod.object = rig
    report["new_bones"] = len(new_bones)
    report["bones_total"] = len(rig.data.bones)
    return report


def _replace_rows(job, rows):
    """Replace whole weight rows (vertex -> {bone: w}); adds columns for new bone names."""
    for i, row in rows.items():
        job["matrix"][i, :] = 0.0
        for name, w in row.items():
            if name not in job["names"]:
                job["names"].append(name)
                job["matrix"] = np.hstack([job["matrix"], np.zeros((len(job["matrix"]), 1))])
            job["matrix"][i, job["names"].index(name)] += w


def vrm(bpy, rig, spec):
    from mathutils import Matrix
    conf = spec.get("vrm")
    if not conf:
        raise ValueError("SPEC has no 'vrm'")
    ext = getattr(rig.data, "vrm_addon_extension", None)
    if ext is None:
        raise ValueError("VRM Add-on is not available")
    ctx = bpy.context
    kinds = conf.get("kinds") or []
    chains = collect_chains([b.name for b in rig.data.bones], [k["prefix"] for k in kinds])
    warnings = []
    for o in ctx.view_layer.objects:
        o.select_set(o == rig)
    ctx.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for chain, bones in chains.items():
        if chain + "_end" in eb:
            continue
        last = eb[bones[-1]]
        e = eb.new(chain + "_end")
        e.head = last.tail.copy()
        e.tail = last.tail + (last.tail - last.head).normalized() * 0.02
        e.parent = last
        e.use_connect = False
        e.use_deform = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in rig.pose.bones:
        b.matrix_basis = Matrix.Identity(4)
    ctx.view_layer.update()
    ext.spec_version = "1.0"
    report = {"chains": len(chains), "end_bones": len(chains)}
    human = conf.get("humanoid") or {}
    if human:
        got = {}
        for name, prop in ext.vrm1.humanoid.human_bones.human_bone_name_to_human_bone().items():
            if name.value in human and human[name.value] in rig.data.bones:
                prop.node.bone_name = human[name.value]
                got[name.value] = human[name.value]
        report["humanoid_assigned"] = len(got)
        missing = [k for k in human if k not in got]
        if missing:
            warnings.append("Humanoid bones not assigned: " + ", ".join(missing))
    sb = ext.spring_bone1
    col_uuid = {}
    prefix = conf.get("collider_prefix", "Collider_")
    for c in conf.get("colliders") or []:
        bone = rig.data.bones.get(c["bone"])
        if bone is None:
            warnings.append("Collider bone not found: " + c["bone"])
            continue
        length = bone.length
        col = sb.add_collider(ctx, rig)
        col.node.bone_name = c["bone"]
        if c["shape"] == "sphere":
            col.shape_type = "Sphere"
            col.shape.sphere.offset = (0, length * c["start"], 0)
            col.shape.sphere.radius = c["radius"]
        else:
            col.shape_type = "Capsule"
            col.shape.capsule.offset = (0, length * c["start"], 0)
            col.shape.capsule.tail = (0, length * c["end"], 0)
            col.shape.capsule.radius = c["radius"]
        col.reset_bpy_object(ctx, rig)
        if col.bpy_object:
            col.bpy_object.name = prefix + c["name"]
        col_uuid[c["name"]] = str(col.uuid)
    grp_uuid = {}
    for gname, members in (conf.get("groups") or {}).items():
        grp = sb.add_collider_group()
        grp.vrm_name = gname
        grp_uuid[gname] = str(grp.uuid)
        for member in members:
            if member not in col_uuid:
                warnings.append("Group %s: collider not found: %s" % (gname, member))
                continue
            grp = next(x for x in sb.collider_groups if x.uuid == grp_uuid[gname])   # refetch after add
            ref = grp.add_collider()
            ref.collider_uuid = col_uuid[member]
    springs = []
    for chain, bones in chains.items():
        kind = next(k for k in kinds if chain.startswith(k["prefix"]))
        sp = sb.add_spring()
        sp.vrm_name = chain
        index = len(sb.springs) - 1
        for name in bones + [chain + "_end"]:
            joint = sb.springs[index].add_joint()
            joint.node.bone_name = name
            joint.stiffness = kind["stiffness"]
            joint.gravity_power = kind["gravity"]
            joint.gravity_dir = (0, 0, -1)
            joint.drag_force = kind["drag"]
            joint.hit_radius = kind["hit_radius"]
        for gname in kind.get("groups", []):
            if gname not in grp_uuid:
                warnings.append("Spring %s: collider group not found: %s" % (chain, gname))
                continue
            ref = sb.springs[index].add_collider_group()
            ref.collider_group_uuid = grp_uuid[gname]
        springs.append({"name": chain, "joints": bones + [chain + "_end"], "stiffness": kind["stiffness"],
                        "gravity": kind["gravity"], "drag": kind["drag"], "hit_radius": kind["hit_radius"],
                        "groups": kind.get("groups", [])})
    for k in kinds:
        if not any(c.startswith(k["prefix"]) for c in chains):
            warnings.append("No chain matched the kind prefix: " + k["prefix"])
    sb.enable_animation = False
    ctx.view_layer.update()
    report.update(colliders=len(sb.colliders), collider_groups=len(sb.collider_groups), springs=springs,
                  bones_total=len(rig.data.bones), warnings=warnings)
    return report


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
    descriptor, temporary = tempfile.mkstemp(prefix=".lida-spring-build-", suffix=".blend", dir=path.parent)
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
    for name in ("build", "vrm"):
        sub = commands.add_parser(name)
        sub.add_argument("--input", required=True, type=Path)
        sub.add_argument("--spec", required=True, type=Path)
        sub.add_argument("--out", required=True, type=Path)
        sub.add_argument("--report", required=True, type=Path)
        if name == "vrm":
            sub.add_argument("--vrm-addon", default="bl_ext.user_default.vrm", help="module name of the installed VRM Add-on")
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
        out_path = _new_output(args.out)
        source = args.input.expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".blend":
            raise ValueError("Input must be an existing .blend file")
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        before = _file_hash(source)
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        if args.command == "vrm":
            bpy.ops.preferences.addon_enable(module=args.vrm_addon)
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
        rig = bpy.data.objects.get(spec.get("rig", "Armature"))
        if rig is None or rig.type != "ARMATURE":
            raise ValueError("Armature not found: " + str(spec.get("rig")))
        result = build(bpy, rig, spec) if args.command == "build" else vrm(bpy, rig, spec)
        _save_candidate(bpy, out_path)
        if _file_hash(source) != before:
            raise RuntimeError("Input SHA changed during command")
        report = {"schema": REPORT_SCHEMA, "command": args.command,
                  "status": "warning" if result["warnings"] else "ok",
                  "input": {"name": source.name, "sha256": before, "unchanged_after_command": True},
                  "out": out_path.name, "unverified": UNVERIFIED, **result}
        code = 2 if result["warnings"] else 0
        _write_report(report_path, report)
        print(json.dumps({"command": args.command, "status": report["status"], "warnings": len(result["warnings"]),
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
