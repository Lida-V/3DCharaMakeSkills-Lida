# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Run from Blender with --background --factory-startup --disable-autoexec."""
import importlib.util
from pathlib import Path

import bpy

path = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_dental_arch.py"
spec = importlib.util.spec_from_file_location("dental", path)
dental = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dental)


def check():
    mesh = bpy.data.meshes.new("SyntheticFace")
    mesh.from_pydata([(-1, 0, 5), (1, 0, 5), (0, 1, 5)], [], [(0, 1, 2)])
    face = bpy.data.objects.new("SyntheticFace", mesh)
    bpy.context.collection.objects.link(face)
    for key in ("Basis", "aa", "ih"):
        face.shape_key_add(name=key, from_mix=False).value = 0.0
    material = bpy.data.materials.new("Enamel")
    dims = dict(half_width=1, height=.2, thickness=.1, sweep=.4, rise=0, front_y=0)
    arches = []
    for side, sign in (("upper", 1), ("lower", -1)):
        profiles = {key: dict(dims, edge_z=sign * amount)
                    for key, amount in (("Basis", .02), ("aa", .15), ("ih", .06))}
        arches.append(dental.create_arch("Test_" + side, side, profiles, face, material))
    result = dental.sweep(face, *arches, ["aa", "ih"], steps=4)
    assert result == {"samples": 15, "hits": []}, result
    assert all(k.value == 0 for k in face.data.shape_keys.key_blocks)
    arches[1].location.z = .12
    assert dental.intersections(arches), "Expected a contact after lifting the lower teeth"
    arches[1].data.shape_keys.key_blocks["aa"].mute = True
    try:
        dental.sweep(face, *arches, ["aa"], steps=4)
    except ValueError as error:
        assert "sync" in str(error)
    else:
        raise AssertionError("Muted tooth key was accepted")
    assert all(k.value == 0 for k in face.data.shape_keys.key_blocks)
    print("DENTAL_BLENDER_OK")


if __name__ == "__main__":
    check()

