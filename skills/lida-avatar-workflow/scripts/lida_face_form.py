# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Masked face adjustments and full-eye lens candidates. No registration or file IO."""

import numpy as np


def _number(x, name):
    x = float(x)
    if not np.isfinite(x) or x <= 0:
        raise ValueError(name + " must be finite and positive")
    return x


def _points(points):
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or not len(p) or not np.isfinite(p).all():
        raise ValueError("Expected finite Nx3 coordinates")
    return p


def _weights(mask, n):
    w = np.asarray(mask, dtype=float)
    if w.shape != (n,) or not np.all((w >= 0) & (w <= 1)) or not w.any():
        raise ValueError("Expected a nonempty mask with weights in [0,1]")
    return w * w * (3 - 2 * w)


def _check_ridge(p, x, active, ridge):
    """At matching heights, the locked frontal silhouette must precede the jaw."""
    for sign in (-1, 1):
        side = sign * x > 0
        band = side & active
        if not band.any():
            continue
        anchors = p[side & ridge]
        heights, index = np.unique(anchors[:, 2], return_index=True)
        z = p[band, 2]
        if not len(heights) or z.min() < heights[0] or z.max() > heights[-1]:
            raise ValueError("Front ridge must span the jaw heights on each affected side")
        front_y = np.interp(z, heights, anchors[index, 1])
        front_x = np.interp(z, heights, anchors[index, 0])
        if np.any(p[band, 1] <= front_y) or np.any(sign * (p[band, 0] - front_x) > 1e-5):
            raise ValueError("Jaw must be behind and no wider than the front ridge")


def face_offsets(points, locked, eyes=(), jaw=None, mid_x=0.0):
    """World mm, front -Y. eyes: (mask, center, radius including clearance, cap).
    jaw: (mask, inward distance, frontal ridge mask). The ridge is locked too.
    """
    p = _points(points)
    used = _weights(locked, len(p)) > 0
    deltas = {}
    if jaw is not None:
        ridge = _weights(jaw[2], len(p)) > 0
        used |= ridge

    def claim(mask):
        w = _weights(mask, len(p))
        if np.any(used & (w > 0)):
            raise ValueError("Overlapping masks or locked vertices")
        used[w > 0] = True
        return w

    wrap = np.zeros_like(p)
    for mask, center, radius, cap in eyes:
        w = claim(mask)
        active = w > 0
        c = np.asarray(center, dtype=float)
        if c.shape != (3,) or not np.isfinite(c).all():
            raise ValueError("Invalid eye center")
        v = p[active] - c
        depth2 = _number(radius, "radius") ** 2 - v[:, 0] ** 2 - v[:, 2] ** 2
        if np.any(depth2 <= 0) or np.any(v[:, 1] >= 0):
            raise ValueError("Eye mask outside the front hemisphere")
        # Hold the frontal projection. Do not push through the clearance surface.
        dy = np.clip(-np.sqrt(depth2) - v[:, 1], 0, _number(cap, "cap"))
        wrap[active, 1] = w[active] * dy
    if wrap.any():
        deltas["Eye_Wrap"] = wrap
    if jaw is not None:
        mask, distance, _ = jaw
        w = claim(mask)
        x = p[:, 0] - float(mid_x)
        dx = w * _number(distance, "jaw distance")
        if not np.isfinite(x).all() or np.any((w > 0) & (dx >= np.abs(x))):
            raise ValueError("Jaw would cross the midline")
        _check_ridge(p, x, w > 0, ridge)
        delta = np.zeros_like(p)
        delta[:, 0] = -np.sign(x) * dx
        deltas["Jaw_Inset"] = delta
    # Reject conflicting weights at split seams. Do not move a protected copy.
    if deltas:
        _, first, inv = np.unique(p, axis=0, return_index=True, return_inverse=True)
        for delta in deltas.values():
            if not np.allclose(delta, delta[first[inv.ravel()]], atol=1e-6, rtol=0):
                raise ValueError("Split seam has inconsistent displacement")
    return deltas


