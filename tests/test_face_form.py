# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Run via unittest or directly from a factory-startup Blender session."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts"))
import lida_face_form as form


POINTS = np.array([[0, -10, 0], [6, -10, 0], [-6, -10, 0],
                   [12, -6, -5], [-12, -6, -5], [11, 2, -5], [-11, 2, -5]], float)
LOCK = [1, 0, 0, 0, 0, 0, 0]
RIDGE = [0, 0, 0, 1, 1, 0, 0]
JAW = [0, 0, 0, 0, 0, 1, 1]
EYES = [0, 1, 1, 0, 0, 0, 0]
TETRA = np.array([[1, 1, 1], [-1, -1, 1], [-1, 1, -1], [1, -1, -1]], float)
TRIS = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])


class TestForm(unittest.TestCase):
    def test_projection_and_anchors(self):
        d = form.face_offsets(POINTS, LOCK, [(EYES, (0, 0, 0), 10, 3)], (JAW, 2, RIDGE))
        eye, jaw = d["Eye_Wrap"], d["Jaw_Inset"]
        np.testing.assert_array_equal(eye[:, 1], [0, 2, 2, 0, 0, 0, 0])
        np.testing.assert_array_equal(eye[:, [0, 2]], 0)
        np.testing.assert_array_equal(jaw[:, 0], [0, 0, 0, 0, 0, -2, 2])
        np.testing.assert_array_equal(jaw[:, 1:], 0)
        for side in (-1, 1):
            view = np.array([side, 1, 0])
            self.assertLess(max((POINTS + jaw) @ view), max(POINTS @ view))
        self.assertEqual(max(POINTS[:, 0]), max((POINTS + jaw)[:, 0]))

    def test_unsafe_masks(self):
        for jaw in [(RIDGE, 1, JAW), (LOCK, 1, RIDGE), (JAW, 15, RIDGE),
                    (JAW, 1, JAW), (JAW, float("nan"), RIDGE)]:
            with self.assertRaises(ValueError):
                form.face_offsets(POINTS, LOCK, jaw=jaw)
        with self.assertRaises(ValueError):
            form.face_offsets(POINTS, LOCK, [(EYES, (0, 0, 0), 5, 2)])
        with self.assertRaisesRegex(ValueError, "seam"):
            form.face_offsets(np.vstack([POINTS, POINTS[1]]), LOCK + [0],
                              [(EYES + [0], (0, 0, 0), 10, 1)])

    def test_full_lens(self):
        shell = form.lens_surface(TETRA, TRIS, .1)
        np.testing.assert_allclose(np.linalg.norm(shell - TETRA, axis=1), .1)
        self.assertTrue(np.all(np.abs(shell) > 1))
        for bad in [TRIS[:-1], TRIS[:, ::-1], np.vstack([TRIS, TRIS])]:
            with self.assertRaises(ValueError):
                form.lens_surface(TETRA, bad, .1)
        with self.assertRaises(ValueError):
            form.lens_surface(np.vstack([TETRA, TETRA + 4]), np.vstack([TRIS, TRIS + 4]), .1)


@unittest.skipUnless("bpy" in sys.modules, "Blender only")
class TestBlender(unittest.TestCase):
    def test_candidates(self):
        import bpy
        mesh = bpy.data.meshes.new("Face")
        mesh.from_pydata(POINTS * .001, [], [])
        face = bpy.data.objects.new("TestFace", mesh)
        bpy.context.collection.objects.link(face)
        for name, mask in zip(("Face_Lock", "Ridge", "Jaw", "Outer"), (LOCK, RIDGE, JAW, EYES)):
            face.vertex_groups.new(name=name).add(np.flatnonzero(mask).tolist(), 1, "REPLACE")
        face.shape_key_add(name="Basis")
        blink = face.shape_key_add(name="Blink")
        blink.data[1].co.z += .001
        report = form.face_candidate(face, eyes=[("Outer", [0, 0, 0], 10, 3)], jaw=("Jaw", 2, "Ridge"))
        keys = bpy.data.objects[report["candidate"]].data.shape_keys.key_blocks
        self.assertEqual(len(mesh.shape_keys.key_blocks), 2)
        self.assertAlmostEqual(keys["Blink"].data[1].co.z, .001)
        self.assertAlmostEqual(keys["Eye_Wrap"].data[1].co.y, -.008)
        self.assertAlmostEqual(keys["Jaw_Inset"].data[5].co.x, .009)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.02)
        eye = bpy.context.object
        eye.scale = (1, .92, 1.1)
        eye.shape_key_add(name="Basis")
        eye.shape_key_add(name="Look", from_mix=False).data[0].co.z += .002
        bpy.context.view_layer.update()
        report = form.lens_candidate(eye, .15, .03)
        lens = bpy.data.objects[report["candidate"]]
        self.assertEqual(len(eye.data.polygons), len(lens.data.polygons))
        self.assertEqual(len(eye.data.materials), 0)
        self.assertTrue(lens.data.materials[0].use_backface_culling)
        self.assertFalse(lens.visible_shadow)
        flat = lens.data.shape_keys.key_blocks["Lens_Flat"]
        self.assertEqual(len(eye.data.shape_keys.key_blocks), 2)
        look = lens.data.shape_keys.key_blocks["Look"]
        self.assertAlmostEqual(look.data[0].co.z - lens.data.vertices[0].co.z, .002)
        for i, v in enumerate(eye.data.vertices):
            for co, gap in [(lens.data.vertices[i].co, .15), (flat.data[i].co, .03)]:
                self.assertAlmostEqual((eye.matrix_world.to_3x3() @ (co - v.co)).length * 1000, gap, places=4)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("Face form test failed")
