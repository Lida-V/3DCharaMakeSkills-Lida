# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic eye aperture fixtures in metres, runnable without Blender."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np

root = Path(__file__).resolve().parent.parent
script = root / 'skills/lida-avatar-workflow/scripts/lida_model_tools.py'

spec = importlib.util.spec_from_file_location("lida_model_tools", script)
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)


class ApertureTests(unittest.TestCase):
    def setUp(self):
        n = 32
        a = np.arange(n) * (2 * np.pi / n)

        def ring(width, height, depth):
            return np.column_stack((width * np.cos(a), np.full(n, depth), height * np.sin(a)))

        def band(inner, outer):
            return dict(vertices=np.vstack((inner, outer)), faces=[
                (i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)])

        lid = ring(.012, .004, -.022)
        self.socket = band(lid, ring(.012, .004, -.013))
        self.face = band(lid, ring(.04, .04, -.040))
        self.eye = dict(vertices=np.vstack(([0., -.020, 0.], ring(.020, .020, 0.))),
                        faces=[(0, i+1, (i+1) % n+1) for i in range(n)])

    def audit(self, **kwargs):
        return tools.audit_eye_meshes_data({"eye": self.eye}, face_mesh=self.face,
                                           socket_meshes={"eye": self.socket}, **kwargs)

    def plate(self, x, r, y=-.025):
        i = len(self.face['vertices'])
        self.face['vertices'] = np.vstack((self.face['vertices'],
            [(x-r,y,-r), (x+r,y,-r), (x+r,y,r), (x-r,y,r)]))
        self.face['faces'].append(tuple(range(i, i+4)))

    def codes(self, **kwargs):
        return {f['code'] for f in self.audit(**kwargs)['eye_issues']}

    def test_opening_and_legacy(self):
        eye = self.audit()['eyes']['eye']
        self.assertEqual(eye['recess_mm'], 2.)
        self.assertEqual(eye['aperture']['blocked'], 0)
        self.assertFalse(self.codes())
        legacy = tools.audit_eye_meshes_data({'eye': self.eye}, face_mesh=self.face)
        self.assertNotIn('aperture', legacy['eyes']['eye'])
        self.assertGreater(legacy['eyes']['eye']['front_occlusion_ratio'], .1)

    def test_socket_color_transition(self):
        rgb = [(.86, .89, .985)] * len(self.socket["faces"])
        self.socket["face_rgb"] = rgb
        self.assertNotIn("socket_material_contrast", self.codes())
        rgb[0] = (.19, .205, .285)
        issues = [f for f in self.audit()["eye_issues"] if f["code"] == "socket_material_contrast"]
        self.assertEqual([f["shared_edges"] for f in issues], [2])
        rgb[0] = None
        self.assertNotIn("socket_material_contrast", self.codes())

    def test_deep_eye(self):
        self.eye['vertices'][:,1] += .004
        self.assertIn('eye_excessive_recess', self.codes())

    def test_old_floor(self):
        self.plate(0., .005)
        self.assertIn('eye_front_occluded_by_face', self.codes())

    def test_small_center_remnant(self):
        self.plate(0., .0005)
        self.assertIn('eye_center_occluded', self.codes())

    def test_isolated_lateral_remnant(self):
        self.plate(.008, .0005)
        self.assertIn('eye_isolated_occluder', self.codes())

    def test_behind_eye(self):
        self.plate(0., .005, y=.01)
        self.assertFalse(self.codes())

    def test_missing_surface(self):
        self.eye['faces'].pop()
        self.assertIn('eye_aperture_uncovered', self.codes())

    def test_wrong_socket(self):
        self.socket['vertices'][:,0] += .05
        with self.assertRaises(ValueError):
            self.audit()

    def test_reversed_faces(self):
        self.eye['faces'] = [f[::-1] for f in self.eye['faces']]
        self.assertIn('eye_inverted_normals', self.codes())

    def test_edge_limit(self):
        self.plate(.011, .0015)
        self.assertFalse(self.codes())
        self.assertIn('eye_front_occluded_by_face', self.codes(max_eye_front_occlusion=0.))

    def test_mismatched_mapping(self):
        with self.assertRaises(ValueError):
            tools.audit_eye_meshes_data({'eye': self.eye}, face_mesh=self.face, socket_meshes={})

    def test_strict_depth(self):
        self.assertIn('eye_excessive_recess', self.codes(max_recess_mm=1.5))


if __name__ == "__main__":
    unittest.main()
