# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Lida
"""LidaCelInkToon: non-destructive hard-cel illustration toon shader builder for Blender.

Builds a crisp 2-band warm-shifted cel shader with stepped specular ribbon highlights,
sharp rim light, subtle AO crease darkening, and color-tinted inverted-hull ink outlines
(excluding eyes, eyelashes, transparent layers, and optionally faces).

Pure-numpy core functions can be tested with standard Python without Blender.
Inputs are read-only; outputs are written only to new paths (never overwriting existing files).
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

REPORT_SCHEMA = "lida.cel_toon/1"

# ASCII-only Unicode escapes for Japanese part-role tokens.
ROLE_TOKENS = {
    "eyelash": (
        "eyelash", "lash", "matsuge",
        "\u307e\u3064\u6bdb", "\u307e\u3064\u3052", "\u776b\u6bdb",
    ),
    "eye": (
        "eye", "iris", "pupil", "cornea", "sclera", "highlight", "hi_light",
        "\u76ee", "\u77b3", "\u8679\u5f69", "\u767d\u76ee", "\u89d2\u819c", "\u30cf\u30a4\u30e9\u30a4\u30c8",
    ),
    "hair": (
        "hair", "bang", "ponytail", "twin", "strand", "ahoge", "kanzashi",
        "\u9aea", "\u524d\u9aea", "\u6bdb\u675f", "\u30a2\u30db\u6bdb",
    ),
    "face": (
        "face", "head", "skin", "cheek", "brow", "eyebrow", "lip", "mouth", "ear", "body_skin",
        "\u9854", "\u982d", "\u808c", "\u982c", "\u7709", "\u5507", "\u53e3", "\u8033",
    ),
    "prop": (
        "headphone", "pin", "clip", "badge", "earring", "choker", "ribbon", "metal", "glass", "accessory", "prop",
        "\u30d8\u30c3\u30c9\u30db\u30f3", "\u30d4\u30f3", "\u30d4\u30a2\u30b9", "\u30c1\u30e7\u30fc\u30ab\u30fc",
        "\u30ea\u30dc\u30f3", "\u98fe\u308a", "\u5c0f\u7269", "\u91d1\u5c5e",
    ),
}

# Hard-cel illustration presets inspired by crisp 2D anime cel shading:
# warm saturated shadows, stepped ribbon hair/prop speculars, sharp rim, and tinted ink outlines.
ROLE_PRESETS = {
    "face": {
        "shift1": -0.18,
        "soft1": 0.045,
        "shift2": -0.58,
        "soft2": 0.05,
        "shade_tint1": (0.94, 0.78, 0.74),
        "shade_tint2": (0.86, 0.68, 0.65),
        "lit_tint": (1.02, 1.00, 0.98),
        "spec_str": 0.0,
        "spec_thresh": 0.95,
        "spec_soft": 0.02,
        "spec_col": (1.0, 0.96, 0.90),
        "rim_str": 0.10,
        "rim_thresh": 0.80,
        "rim_soft": 0.05,
        "rim_col": (1.0, 0.92, 0.84),
        "crease_str": 0.0,
        "outline_scale": 0.55,
        "outline_tint": (0.28, 0.14, 0.12),
        "use_outline": False,
        "unlit_mix": 0.18,
    },
    "hair": {
        "shift1": 0.10,
        "soft1": 0.025,
        "shift2": -0.32,
        "soft2": 0.03,
        "shade_tint1": (0.88, 0.62, 0.50),
        "shade_tint2": (0.72, 0.44, 0.36),
        "lit_tint": (1.03, 1.01, 0.97),
        "spec_str": 0.52,
        "spec_thresh": 0.84,
        "spec_soft": 0.02,
        "spec_col": (1.0, 0.94, 0.76),
        "rim_str": 0.30,
        "rim_thresh": 0.74,
        "rim_soft": 0.035,
        "rim_col": (1.0, 0.92, 0.74),
        "crease_str": 0.32,
        "outline_scale": 1.0,
        "outline_tint": (0.22, 0.10, 0.08),
        "use_outline": True,
        "unlit_mix": 0.0,
    },
    "cloth": {
        "shift1": 0.06,
        "soft1": 0.025,
        "shift2": -0.35,
        "soft2": 0.03,
        "shade_tint1": (0.84, 0.68, 0.66),
        "shade_tint2": (0.68, 0.52, 0.52),
        "lit_tint": (1.02, 1.00, 0.98),
        "spec_str": 0.16,
        "spec_thresh": 0.90,
        "spec_soft": 0.02,
        "spec_col": (1.0, 0.98, 0.95),
        "rim_str": 0.22,
        "rim_thresh": 0.78,
        "rim_soft": 0.04,
        "rim_col": (1.0, 0.96, 0.90),
        "crease_str": 0.25,
        "outline_scale": 1.0,
        "outline_tint": (0.18, 0.10, 0.10),
        "use_outline": True,
        "unlit_mix": 0.0,
    },
    "prop": {
        "shift1": 0.08,
        "soft1": 0.02,
        "shift2": -0.30,
        "soft2": 0.025,
        "shade_tint1": (0.80, 0.62, 0.62),
        "shade_tint2": (0.62, 0.44, 0.48),
        "lit_tint": (1.03, 1.01, 0.99),
        "spec_str": 0.65,
        "spec_thresh": 0.87,
        "spec_soft": 0.015,
        "spec_col": (1.0, 0.99, 0.96),
        "rim_str": 0.34,
        "rim_thresh": 0.75,
        "rim_soft": 0.03,
        "rim_col": (1.0, 0.96, 0.90),
        "crease_str": 0.35,
        "outline_scale": 1.05,
        "outline_tint": (0.16, 0.08, 0.09),
        "use_outline": True,
        "unlit_mix": 0.0,
    },
    "eye": {
        "shift1": -0.50,
        "soft1": 0.08,
        "shift2": -0.80,
        "soft2": 0.08,
        "shade_tint1": (0.94, 0.90, 0.92),
        "shade_tint2": (0.88, 0.82, 0.86),
        "lit_tint": (1.04, 1.03, 1.01),
        "spec_str": 0.0,
        "spec_thresh": 0.98,
        "spec_soft": 0.02,
        "spec_col": (1.0, 1.0, 1.0),
        "rim_str": 0.0,
        "rim_thresh": 0.90,
        "rim_soft": 0.05,
        "rim_col": (1.0, 1.0, 1.0),
        "crease_str": 0.0,
        "outline_scale": 0.0,
        "outline_tint": (0.15, 0.08, 0.08),
        "use_outline": False,
        "unlit_mix": 0.85,
    },
    "eyelash": {
        "shift1": -0.40,
        "soft1": 0.08,
        "shift2": -0.75,
        "soft2": 0.08,
        "shade_tint1": (0.88, 0.80, 0.80),
        "shade_tint2": (0.78, 0.70, 0.70),
        "lit_tint": (1.0, 1.0, 1.0),
        "spec_str": 0.0,
        "spec_thresh": 0.98,
        "spec_soft": 0.02,
        "spec_col": (1.0, 1.0, 1.0),
        "rim_str": 0.0,
        "rim_thresh": 0.90,
        "rim_soft": 0.05,
        "rim_col": (1.0, 1.0, 1.0),
        "crease_str": 0.0,
        "outline_scale": 0.0,
        "outline_tint": (0.12, 0.06, 0.06),
        "use_outline": False,
        "unlit_mix": 0.75,
    },
}


def classify_material_role(object_name="", material_name=""):
    """Classify a Blender object/material pair into a cel-toon role."""
    combined = (str(object_name or "") + " " + str(material_name or "")).lower()
    for role in ("eyelash", "eye", "hair", "prop", "face"):
        for token in ROLE_TOKENS[role]:
            if token in combined:
                return role
    return "cloth"


def _smoothstep(lo, hi, x):
    x_arr = np.asarray(x, dtype=np.float64)
    denom = float(hi) - float(lo)
    if abs(denom) < 1e-12:
        t = (x_arr >= float(hi)).astype(np.float64)
    else:
        t = np.clip((x_arr - float(lo)) / denom, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def evaluate_cel_ink_shading(nl, nv, nh, base_rgb, role="cloth", ao=1.0, shade_depth=1.0):
    """Pure-numpy reference evaluator for LidaCelInkToon shading (linear RGB in/out).

    Parameters
    ----------
    nl : array-like in [-1, 1]
        Dot product of surface normal and key light direction.
    nv : array-like in [0, 1]
        Dot product of surface normal and view direction.
    nh : array-like in [0, 1]
        Dot product of surface normal and half-vector (for stepped cel specular).
    base_rgb : array-like (..., 3)
        Linear base color in [0, 1].
    role : str
        One of ROLE_PRESETS keys (face, hair, cloth, prop, eye, eyelash).
    ao : array-like in [0, 1]
        Ambient occlusion factor (1 = open, 0 = occluded crease).
    shade_depth : float
        Multiplier for shadow tint depth in [0.0, 1.5].
    """
    if role not in ROLE_PRESETS:
        raise ValueError("Unknown cel-toon role: %s" % role)
    p = ROLE_PRESETS[role]
    nl_a = np.asarray(nl, dtype=np.float64)
    nv_a = np.clip(np.asarray(nv, dtype=np.float64), 0.0, 1.0)
    nh_a = np.clip(np.asarray(nh, dtype=np.float64), 0.0, 1.0)
    ao_a = np.clip(np.asarray(ao, dtype=np.float64), 0.0, 1.0)
    base = np.clip(np.asarray(base_rgb, dtype=np.float64), 0.0, 1.0)
    if base.shape[-1] != 3:
        raise ValueError("base_rgb last dimension must be 3")

    depth_k = max(0.0, min(1.5, float(shade_depth)))
    st1 = np.power(np.maximum(np.asarray(p["shade_tint1"], dtype=np.float64), 0.05), depth_k)
    st2 = np.power(np.maximum(np.asarray(p["shade_tint2"], dtype=np.float64), 0.05), depth_k)
    lit_tint = np.asarray(p["lit_tint"], dtype=np.float64)

    t1 = _smoothstep(p["shift1"] - p["soft1"], p["shift1"] + p["soft1"], nl_a)[..., None]
    t2 = _smoothstep(p["shift2"] - p["soft2"], p["shift2"] + p["soft2"], nl_a)[..., None]

    shade1 = base * st1
    shade2 = shade1 * st2
    lit = base * lit_tint
    cel = shade2 * (1.0 - t2) + shade1 * t2
    cel = cel * (1.0 - t1) + lit * t1

    # Blend toward clean unlit base for eyes/face where flat clarity is desired.
    umix = float(p["unlit_mix"])
    if umix > 0.0:
        cel = cel * (1.0 - umix) + lit * umix

    # Stepped crisp cel specular ribbon (hair angel-ring / prop hard gloss).
    if p["spec_str"] > 0.0:
        sp = _smoothstep(p["spec_thresh"] - p["spec_soft"], p["spec_thresh"] + p["spec_soft"], nh_a)[..., None]
        spec_col = np.asarray(p["spec_col"], dtype=np.float64)
        cel = cel + spec_col * (sp * t1 * float(p["spec_str"]))

    # Crisp rim light biased to lit side.
    if p["rim_str"] > 0.0:
        fres = 1.0 - nv_a
        rm = _smoothstep(p["rim_thresh"] - p["rim_soft"], p["rim_thresh"] + p["rim_soft"], fres)[..., None]
        rim_col = np.asarray(p["rim_col"], dtype=np.float64)
        cel = cel + rim_col * (rm * (0.35 + 0.65 * t1) * float(p["rim_str"]))

    # Subtle crease ink darkening in deep concave folds (hair strands / accessories).
    if p["crease_str"] > 0.0:
        crease = (1.0 - _smoothstep(0.28, 0.52, ao_a))[..., None]
        ink = base * np.asarray(p["outline_tint"], dtype=np.float64)
        cel = cel * (1.0 - crease * float(p["crease_str"])) + ink * (crease * float(p["crease_str"]))

    return np.clip(cel, 0.0, 1.0)


def compute_outline_color(base_rgb, role="cloth"):
    """Compute color-tinted ink outline color (linear RGB) instead of flat black."""
    if role not in ROLE_PRESETS:
        raise ValueError("Unknown cel-toon role: %s" % role)
    base = np.clip(np.asarray(base_rgb, dtype=np.float64), 0.0, 1.0)
    tint = np.asarray(ROLE_PRESETS[role]["outline_tint"], dtype=np.float64)
    return np.clip(base * tint, 0.0, 1.0)


def _find_first_base_image(mat):
    if not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return None, (0.8, 0.8, 0.8, 1.0)
    base_col = (0.8, 0.8, 0.8, 1.0)
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            bc = node.inputs.get("Base Color")
            if bc is not None:
                if bc.is_linked and bc.links:
                    src = bc.links[0].from_node
                    if src.type == "TEX_IMAGE" and getattr(src, "image", None) is not None:
                        return src.image, base_col
                try:
                    base_col = tuple(float(v) for v in bc.default_value)
                except Exception:
                    pass
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and getattr(node, "image", None) is not None:
            return node.image, base_col
    return None, base_col


def _is_transparent_material(mat):
    blend = str(getattr(mat, "surface_render_method", None) or getattr(mat, "blend_method", "OPAQUE")).upper()
    if blend in ("BLENDED", "BLEND", "HASHED", "CLIP"):
        return True
    return False


def _ensure_cel_ink_node_group(bpy):
    name = "LidaCelInkToon_v1"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name=name, type="ShaderNodeTree")
    iface = ng.interface
    iface.new_socket(name="Base Color", in_out="INPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Shade Tint 1", in_out="INPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Shade Tint 2", in_out="INPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Spec Color", in_out="INPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Rim Color", in_out="INPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Shift 1", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Soft 1", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Spec Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Rim Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Crease Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Unlit Mix", in_out="INPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")

    # Diffuse -> ShaderToRGB luminance drives crisp 2-band cel ramp in EEVEE Next.
    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    lum = nodes.new("ShaderNodeRGBToBW")
    links.new(s2rgb.outputs["Color"], lum.inputs["Color"])

    # Soft band 1 factor: smoothstep(shift1 - soft1, shift1 + soft1, lum)
    sub_lo = nodes.new("ShaderNodeMath")
    sub_lo.operation = "SUBTRACT"
    links.new(n_in.outputs["Shift 1"], sub_lo.inputs[0])
    links.new(n_in.outputs["Soft 1"], sub_lo.inputs[1])

    add_hi = nodes.new("ShaderNodeMath")
    add_hi.operation = "ADD"
    links.new(n_in.outputs["Shift 1"], add_hi.inputs[0])
    links.new(n_in.outputs["Soft 1"], add_hi.inputs[1])

    map1 = nodes.new("ShaderNodeMapRange")
    map1.interpolation_type = "SMOOTHSTEP"
    map1.clamp = True
    links.new(lum.outputs["Val"], map1.inputs["Value"])
    links.new(sub_lo.outputs["Value"], map1.inputs["From Min"])
    links.new(add_hi.outputs["Value"], map1.inputs["From Max"])

    # Second deeper shadow band
    map2 = nodes.new("ShaderNodeMapRange")
    map2.interpolation_type = "SMOOTHSTEP"
    map2.clamp = True
    map2.inputs["From Min"].default_value = 0.04
    map2.inputs["From Max"].default_value = 0.14
    links.new(lum.outputs["Val"], map2.inputs["Value"])

    # Base * ShadeTint1 and Shade1 * ShadeTint2
    mul1 = nodes.new("ShaderNodeMix")
    mul1.data_type = "RGBA"
    mul1.blend_type = "MULTIPLY"
    mul1.inputs["Factor"].default_value = 1.0
    links.new(n_in.outputs["Base Color"], mul1.inputs["A"])
    links.new(n_in.outputs["Shade Tint 1"], mul1.inputs["B"])

    mul2 = nodes.new("ShaderNodeMix")
    mul2.data_type = "RGBA"
    mul2.blend_type = "MULTIPLY"
    mul2.inputs["Factor"].default_value = 1.0
    links.new(mul1.outputs["Result"], mul2.inputs["A"])
    links.new(n_in.outputs["Shade Tint 2"], mul2.inputs["B"])

    mix_s2 = nodes.new("ShaderNodeMix")
    mix_s2.data_type = "RGBA"
    links.new(map2.outputs["Result"], mix_s2.inputs["Factor"])
    links.new(mul2.outputs["Result"], mix_s2.inputs["A"])
    links.new(mul1.outputs["Result"], mix_s2.inputs["B"])

    mix_lit = nodes.new("ShaderNodeMix")
    mix_lit.data_type = "RGBA"
    links.new(map1.outputs["Result"], mix_lit.inputs["Factor"])
    links.new(mix_s2.outputs["Result"], mix_lit.inputs["A"])
    links.new(n_in.outputs["Base Color"], mix_lit.inputs["B"])

    # Unlit mix for faces/eyes
    mix_unlit = nodes.new("ShaderNodeMix")
    mix_unlit.data_type = "RGBA"
    links.new(n_in.outputs["Unlit Mix"], mix_unlit.inputs["Factor"])
    links.new(mix_lit.outputs["Result"], mix_unlit.inputs["A"])
    links.new(n_in.outputs["Base Color"], mix_unlit.inputs["B"])

    # Stepped glossy specular ribbon (hair angel-ring / hard prop gloss)
    gloss = nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.24
    g2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(gloss.outputs["BSDF"], g2rgb.inputs["Shader"])
    glum = nodes.new("ShaderNodeRGBToBW")
    links.new(g2rgb.outputs["Color"], glum.inputs["Color"])
    spec_step = nodes.new("ShaderNodeMapRange")
    spec_step.interpolation_type = "SMOOTHSTEP"
    spec_step.clamp = True
    spec_step.inputs["From Min"].default_value = 0.55
    spec_step.inputs["From Max"].default_value = 0.62
    links.new(glum.outputs["Val"], spec_step.inputs["Value"])

    spec_fac = nodes.new("ShaderNodeMath")
    spec_fac.operation = "MULTIPLY"
    links.new(spec_step.outputs["Result"], spec_fac.inputs[0])
    links.new(n_in.outputs["Spec Strength"], spec_fac.inputs[1])

    mix_spec = nodes.new("ShaderNodeMix")
    mix_spec.data_type = "RGBA"
    mix_spec.blend_type = "ADD"
    links.new(spec_fac.outputs["Value"], mix_spec.inputs["Factor"])
    links.new(mix_unlit.outputs["Result"], mix_spec.inputs["A"])
    links.new(n_in.outputs["Spec Color"], mix_spec.inputs["B"])

    # Crisp Fresnel rim light
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    rim_step = nodes.new("ShaderNodeMapRange")
    rim_step.interpolation_type = "SMOOTHSTEP"
    rim_step.clamp = True
    rim_step.inputs["From Min"].default_value = 0.68
    rim_step.inputs["From Max"].default_value = 0.76
    links.new(lw.outputs["Facing"], rim_step.inputs["Value"])

    rim_fac = nodes.new("ShaderNodeMath")
    rim_fac.operation = "MULTIPLY"
    links.new(rim_step.outputs["Result"], rim_fac.inputs[0])
    links.new(n_in.outputs["Rim Strength"], rim_fac.inputs[1])

    mix_rim = nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "ADD"
    links.new(rim_fac.outputs["Value"], mix_rim.inputs["Factor"])
    links.new(mix_spec.outputs["Result"], mix_rim.inputs["A"])
    links.new(n_in.outputs["Rim Color"], mix_rim.inputs["B"])

    # Subtle AO crease darkening
    ao_node = nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.inputs["Distance"].default_value = 0.08
    ao_step = nodes.new("ShaderNodeMapRange")
    ao_step.interpolation_type = "SMOOTHSTEP"
    ao_step.clamp = True
    ao_step.inputs["From Min"].default_value = 0.28
    ao_step.inputs["From Max"].default_value = 0.54
    links.new(ao_node.outputs["AO"], ao_step.inputs["Value"])

    inv_ao = nodes.new("ShaderNodeMath")
    inv_ao.operation = "SUBTRACT"
    inv_ao.inputs[0].default_value = 1.0
    links.new(ao_step.outputs["Result"], inv_ao.inputs[1])

    cr_fac = nodes.new("ShaderNodeMath")
    cr_fac.operation = "MULTIPLY"
    links.new(inv_ao.outputs["Value"], cr_fac.inputs[0])
    links.new(n_in.outputs["Crease Strength"], cr_fac.inputs[1])

    mix_cr = nodes.new("ShaderNodeMix")
    mix_cr.data_type = "RGBA"
    links.new(cr_fac.outputs["Value"], mix_cr.inputs["Factor"])
    links.new(mix_rim.outputs["Result"], mix_cr.inputs["A"])
    links.new(mul2.outputs["Result"], mix_cr.inputs["B"])

    em = nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    links.new(mix_cr.outputs["Result"], em.inputs["Color"])
    links.new(em.outputs["Emission"], n_out.inputs["Shader"])
    return ng


def _build_outline_material(bpy, name, tint_rgb, base_img=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    if base_img is not None:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = base_img
        mul = nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["B"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
        links.new(tex.outputs["Color"], mul.inputs["A"])
        links.new(mul.outputs["Result"], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
    links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _apply_cel_toon_in_blender(input_path, out_blend, report_path, outline_mm=1.4, add_outlines=True):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(input_path))
    ng = _ensure_cel_ink_node_group(bpy)
    applied = []
    skipped = []
    outline_added = []

    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        if obj.type != "MESH" or not obj.data:
            continue
        obj_role = classify_material_role(obj.name, "")
        obj_has_outline_eligible = False
        obj_outline_tint = ROLE_PRESETS["cloth"]["outline_tint"]
        obj_outline_img = None
        obj_outline_scale = 1.0

        for slot in obj.material_slots:
            mat = slot.material
            if mat is None:
                continue
            if _is_transparent_material(mat):
                skipped.append({"object": obj.name, "material": mat.name, "reason": "transparent_material_preserved"})
                continue
            role = classify_material_role(obj.name, mat.name)
            p = ROLE_PRESETS[role]
            img, base_col = _find_first_base_image(mat)

            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            nodes.clear()

            out_node = nodes.new("ShaderNodeOutputMaterial")
            grp = nodes.new("ShaderNodeGroup")
            grp.node_tree = ng
            if img is not None:
                tex = nodes.new("ShaderNodeTexImage")
                tex.image = img
                links.new(tex.outputs["Color"], grp.inputs["Base Color"])
            else:
                grp.inputs["Base Color"].default_value = base_col

            grp.inputs["Shade Tint 1"].default_value = (*p["shade_tint1"], 1.0)
            grp.inputs["Shade Tint 2"].default_value = (*p["shade_tint2"], 1.0)
            grp.inputs["Spec Color"].default_value = (*p["spec_col"], 1.0)
            grp.inputs["Rim Color"].default_value = (*p["rim_col"], 1.0)
            grp.inputs["Shift 1"].default_value = 0.5 + 0.5 * float(p["shift1"])
            grp.inputs["Soft 1"].default_value = max(0.01, float(p["soft1"]))
            grp.inputs["Spec Strength"].default_value = float(p["spec_str"])
            grp.inputs["Rim Strength"].default_value = float(p["rim_str"])
            grp.inputs["Crease Strength"].default_value = float(p["crease_str"])
            grp.inputs["Unlit Mix"].default_value = float(p["unlit_mix"])
            links.new(grp.outputs["Shader"], out_node.inputs["Surface"])

            applied.append({"object": obj.name, "material": mat.name, "role": role, "has_image": img is not None})
            if p["use_outline"] and role not in ("face", "eye", "eyelash"):
                obj_has_outline_eligible = True
                obj_outline_tint = p["outline_tint"]
                obj_outline_img = img
                obj_outline_scale = float(p["outline_scale"])

        if add_outlines and obj_has_outline_eligible and obj_role not in ("face", "eye", "eyelash"):
            out_mat_name = "LidaCelInk_Outline_%s" % obj.name
            out_mat = _build_outline_material(bpy, out_mat_name, obj_outline_tint, base_img=obj_outline_img)
            obj.data.materials.append(out_mat)
            mat_idx = len(obj.data.materials) - 1
            mod = obj.modifiers.new(name="LidaCelInk_Outline", type="SOLIDIFY")
            mod.thickness = (float(outline_mm) * 0.001) * obj_outline_scale
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = mat_idx
            mod.use_rim = False
            if "OutlineMask" in obj.vertex_groups:
                mod.vertex_group = "OutlineMask"
            outline_added.append({"object": obj.name, "thickness_mm": round(float(outline_mm) * obj_outline_scale, 4)})

    # Save to new path only (verified non-existent before this function is called).
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), copy=True)

    report = {
        "schema": REPORT_SCHEMA,
        "command": "apply",
        "status": "ok",
        "input": str(input_path),
        "output_blend": str(out_blend),
        "outline_mm": float(outline_mm),
        "applied_count": len(applied),
        "skipped_count": len(skipped),
        "outline_object_count": len(outline_added),
        "applied": applied,
        "skipped": skipped,
        "outlines": outline_added,
        "unverified": [
            "visual aesthetic match against reference illustration under target lighting",
            "EEVEE Next vs Cycles vs exported VRM/MToon cross-engine appearance parity",
            "face normal transfer / custom shading masks for complex anime nose and cheek shadows",
            "outline thickness at extreme close-up or far camera distances",
        ],
    }
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return 0


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="lida_cel_toon.py",
        description="Build and apply LidaCelInkToon (crisp 2D illustration hard-cel shader + tinted ink outlines) non-destructively.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_app = sub.add_parser("apply", help="Apply LidaCelInkToon to a .blend and write a new .blend + JSON report.")
    p_app.add_argument("--input", required=True, help="Existing input .blend path (read-only).")
    p_app.add_argument("--out", required=True, help="New output .blend path (must not already exist).")
    p_app.add_argument("--report", required=True, help="New output JSON report path (must not already exist).")
    p_app.add_argument("--outline-mm", type=float, default=1.4, help="Base ink outline thickness in mm (default: 1.4).")
    p_app.add_argument("--no-outlines", action="store_true", help="Skip inverted-hull Solidify ink outlines.")
    return parser


def main(argv=None):
    if argv is None:
        raw = sys.argv[1:]
        if "--" in raw:
            raw = raw[raw.index("--") + 1:]
    else:
        raw = list(argv)
    parser = _build_parser()
    try:
        args = parser.parse_args(raw)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    if args.command == "apply":
        in_p = Path(args.input)
        out_p = Path(args.out)
        rep_p = Path(args.report)
        if not in_p.is_file():
            sys.stderr.write("Input .blend not found: %s\n" % in_p)
            return 1
        if out_p.exists():
            sys.stderr.write("Refusing to overwrite existing output .blend: %s\n" % out_p)
            return 2
        if rep_p.exists():
            sys.stderr.write("Refusing to overwrite existing report: %s\n" % rep_p)
            return 2
        if not math.isfinite(args.outline_mm) or args.outline_mm < 0.0:
            sys.stderr.write("outline-mm must be a finite non-negative number\n")
            return 2
        try:
            return _apply_cel_toon_in_blender(
                in_p, out_p, rep_p, outline_mm=args.outline_mm, add_outlines=not args.no_outlines
            )
        except ImportError:
            sys.stderr.write("Blender (bpy) is required to run apply.\n")
            return 1
        except Exception as exc:
            sys.stderr.write("Error applying LidaCelInkToon: %s\n" % exc)
            return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