def lens_surface(points, triangles, gap_mm):
    """Offset one consistently outward, closed L1 mesh along area-weighted normals."""
    p = _points(points)
    t = np.asarray(triangles)
    if (t.ndim != 2 or t.shape[1] != 3 or not len(t) or t.dtype.kind not in "ui"
            or t.min() < 0 or t.max() >= len(p)):
        raise ValueError("Invalid triangle indices")
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    pairs = set(map(tuple, edges.tolist()))
    if len(pairs) != len(edges) or any((b, a) not in pairs for a, b in pairs):
        raise ValueError("Need a closed, consistently oriented eye without open edges")
    adj = [[] for _ in p]
    for a, b in pairs:
        adj[a].append(b)
    seen, todo = {0}, [0]
    while todo:
        for j in adj[todo.pop()]:
            if j not in seen:
                seen.add(j)
                todo.append(j)
    if len(seen) != len(p):
        raise ValueError("Use one connected eyeball per call")
    a, b, c = (p[i] for i in t.T)
    normals = np.cross(b - a, c - a)
    if np.any(np.linalg.norm(normals, axis=1) < 1e-10) or np.sum(normals * (a - p.mean(0))) <= 0:
        raise ValueError("Degenerate or reversed eye")
    n = np.zeros_like(p)
    for i in t.T:
        np.add.at(n, i, normals)
    lengths = np.linalg.norm(n, axis=1)
    if np.any(lengths < 1e-10):
        raise ValueError("Undefined vertex normal")
    q = p + n * (_number(gap_mm, "gap") / lengths[:, None])
    u, v, w = (q[i] for i in t.T)
    if np.any(np.sum(np.cross(v - u, w - u) * normals, axis=1) <= 0):
        raise ValueError("Offset folded a triangle")
    return q


def _world(obj):
    import bpy
    if obj.type != "MESH" or obj.mode != "OBJECT" or obj.data.is_editmode:
        raise ValueError("Use a mesh in Object Mode")
    scale = 1000 * bpy.context.scene.unit_settings.scale_length
    matrix = np.array(obj.matrix_world, dtype=float)[:3] * scale
    axes = matrix[:, :3]
    if np.linalg.det(axes) <= 0:
        raise ValueError("Resolve mirrored or singular object transforms first")
    keys = obj.data.shape_keys
    basis = keys.reference_key.data if keys else obj.data.vertices
    p = _points([v.co[:] for v in basis]) @ axes.T + matrix[:, 3]
    return p, np.linalg.inv(axes).T


def _offset_globe(mesh, points, gap_mm):
    # A closed pole may be one n-gon with collinear boundary samples. Use a
    # temporary center fan for its normals, never write the triangulation back.
    mesh.calc_loop_triangles()
    centers, triangles = [], []
    caps = {poly.index: list(poly.vertices) for poly in mesh.polygons if len(poly.vertices) > 4}
    for tri in mesh.loop_triangles:
        if tri.polygon_index not in caps:
            triangles.append(tri.vertices[:])
    for ring in caps.values():
        i = len(points) + len(centers)
        centers.append(points[ring].mean(axis=0))
        triangles.extend((a, b, i) for a, b in zip(ring, ring[1:] + ring[:1]))
    extended = np.vstack([points, centers]) if centers else points
    shell = lens_surface(extended, triangles, gap_mm)[:len(points)]
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    faces = [poly.vertices[:] for poly in mesh.polygons]
    outer = BVHTree.FromPolygons(shell, faces)
    inner = BVHTree.FromPolygons(points, faces)
    if inner.overlap(outer):
        raise ValueError("Lens intersects the globe")
    for point in points:
        nearest, normal, _, _ = outer.find_nearest(point)
        if nearest is None or (Vector(point) - nearest).dot(normal) >= 0:
            raise ValueError("Lens does not fully enclose the globe")
    return shell


def _group(obj, name):
    group = obj.vertex_groups.get(name)
    if group is None:
        raise ValueError("Missing vertex group: " + name)
    return [next((g.weight for g in v.groups if g.group == group.index), 0)
            for v in obj.data.vertices]


