# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Numeric motion checks without launching Blender."""
from pathlib import Path
import importlib.util
import unittest
try:
    import numpy as np
except ImportError:
    np = None


def module():
    script = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_rig_motion.py"
    spec = importlib.util.spec_from_file_location("motion", script)
    motion = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(motion)
    return motion


@unittest.skipIf(np is None, "requires numpy")
class RigMotionTests(unittest.TestCase):
    def test_paths_and_returns(self):
        m = module()
        self.assertEqual(len(m.paths()), 9)
        self.assertEqual(set(m.KEYS), {k for rows in m.paths().values() for k, *_ in rows})
        self.assertEqual([a for _, _, a, _ in m.paths()["spread"][:2]], [60,-60])
        self.assertEqual(list(m.samples(4))[::4], [(0,0.),(0,1.),(1,0.),(1,1.),(1,0.)])
        with self.assertRaises(ValueError):
            list(m.samples(1))

    def test_detect_single_dragged_vertex(self):
        m = module()
        points = np.array([[.01, 0, x] for x in (.1,.6,.8,1.,1.4)])
        ids = m.distal_indices(points, np.zeros(3), np.array([0.,0.,1.]))
        np.testing.assert_array_equal(ids, [1,2,3])
        target = points.copy()
        target[2,0] += .1
        median, peak, worst = m.part_error(points, target, np.eye(4), ids)
        self.assertEqual((median, worst), (0.,2))
        self.assertAlmostEqual(peak, .1)
        with self.assertRaises(ValueError):
            m.part_error(points, target, np.eye(4), [])


if __name__ == "__main__":
    unittest.main()

