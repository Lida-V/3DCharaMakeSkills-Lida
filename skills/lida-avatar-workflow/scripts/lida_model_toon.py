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
    unknown = set(profile) - {"part", "albedo", "bands", "gloss", "rim", "evidence"}
    if unknown or not all(isinstance(profile.get(key), str) and profile[key].strip()
                          for key in ("part", "evidence")):
        raise ValueError("Specify part and reference evidence. Check profile fields")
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
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = model + "_" + obj.name + "_Toon"
    built = {}
    for index, profile in profiles.items():
        mat = _build(obj.material_slots[index].material, model, profile)
        copy.material_slots[index].material = mat
        built[index] = mat.name
    bpy.context.collection.objects.link(copy)
    return {"source": obj.name, "candidate": copy.name, "materials": built,
            "unverified": ["portrait and silhouette", "lighting sweep", "expressions",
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
    try:
        for i in dict.fromkeys(ids):
            slot = obj.material_slots[i]
            saved.append((slot, slot.link, slot.material))
            slot.link = "OBJECT"
            slot.material = cache[mode]
        yield
    finally:
        for slot, link, material in reversed(saved):
            slot.material = material if link == "OBJECT" else None
            slot.link = link
