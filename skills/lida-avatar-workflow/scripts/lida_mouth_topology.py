# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Adjust explicitly marked interiors between lips and cheeks on an unrigged copy."""

import math


def _group(obj, name):
    group = obj.vertex_groups.get(name)
    if group is None:
        raise ValueError("Missing group: " + name)
    ids = {v.index for v in obj.data.vertices
           if any(g.group == group.index and g.weight > 0 for g in v.groups)}
    if not ids:
        raise ValueError("Empty group: " + name)
    return ids


def _continuous(vert, uv_layers):
    for layer in uv_layers:
        values = [loop[layer].uv for loop in vert.link_loops]
        if any((uv - values[0]).length > 1e-6 for uv in values):
            return False
    return True


def _quadrangulate(bm, polygon):
    """Split an even convex patch into quads without creating any vertices."""
    import bmesh
    if len(polygon.verts) % 2:
        raise ValueError("Odd boundary. Select a different patch for quad topology")
    result = []
    while len(polygon.verts) > 4:
        ring = list(polygon.verts)
        choices = [(a, ring[(i + 3) % len(ring)]) for i, a in enumerate(ring)]
        a, b = min(choices, key=lambda pair: (pair[0].co - pair[1].co).length_squared)
        if bm.edges.get((a, b)):
            raise ValueError("Existing edge across the mouth patch")
        new, _ = bmesh.utils.face_split(polygon, a, b)
        if len(new.verts) != 4:
            polygon, new = new, polygon
        result.append(new)
    return result + [polygon]


def _pre_rig_mesh(face):
    if face.type != "MESH" or face.mode != "OBJECT" or face.data.is_editmode:
        raise ValueError("Expected an Object Mode face mesh")
    mesh = face.data
    if mesh.shape_keys or face.find_armature() or face.modifiers or face.parent_type == "BONE":
        raise ValueError("Inspect only. Use the pre-rig, pre-key base without modifiers")
    return mesh


def mouth_candidate(face, region="Mouth_Field", locked="Mouth_Lock",
                    quads_only=True, max_angle=12):
    """One conservative pass on a painted patch. Never edit the source or save."""
    import bpy
    import bmesh
    mesh = _pre_rig_mesh(face)
    if not 0 < max_angle < 90:
        raise ValueError("Invalid local normal tolerance")
    field, fixed = _group(face, region), _group(face, locked)
    if field & fixed:
        raise ValueError("Protected vertices in the reduction field")
    # Keep original per-corner shading, including artist-edited normals.
    normals = {(loop.vertex_index, poly.index): mesh.corner_normals[i].vector.copy()
               for poly in mesh.polygons for i in poly.loop_indices
               for loop in [mesh.loops[i]]}
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        bm.verts.ensure_lookup_table()
        source = bm.verts.layers.int.new("source_vertex")
        original = bm.faces.layers.int.new("source_polygon")
        for v in bm.verts:
            v[source] = v.index
        for f in bm.faces:
            f[original] = f.index
        threshold = math.cos(math.radians(max_angle))
        uvs = list(bm.loops.layers.uv.values())
        targets, occupied = [], set()
        for index in sorted(field):
            v = bm.verts[index]
            faces = list(v.link_faces)
            ring = {p for f in faces for p in f.verts}
            if (not v.is_manifold or not faces or ring & occupied
                    or any(p.index not in field or not p.is_manifold for p in ring)
                    or any(e.seam or not e.smooth or not e.is_manifold for f in faces for e in f.edges)
                    or len({f.material_index for f in faces}) != 1
                    or any(not f.smooth or f.normal.dot(v.normal) < threshold for f in faces)
                    or any(not _continuous(p, uvs) for p in ring)
                    or (quads_only and (len(ring) - 1) % 2)):
                continue
            # A shared normal is needed where several original faces become one.
            if any(normals[p.index, f.index].dot(normals[p.index, p.link_faces[0].index]) < .9999
                   for p in ring for f in p.link_faces):
                continue
            targets.append(v)
            occupied.update(ring)
        if not targets:
            raise ValueError("No safe interior vertices. Keep the original")
        replacements = {}
        for v in targets:
            old = list(v.link_faces)
            direction = v.normal.copy()
            vertices = {p for f in old for p in f.verts if p != v}
            anchor = next(iter(vertices))
            for p in vertices:
                replacements[p[source]] = normals[p[source], p.link_faces[0][original]]
            bmesh.ops.dissolve_verts(bm, verts=[v], use_face_split=False, use_boundary_tear=False)
            patch = [f for f in anchor.link_faces if set(f.verts) == vertices]
            if len(patch) != 1:
                raise ValueError("Unsafe or concave patch. Narrow the selection")
            patch[0].normal_update()
            if quads_only:
                faces = _quadrangulate(bm, patch[0])
            else:
                faces = bmesh.ops.triangulate(bm, faces=patch)["faces"]
            for f in faces:
                f.normal_update()
                if f.normal.dot(direction) < threshold or f.calc_area() <= 0:
                    raise ValueError("Patch changed surface orientation")
                if any(not loop.is_convex or loop.calc_angle() > math.radians(178) for loop in f.loops):
                    raise ValueError("Flattened corner. Use a different field or triangulate")
                f[original] = -1
                f.smooth = True
        if len(bm.verts) != len(mesh.vertices) - len(targets):
            raise ValueError("Unexpected vertex loss")
        bm.verts.index_update()
        bm.faces.index_update()
        vertex_map = [v[source] for v in bm.verts]
        face_map = [f[original] for f in bm.faces]
        if not fixed.issubset(vertex_map):
            raise ValueError("Lost a protected vertex")
        bm.verts.layers.int.remove(source)
        bm.faces.layers.int.remove(original)
        candidate = face.copy()
        candidate.data = mesh.copy()
        out = candidate.data
        bm.to_mesh(out)
        out.update()
        if any((p.co - mesh.vertices[vertex_map[p.index]].co).length > 1e-7 for p in out.vertices):
            raise ValueError("Retained vertex moved")
        restored = []
        for poly in out.polygons:
            fi = face_map[poly.index]
            for vi in poly.vertices:
                old_vi = vertex_map[vi]
                restored.append(normals[old_vi, fi] if fi >= 0 else replacements[old_vi])
        out.normals_split_custom_set(restored)
        candidate.name = face.name + "_MouthField"
        bpy.context.collection.objects.link(candidate)
        return {"source": face.name, "candidate": candidate.name, "before": len(mesh.vertices),
                "after": len(out.vertices), "removed": len(targets), "protected": len(fixed),
                "unverified": ["silhouette and UV appearance", "opening and weights",
                               "toon lighting", "target playback"]}
    finally:
        bm.free()


