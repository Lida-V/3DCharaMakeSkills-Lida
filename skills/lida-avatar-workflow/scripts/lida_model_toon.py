# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Build fresh EEVEE toon graphs from model-specific, sampled sRGB palettes."""
import json
import math
import re
from contextlib import contextmanager


def _color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("Use sRGB #RRGGBB samples")
    rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb)


def _unit(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 <= x <= 1:
        raise ValueError("Expected finite value in [0,1]")
    return x


def palette(profile):
    """Normalize painted light and shadow samples against the source albedo."""
    unknown = set(profile) - {"part", "albedo", "bands", "gloss", "rim", "evidence", "outline", "nose"}
    if unknown or not all(isinstance(profile.get(key), str) and profile[key].strip()
                          for key in ("part", "evidence")):
        raise ValueError("Specify part and reference evidence. Check profile fields")
    _nose_config(profile)
    ink_profile(profile["part"], override=profile.get("outline"))
    base = _color(profile["albedo"])
    bands = profile["bands"]
    if not 2 <= len(bands) <= 8 or bands[0][0] != 0:
        raise ValueError("Provide 2-8 levels beginning at zero")
    result = []
    for cut, sample in bands:
        cut = _unit(cut)
        if result and cut <= result[-1][0]:
            raise ValueError("Light levels must be strictly increasing")
        color = _color(sample)
        if any(c > 0 and b == 0 for c, b in zip(color, base)):
            raise ValueError("Choose a nonzero representative albedo sample")
        result.append((cut, tuple(c / b if b else 1 for c, b in zip(color, base))))
    for name in ("gloss", "rim"):
        if name in profile:
            channel = profile[name]
            if len(channel) != (3 if name == "gloss" else 2):
                raise ValueError("Expected color, cutoff, and roughness for gloss only")
            _color(channel[0])
            for x in channel[1:]:
                _unit(x)
    return result


def _source(material):
    if not material or not material.node_tree or material.surface_render_method == "BLENDED":
        raise ValueError("Select opaque node materials only")
    output = material.node_tree.get_output_node("EEVEE")
    links = output.inputs["Surface"].links if output else []
    node = links[0].from_node if links else None
    if not node or node.type != "BSDF_PRINCIPLED":
        raise ValueError("Provide a clean Principled albedo source")
    if node.inputs["Alpha"].is_linked or node.inputs["Alpha"].default_value < 1:
        raise ValueError("Preserve transparent layers separately")
    if any(output.inputs[k].is_linked for k in ("Volume", "Displacement")):
        raise ValueError("Handle volume and displacement manually")
    return output, node


def _build(src, model, profile):
    # A private copy retains the texture/UV sampling network. Replace surface shading.
    material = src.copy()
    material.name = model + "_" + profile["part"] + "_Toon"
    material["toon_recipe"] = json.dumps(profile, ensure_ascii=True)
    tree = material.node_tree
    output, base = _source(material)
    start = output.location.x + 100

    def node(kind, x, y, label):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = start + x, y
        n.label = label
        return n

    link = tree.links.new
    def lit(shader, y):
        if base.inputs["Normal"].is_linked:
            link(base.inputs["Normal"].links[0].from_socket, shader.inputs["Normal"])
        channel = node("ShaderToRGB", 200, y, "EEVEE light")
        link(shader.outputs[0], channel.inputs[0])
        value = node("RGBToBW", 400, y, "Light level")
        link(channel.outputs[0], value.inputs[0])
        return value.outputs[0]

    diffuse = node("BsdfDiffuse", 0, 400, "Diffuse response")
    diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
    level = lit(diffuse, 400)
    # MixRGB supports linear multipliers above one for colored shadows.
    bands = palette(profile)
    color = None
    x = 600
    for idx, (cut, tint) in enumerate(bands[1:], 1):
        gate = node("Math", x, 420, "Band %d" % idx)
        gate.operation = "GREATER_THAN"
        link(level, gate.inputs[0])
        gate.inputs[1].default_value = cut
        mix = node("MixRGB", x, 200, "Palette %d" % idx)
        link(gate.outputs[0], mix.inputs[0])
        if color is None:
            mix.inputs[1].default_value = (*bands[0][1], 1)
        else:
            link(color, mix.inputs[1])
        mix.inputs[2].default_value = (*tint, 1)
        color = mix.outputs[0]
        x += 205
    paint = node("MixRGB", x, 200, "Original albedo x palette")
    paint.blend_type = "MULTIPLY"
    paint.inputs[0].default_value = 1
    albedo = base.inputs["Base Color"]
    if albedo.is_linked:
        link(albedo.links[0].from_socket, paint.inputs[1])
    else:
        paint.inputs[1].default_value = albedo.default_value
    link(color, paint.inputs[2])
    color = paint.outputs[0]
    for effect in ("gloss", "rim"):
        if effect not in profile:
            continue
        x += 210
        sample, cutoff, *params = profile[effect]
        if effect == "gloss":
            shader = node("BsdfAnisotropic", 0, -150, "Specular response")
            shader.inputs["Roughness"].default_value = params[0]
            signal = lit(shader, -150)
        else:
            signal = node("LayerWeight", 400, -480, "View edge").outputs["Facing"]
        gate = node("Math", x, -150 if effect == "gloss" else -480, effect)
        gate.operation = "GREATER_THAN"
        link(signal, gate.inputs[0])
        gate.inputs[1].default_value = cutoff
        mix = node("MixRGB", x, 200, effect + " color")
        link(gate.outputs[0], mix.inputs[0])
        link(color, mix.inputs[1])
        mix.inputs[2].default_value = (*_color(sample), 1)
        color = mix.outputs[0]
    emit = node("Emission", x + 210, 200, "Toon surface")
    link(color, emit.inputs["Color"])
    output.location = start + x + 430, 200
    link(emit.outputs[0], output.inputs["Surface"])
    return material


def ink_profile(part, material="", override=None):
    """Return (physical width in mm, linear RGB) or None for protected surfaces."""
    label = (part + " " + material).lower()
    if any(t in label for t in ("eye", "lash", "brow", "cornea", "lens", "iris", "pupil",
                                "sclera", "glint", "lip", "mouth", "oral", "teeth", "tooth",
                                "tongue", "tear", "socket", "\u76ee", "\u77b3", "\u776b",
                                "\u7709", "\u53e3", "\u5507", "\u6b6f", "\u820c")):
        return None
    face = any(t in label for t in ("face", "head", "skin", "\u9854", "\u808c", "\u982d"))
    if override is None:
        override = [.36, "#91555b"] if face else [.62, "#38283e"]
    if not isinstance(override, (list, tuple)) or len(override) != 2:
        raise ValueError("outline expects [positive width in mm, sRGB #RRGGBB]")
    width, tint = override
    if type(width) not in (float, int) or not math.isfinite(width) or width <= 0:
        raise ValueError("Outline width must be finite and positive")
    return float(width), _color(tint)


def add_ink_shell(obj, specs):
    """Add one reversible shell after deformation. Map each original slot to its own ink."""
    import bpy
    specs = {i: v for i, v in specs.items() if v}
    active = {p.material_index for p in obj.data.polygons}
    specs = {i: v for i, v in specs.items() if i in active}
    if not specs:
        return None
    if any(m.type == "SOLIDIFY" and m.use_flip_normals for m in obj.modifiers):
        raise ValueError("Inspect the existing inverted hull before adding another outline")
    scales = [abs(v) for v in obj.matrix_world.to_scale()]
    if min(scales) < 1e-8 or max(scales) > min(scales) * 1.001:
        raise ValueError("Use uniform object scale on the working copy for physical line widths")
    count = len(obj.material_slots)
    maximum = max(width for width, tint in specs.values())
    weights = [0.] * len(obj.data.vertices)
    for p in obj.data.polygons:
        if p.material_index in specs:
            f = specs[p.material_index][0] / maximum
            for i in p.vertices:
                weights[i] = max(weights[i], f)
    mask = obj.vertex_groups.get("OutlineMask")
    if mask:
        for v in obj.data.vertices:
            weights[v.index] *= next((g.weight for g in v.groups if g.group == mask.index), 0.)
    if not any(weights):
        raise ValueError("OutlineMask hides the entire outline")
    group = obj.vertex_groups.new(name="ToonInkWidth")
    for i, weight in enumerate(weights):
        if weight > 0:
            group.add([i], weight, "REPLACE")
    mats = {}
    for i in range(count):
        spec = specs.get(i)
        if spec not in mats:
            ink = bpy.data.materials.new("ToonInk_%s_%d" % (obj.name, i))
            ink.use_nodes = True
            ink.use_backface_culling = True
            tree = ink.node_tree
            tree.nodes.clear()
            end = tree.nodes.new("ShaderNodeOutputMaterial")
            node = tree.nodes.new("ShaderNodeEmission" if spec else "ShaderNodeBsdfTransparent")
            node.location = (-240, 0)
            if spec:
                ink.diffuse_color = (*spec[1], 1)
                node.inputs["Color"].default_value = ink.diffuse_color
                ink["outline_mm"] = spec[0]
            tree.links.new(node.outputs[0], end.inputs["Surface"])
            mats[spec] = ink
        obj.data.materials.append(mats[spec])
    mod = obj.modifiers.new("LidaCelInk_Outline", "SOLIDIFY")
    mod.thickness = maximum * .001 / (scales[0] * bpy.context.scene.unit_settings.scale_length)
    mod.offset = 1.
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = count
    mod.vertex_group = group.name
    mod.thickness_vertex_group = 0.
    return {"object": obj.name, "modifier": mod.name, "thickness_mm": maximum,
            "slots": {str(i): {"width_mm": v[0], "linear_rgb": v[1]} for i, v in specs.items()},
            "mask": mask.name if mask else None, "weight_group": group.name}





def _nose_config(profile):
    opt = profile.get("nose")
    if opt is False:
        return None
    if opt is None:
        if not re.search(r"face|head|\u9854|\u982d", profile["part"], re.I) or re.search(
                r"eye|brow|lash|lip|mouth|hair|ear|\u76ee|\u7709|\u9aea|\u53e3|\u8033", profile["part"], re.I):
            return None
        opt = {}
    if not isinstance(opt, dict) or set(opt) - {"tip", "span", "color", "strength", "axes"}:
        raise ValueError("Invalid nose profile")
    def finite(x):
        return type(x) in (int, float) and math.isfinite(x)
    if "tip" in opt and (not isinstance(opt["tip"], (list, tuple)) or
                         len(opt["tip"]) != 3 or not all(map(finite, opt["tip"]))):
        raise ValueError("Need local XYZ tip")
    if "span" in opt and (not finite(opt["span"]) or opt["span"] <= 0):
        raise ValueError("Need positive face width")
    if "axes" in opt and (not isinstance(opt["axes"], str) or not opt["axes"].strip()):
        raise ValueError("Need head frame object name")
    _unit(opt.get("strength", .79))
    _color(opt.get("color", "#c1887a"))
    return opt


def _nose_frame(obj, index, opt):
    """Use the selected rest surface in local Z-up, -Y front coordinates."""
    used = {i for f in obj.data.polygons if f.material_index == index for i in f.vertices}
    if not used:
        return None
    points = [tuple(obj.data.vertices[i].co) for i in sorted(used)]
    x, _, z = zip(*points)
    width = opt.get("span", max(x) - min(x))
    center = (min(x) + max(x)) * .5
    height = max(z) - min(z)
    tip = opt.get("tip")
    if width <= 0 or height <= 0:
        return None
    if tip is None:
        if not .6 <= height / width <= 2.2:
            return None
        region = [p for p in points if abs(p[0]-center) < width*.085 and
                  .17*height < p[2]-min(z) < .63*height]
        if not region:
            return None
        tip = min(region, key=lambda p: p[1] + abs(p[0]-center)*.2)
    return tuple(tip), width


def _nose_graph(obj, index, mat, opt, frame, axes):
    import bpy as b
    import collections
    from mathutils import Vector
    tip, span = frame
    attr = obj.data.attributes.new("ToonNose_%d" % index, "FLOAT_VECTOR", "POINT")
    values = [(v.co[k]-tip[k])*160./span for v in obj.data.vertices for k in range(3)]
    attr.data.foreach_set("vector", values)
    t = mat.node_tree
    emit = next(n for n in t.nodes if n.label == "Toon surface" and n.type == "EMISSION")
    old = emit.inputs["Color"].links[0].from_socket
    emit.location.x += 225
    mix = t.nodes.new("ShaderNodeMixRGB")
    mix.location = emit.location + Vector((-220, 0))
    mix.blend_type = "MULTIPLY"
    mix.inputs[2].default_value = (*_color(opt.get("color", "#c1887a")), 1)
    t.links.new(old, mix.inputs[1])
    t.links.new(mix.outputs[0], emit.inputs["Color"])
    group=b.data.node_groups.new('Standard | Nose cel shadow','ShaderNodeTree')
    group.interface.new_socket(name='Shadow',in_out='OUTPUT',socket_type='NodeSocketFloat')
    n=t.nodes.new('ShaderNodeGroup');n.node_tree=group;n.location=mix.location+Vector((-275,-370));n.label='Nose | view'
    t.links.new(n.outputs[0],mix.inputs[0])
    levels=collections.Counter()
    def node(kind,col):
        a=group.nodes.new(kind);a.location=(col*215,-levels[col]*218);levels[col]+=1;return a
    def link(v,k):
        if isinstance(v,(int,float)):k.default_value=v
        else:group.links.new(v,k)
    def mathop(op,*args,clamp=False):
        col=max([int(round(v.node.location.x/215)) for v in args if not isinstance(v,(int,float))]+[0])+1
        a=node('ShaderNodeMath',col);a.operation=op;a.use_clamp=clamp
        for v,k in zip(args,a.inputs):link(v,k)
        return a.outputs[0]
    def add(x,y):return mathop('ADD',x,y)
    def mul(x,y):return mathop('MULTIPLY',x,y)
    def ab(x):return mathop('ABSOLUTE',x)
    def split(x,c):
        k=node('ShaderNodeSeparateXYZ',c);link(x,k.inputs[0]);return k.outputs[:]
    a=node('ShaderNodeAttribute',0);a.attribute_name=attr.name
    x,y,z=split(a.outputs['Vector'],1)
    a=node('ShaderNodeNewGeometry',0);k=node('ShaderNodeVectorRotate',1);k.rotation_type='EULER_XYZ';k.invert=True
    group.links.new(a.outputs['Incoming'],k.inputs[0])
    for i,axis in enumerate('XYZ'):
        dr=k.inputs['Rotation'].driver_add('default_value',i).driver;dr.type='AVERAGE'
        var=dr.variables.new();var.type='TRANSFORMS';target=var.targets[0];target.id=axes;target.transform_type='ROT_'+axis;target.transform_space='WORLD_SPACE';target.rotation_mode='XYZ'
    vx,vy,vz=split(k.outputs[0],2)
    # Side shift and foreshortening. Fade at the profile and keep off the back of the mesh.
    side=ab(vx)
    u=mathop('DIVIDE',ab(add(x,mul(vx,-3.4))),add(3.05,mul(side,-.28)))
    dz=add(add(z,1.15),mul(vz,3.6))
    v=mathop('DIVIDE',ab(dz),add(5.12,mul(side,.6)))
    radius=add(mathop('POWER',u,1.36),mathop('POWER',v,1.36))
    mask=mathop('MULTIPLY',add(1.15,mul(radius,-1)),3.6,clamp=True)
    face=mathop('MULTIPLY',add(-.21,mul(vy,-1)),1.68,clamp=True)
    gate=mathop('LESS_THAN',y,22.)
    val=mul(mul(mask,gate),mul(face,opt.get("strength",.79)))
    outnode=node('NodeGroupOutput',1+int(val.node.location.x/215));link(val,outnode.inputs[0])


def toon_candidate(obj, model, profiles):
    """Map material slot indices to independent recipes. Leave other slots intact."""
    import bpy
    if not model.strip() or not profiles or obj.type != "MESH" or obj.mode != "OBJECT":
        raise ValueError("Need model name, slot profiles and Object Mode mesh")
    for index, profile in profiles.items():
        if type(index) is not int or not 0 <= index < len(obj.material_slots):
            raise ValueError("Invalid material slot")
        palette(profile)
        _source(obj.material_slots[index].material)
    nose_frames = {}
    for index, profile in profiles.items():
        cfg = _nose_config(profile)
        if cfg is None:
            continue
        if "axes" in cfg and bpy.data.objects.get(cfg["axes"]) is None:
            raise ValueError("Missing head frame")
        nose_frames[index] = _nose_frame(obj, index, cfg)
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = model + "_" + obj.name + "_Toon"
    built = {}
    for index, profile in profiles.items():
        mat = _build(obj.material_slots[index].material, model, profile)
        copy.material_slots[index].material = mat
        frame = nose_frames.get(index)
        if frame is not None:
            cfg = _nose_config(profile)
            axes = bpy.data.objects[cfg["axes"]] if "axes" in cfg else copy
            _nose_graph(copy, index, mat, cfg, frame, axes)
        built[index] = mat.name
    specs = {i: ink_profile(p["part"], obj.material_slots[i].material.name, p.get("outline"))
             for i, p in profiles.items()}
    outline = add_ink_shell(copy, specs)
    bpy.context.collection.objects.link(copy)
    return {"source": obj.name, "candidate": copy.name, "materials": built, "outline": outline,
            "nose_frames": nose_frames,
            "unverified": ["nose landmarks and head tracking", "portrait and silhouette", "lighting sweep", "expressions",
                           "outline masks", "destination shader recreation"]}

def _review_material(mode):
    import bpy
    material = bpy.data.materials.new("Expression review " + mode)
    tree = material.node_tree
    surface = tree.get_output_node("EEVEE").inputs["Surface"]
    if mode == "clay":
        shader = tree.nodes.new("ShaderNodeBsdfDiffuse")
        shader.inputs["Color"].default_value = (.55, .55, .55, 1)
    else:
        shader = tree.nodes.new("ShaderNodeEmission")
        wire = tree.nodes.new("ShaderNodeWireframe")
        wire.use_pixel_size = True
        wire.inputs["Size"].default_value = 1
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (.8, .8, .8, 1)
        mix.inputs[2].default_value = (.02, .02, .02, 1)
        tree.links.new(wire.outputs[0], mix.inputs[0])
        tree.links.new(mix.outputs[0], shader.inputs["Color"])
    tree.links.new(shader.outputs[0], surface)
    return material


@contextmanager
def expression_view(obj, mode, slots=None, cache=None):
    """Temporarily override only the candidate's opaque face slots during review.

    By default use slots with a toon recipe. For hand-built graphs specify
    opaque slot indices explicitly. Reuse a cache within one Blender session.
    """
    if obj.type != "MESH" or obj.mode != "OBJECT" or mode not in ("clay", "wire", "toon"):
        raise ValueError("Need Object Mode mesh and clay, wire or toon")
    if slots is None:
        slots = [i for i, s in enumerate(obj.material_slots)
                 if s.material and "toon_recipe" in s.material]
    ids = list(slots)
    if not ids or any(type(i) is not int or not 0 <= i < len(obj.material_slots)
                      or not obj.material_slots[i].material for i in ids):
        raise ValueError("Choose assigned opaque shader slots")
    if mode == "toon":
        yield
        return
    cache = {} if cache is None else cache
    if mode not in cache:
        cache[mode] = _review_material(mode)
    saved = []
    shells = [(m, m.show_render, m.show_viewport) for m in obj.modifiers
              if m.type == "SOLIDIFY" and m.name.startswith("LidaCelInk_Outline")]
    try:
        for m, _, _ in shells:
            m.show_render = m.show_viewport = False
        for i in dict.fromkeys(ids):
            slot = obj.material_slots[i]
            saved.append((slot, slot.link, slot.material))
            slot.link = "OBJECT"
            slot.material = cache[mode]
        yield
    finally:
        for m, render, viewport in shells:
            m.show_render, m.show_viewport = render, viewport
        for slot, link, material in reversed(saved):
            slot.material = material if link == "OBJECT" else None
            slot.link = link