def _candidate(obj, suffix):
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = obj.name + suffix
    return copy


def _link(obj, copy):
    import bpy
    bpy.context.collection.objects.link(copy)
    return {"source": obj.name, "candidate": copy.name,
            "unverified": ["rendered silhouettes and gaze", "intersections and blink",
                           "rig and export playback", "material and outline in target"]}


def face_candidate(face, locked="Face_Lock", eyes=(), jaw=None, mid_x=0.0):
    """Like face_offsets, with vertex group names. Add independent relative sliders."""
    p, to_local = _world(face)
    keys = face.data.shape_keys
    if keys and not keys.use_relative:
        raise ValueError("Absolute shape keys are unsupported")
    specs = [(_group(face, name), c, radius, cap) for name, c, radius, cap in eyes]
    band = None if jaw is None else (_group(face, jaw[0]), jaw[1], _group(face, jaw[2]))
    changes = face_offsets(p, _group(face, locked), specs, band, mid_x)
    if not changes:
        raise ValueError("No correction needed or no movable points")
    if keys and any(name in keys.key_blocks for name in changes):
        raise ValueError("Use the source before adding correction keys")
    copy = _candidate(face, "_Form")
    if not keys:
        copy.shape_key_add(name="Basis", from_mix=False)
    stats = {}
    for name, delta in changes.items():
        key = copy.shape_key_add(name=name, from_mix=False)
        local = delta @ to_local
        for i in np.flatnonzero(delta.any(axis=1)):
            v = key.data[int(i)]
            v.co = np.array(v.co) + local[i]
        key.value = 1.0
        stats[name] = float(np.max(np.abs(delta)))
    return {**_link(face, copy), "max_mm": stats}


def lens_candidate(eye, gap_mm, flat_gap_mm, alpha=0.06):
    """Copy the whole L1 surface and armature binding. Never copy outline modifiers."""
    import bpy
    p, to_local = _world(eye)
    keys = eye.data.shape_keys
    if keys and (not keys.use_relative or "Lens_Flat" in keys.key_blocks):
        raise ValueError("Use relative L1 keys without a pre-existing Lens_Flat")
    if any(m.type != "ARMATURE" for m in eye.modifiers):
        raise ValueError("Use a clean L1 mesh with only the eye binding")
    if not 0 < alpha < 1 or not 0 < flat_gap_mm < gap_mm:
        raise ValueError("Require 0 < alpha < 1 and 0 < flat_gap_mm < gap_mm")
    delta = (_offset_globe(eye.data, p, gap_mm) - p) @ to_local
    copy = _candidate(eye, "_L2_Cornea")
    mesh = copy.data
    mesh.materials.clear()
    mat = bpy.data.materials.new("L2_Cornea")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    mat.diffuse_color = (0.8, 0.8, 0.8, alpha)
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    copy.visible_shadow = False
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    for edge in mesh.edges:
        edge.use_edge_sharp = False
    if mesh.has_custom_normals:
        mesh.normals_split_custom_set([(0, 0, 0)] * len(mesh.loops))
    if keys:
        # Keep every relative expression delta unchanged on the duplicate.
        for key in mesh.shape_keys.key_blocks:
            coords = np.array([v.co[:] for v in key.data])
            key.data.foreach_set("co", (coords + delta).astype("f").ravel())
    source = keys.reference_key.data if keys else eye.data.vertices
    base = np.array([v.co[:] for v in source])
    mesh.vertices.foreach_set("co", (base + delta).astype("f").ravel())
    mesh.update()
    if not keys:
        copy.shape_key_add(name="Basis", from_mix=False)
    flat = copy.shape_key_add(name="Lens_Flat", from_mix=False)
    flat.data.foreach_set("co", (base + delta * (flat_gap_mm / gap_mm)).astype("f").ravel())
    return {**_link(eye, copy), "vertices": len(p), "gap_mm": gap_mm, "flat_gap_mm": flat_gap_mm}