def support_candidate(face, edge_indices, region="Mouth_Field", locked="Mouth_Lock"):
    """Insert a midpoint loop through a selected ring of opposite quad edges."""
    import bpy
    import bmesh
    mesh = _pre_rig_mesh(face)
    field, fixed = _group(face, region), _group(face, locked)
    if field & fixed:
        raise ValueError("Protected vertices in the support field")
    ids = list(edge_indices)
    if not ids or any(type(i) is not int or not 0 <= i < len(mesh.edges) for i in ids):
        raise ValueError("Select a complete edge ring")
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.edges.ensure_lookup_table()
        edges = {bm.edges[i] for i in ids}
        if any(not e.is_manifold or e.seam or not e.smooth or e.calc_length() < 1e-8
               or any(v.index not in field for v in e.verts) for e in edges):
            raise ValueError("Ring crosses a field boundary, seam or crease")
        faces = {f for e in edges for f in e.link_faces}
        pairs = {}
        for f in faces:
            cut = [e for e in f.edges if e in edges]
            if (len(f.verts) != 4 or len(cut) != 2 or not f.smooth
                    or len({v for e in cut for v in e.verts}) != 4):
                raise ValueError("Require opposite edges on every smooth quad of a closed ring")
            pairs[f] = cut
        # Reject unrelated strips and accidental multi-ring selections.
        pending = [next(iter(faces))]
        seen = set()
        while pending:
            f = pending.pop()
            if f not in seen:
                seen.add(f)
                pending.extend(other for e in pairs[f] for other in e.link_faces)
        if seen != faces or len({f.material_index for f in faces}) != 1:
            raise ValueError("Select one continuous ring on one material")
        # Interpolate per face so existing split normals elsewhere stay intact.
        corners = {(poly.index, mesh.loops[i].vertex_index): mesh.corner_normals[i].vector.copy()
                   for poly in mesh.polygons for i in poly.loop_indices}
        sources = {v: (v.index,) for v in bm.verts}
        polygons = {f: f.index for f in bm.faces}
        mid = {}
        for edge in sorted(edges, key=lambda e: e.index):
            ends = tuple(v.index for v in edge.verts)
            _, v = bmesh.utils.edge_split(edge, edge.verts[0], .5)
            sources[v] = ends
            mid[edge] = v
        for f, (a, b) in pairs.items():
            new, _ = bmesh.utils.face_split(f, mid[a], mid[b])
            polygons[new] = polygons[f]
            if any(len(q.verts) != 4 or q.calc_area() < 1e-14 for q in (f, new)):
                raise ValueError("Invalid support quad")
        bm.verts.index_update()
        bm.faces.index_update()
        verts = [sources[v] for v in bm.verts]
        parents = [polygons[f] for f in bm.faces]
        out = mesh.copy()
        bm.to_mesh(out)
        out.update()
        restored = []
        for poly in out.polygons:
            fi = parents[poly.index]
            for vi in poly.vertices:
                ends = verts[vi]
                normal = corners[fi, ends[0]]
                if len(ends) == 2:
                    normal = (normal + corners[fi, ends[1]]).normalized()
                restored.append(normal)
        out.normals_split_custom_set(restored)
        candidate = face.copy()
        candidate.data = out
        candidate.name = face.name + "_MouthSupport"
        bpy.context.collection.objects.link(candidate)
        return {"source": face.name, "candidate": candidate.name, "before": len(mesh.vertices),
                "after": len(out.vertices), "added": len(mid), "protected": len(fixed),
                "unverified": ["loop placement and lip volume", "opening and weights",
                               "UV and toon appearance", "target playback"]}
    finally:
        bm.free()
