# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Import into a Blender build script. No file I/O or edits on import.

Coordinates are in a shared mouth frame (+X across, +Y back, +Z up).
Use the same units and number of sections for all shapes. See mouth-shapes.md.
"""
from itertools import combinations
import math


def edge_heights(top, bottom, show, *, inset, upper=.19, lower=.14):
    """Central incisal Z targets, given measured opening and visible fractions.

    inset is a distance in the input units, not a fraction. For a closed mouth
    measure it from the available pocket, including any lip overlap.
    """
    if show not in ('hidden', 'upper', 'lower', 'both', 'grin'):
        raise ValueError('unknown dental visibility')
    if not all(map(math.isfinite, (top, bottom, upper, lower, inset))) or inset <= 0:
        raise ValueError('expected finite values and a positive hiding distance')
    gap = top - bottom
    if show == 'hidden':
        return max(top, bottom) + inset, min(top, bottom) - inset
    if gap <= 0 or not (0 < upper < 1 and 0 < lower < 1):
        raise ValueError('measure the open mouth and specify fractions between zero and one')
    if show == 'both' and upper + lower >= 1:
        raise ValueError('leave an opening between the teeth')
    if show == 'grin':
        # Projection overlap only. Stagger depth and test actual surfaces.
        return bottom + .26 * gap, bottom + .36 * gap
    return (top - upper * gap if show in ('upper', 'both') else top + inset,
            bottom + lower * gap if show in ('lower', 'both') else bottom - inset)


def arch(side, *, half_width, edge_z, rise, front_y, sweep, height, thickness,
         x0=0., rear_lift=0., taper=.30, sections=41):
    """Return closed mesh (vertices, faces). All lengths use the mouth frame."""
    lengths = half_width, height, sweep, thickness
    if not all(math.isfinite(a) and a > 0 for a in lengths):
        raise ValueError('arch dimensions must be positive and finite')
    if not all(map(math.isfinite, (edge_z, rise, front_y, x0, rear_lift, taper))):
        raise ValueError('non-finite arch parameter')
    if side not in ('upper', 'lower') or not 0 <= taper < 1:
        raise ValueError('expected upper/lower and 0 <= taper < 1')
    if not isinstance(sections, int) or sections < 5 or sections % 2 == 0:
        raise ValueError('use an odd section count >= 5')
    sign = 1 if side == 'upper' else -1
    profile = ((.42, 1.), (.10, .79), (0., .23), (.105, .065),
               (.36, 0.), (.84, .128), (1., .76))
    vertices, faces = [], []
    count = len(profile)
    for i in range(sections):
        t = 2 * i / (sections - 1) - 1
        u = t * (1.28 - .28 * t * t)
        end = max(0., (abs(t) - .87) / .13) ** 2
        width = 1. - taper * end
        x = x0 + half_width * u
        y = front_y + sweep * (.58 * u**2 + .42 * t**4)
        z = edge_z + rise * (.75 * u**2 + .25 * t**4) + rear_lift * t**8
        for j, (a, b) in enumerate(profile):
            # Turn the cross-section inwards towards the molars.
            offset = (a - .5) * width
            vertices.append((x - .52 * thickness * t**5 * offset,
                             y + (.5 + offset) * thickness,
                             z + sign * height * (.45 + (b - .45) * width) * (1 - .24*t*t)))
            if i:
                s = (i - 1) * count
                p, q = s + j, s + (j + 1) % count
                faces.append((p, q, q + count, p + count)[::sign])
    faces.append(tuple(range(count))[::-sign])
    faces.append(tuple(range(len(vertices) - count, len(vertices)))[::sign])
    return vertices, faces


def create_arch(name, side, profiles, face, material, *, to_local=None, collection=None):
    """Create ONE new arch in face local coordinates on a working copy.

    profiles maps Basis and selected existing face key names to arch kwargs.
    The caller assigns the appropriate head/jaw binding before export.
    """
    import bpy
    if name in bpy.data.objects or not name or not material:
        raise ValueError('provide a fresh object name and an enamel material')
    if 'Basis' not in profiles or not face.data.shape_keys:
        raise ValueError('expected a neutral profile and a keyed face')
    keys = face.data.shape_keys.key_blocks
    if not face.data.shape_keys.use_relative or keys[0].name != 'Basis':
        raise ValueError('expected relative face keys with Basis')
    poses = {}
    for key, spec in profiles.items():
        if key not in keys or (key != 'Basis' and keys[key].relative_key != keys[0]):
            raise ValueError('expected a Basis-relative face key: ' + key)
        if key != 'Basis' and abs(keys[key].value) > 1e-6:
            raise ValueError('reset the face before building')
        verts, faces = arch(side, **spec)
        poses[key] = [tuple(to_local(p)) for p in verts] if to_local else verts
        if not all(len(p) == 3 and all(map(math.isfinite, p)) for p in poses[key]):
            raise ValueError("invalid mouth frame transform")
    if len({len(v) for v in poses.values()}) != 1:
        raise ValueError('section count differs between keys')
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(poses['Basis'], [], faces)
    mesh.materials.append(material)
    if to_local:
        # A reflected mouth frame must still yield outward normals.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        if bm.calc_volume(signed=True) < 0:
            bm.faces.ensure_lookup_table()
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
        bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.collection).objects.link(obj)
    obj.parent = face
    obj.shape_key_add(name='Basis', from_mix=False)
    for key, pts in poses.items():
        if key == 'Basis':
            continue
        block = obj.shape_key_add(name=key, from_mix=False)
        block.value = 0.
        block.data.foreach_set('co', [v for p in pts for v in p])
        driver = block.driver_add('value').driver
        driver.type = 'AVERAGE'
        ref = driver.variables.new()
        ref.type = 'SINGLE_PROP'
        target = ref.targets[0]
        target.id_type = 'KEY'
        target.id = face.data.shape_keys
        target.data_path = keys[key].path_from_id('value')
    bpy.context.view_layer.update()
    return obj


def intersections(objects):
    """Test evaluated surfaces in world space. Does not infer visibility."""
    import bpy
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    trees = {}
    for ob in objects:
        obj = ob.evaluated_get(deps)
        if obj.type != 'MESH' or not obj.data.polygons or ob.name in trees:
            raise ValueError('provide distinct nonempty mesh objects')
        trees[ob.name] = BVHTree.FromPolygons(
            [obj.matrix_world @ v.co for v in obj.data.vertices],
            [p.vertices[:] for p in obj.data.polygons])
    return [(a, b, len(pairs)) for a, b in combinations(trees, 2)
            if (pairs := trees[a].overlap(trees[b]))]


def sweep(face, upper, lower, keys, *, tongue=None, steps=10):
    """Linear transitions on a neutral driver-linked face. Restore inputs on exit."""
    import bpy
    if not isinstance(steps, int) or steps < 2:
        raise ValueError('include intermediate weights')
    names = list(keys)
    if not names or len(set(names)) != len(names) or 'Basis' in names:
        raise ValueError('specify distinct expression keys without Basis')
    blocks = face.data.shape_keys.key_blocks
    selected = {k: blocks[k] for k in names}
    objects = [face, upper, lower] + ([tongue] if tongue is not None else [])
    for obj in objects:
        sk = obj.data.shape_keys
        if sk and any(abs(k.value) > 1e-6 for k in list(sk.key_blocks)[1:]):
            raise ValueError('start with neutral keys: ' + obj.name)
    if any(b.mute or b.slider_max < 1 or b.slider_min > 0 for b in selected.values()):
        raise ValueError('requested face keys must allow the full 0 to 1 range')
    hits, samples = [], 0
    original = {k: b.value for k, b in selected.items()}
    try:
        for a, b in combinations(['Basis'] + names, 2):
            for i in range(steps + 1):
                t = i / steps
                for key, block in selected.items():
                    block.value = 1-t if key == a else t if key == b else 0.
                pairs = intersections(objects)
                for obj in objects:
                    sk = obj.data.shape_keys
                    for key in names:
                        if obj != face and (not sk or key not in sk.key_blocks):
                            if obj == upper or obj == lower:
                                raise ValueError('missing dental key: ' + obj.name + '/' + key)
                            continue
                        expected = 1-t if key == a else t if key == b else 0.
                        block = sk.key_blocks[key]
                        if block.mute or abs(block.value - expected) > 1e-5:
                            raise ValueError('check sync: ' + obj.name + '/' + key)
                samples += 1
                if pairs:
                    hits.append(dict(start=a, end=b, weight=t, contacts=pairs))
    finally:
        for key, value in original.items():
            selected[key].value = value
        bpy.context.view_layer.update()
    return dict(samples=samples, hits=hits)
