"""Portable checks of the pose-stretch numeric core; Blender runs stay outside this package."""
import importlib.util
from pathlib import Path
import unittest

try:
    import numpy as np
except ImportError:                                     # the core needs numpy; Blender bundles it
    np = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_pose_stretch.py'
PS = None
if np is not None:
    spec = importlib.util.spec_from_file_location('portable_pose_stretch', SCRIPT)
    PS = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PS)


def strip(n=6):
    """A row of n points 1 cm apart with edges between neighbours."""
    pts = np.array([(0.01 * i, 0.0, 0.0) for i in range(n)])
    edges = np.array([(i, i + 1) for i in range(n - 1)])
    return pts, edges


@unittest.skipIf(np is None, 'numpy is required for the numeric core')
class PoseStretchCore(unittest.TestCase):
    def test_classify_out_and_long(self):
        l0 = np.array([0.01, 0.01, 0.01, 0.0001, 0.05])
        l1 = np.array([0.012, 0.02, 0.004, 0.01, 0.08])
        ratio, out, longm = PS.classify(l0, l1)
        self.assertEqual(list(out), [False, True, True, False, False])   # tiny rest edge skipped
        self.assertEqual(list(longm), [False, False, False, False, True])  # 2x but only 1 cm change is not long
        self.assertAlmostEqual(ratio[4], 1.6)

    def test_cells_group_by_rest_midpoint(self):
        pts = np.array([(0, 0, 0), (0.01, 0, 0), (0.2, 0, 0), (0.21, 0, 0)])
        edges = np.array([(0, 1), (2, 3)])
        groups = PS.cells(pts, edges, np.array([True, True]))
        self.assertEqual(len(groups), 2)
        self.assertEqual(sorted(len(v) for v in groups.values()), [1, 1])

    def test_grow_rings_and_merged_points(self):
        pts, edges = strip(6)
        pts = np.vstack([pts, pts[5:6]])                   # vertex 6 sits on vertex 5 (a split seam)
        inv, cnt = PS.merge_groups(pts)
        self.assertEqual(inv[5], inv[6])
        sel = np.zeros(7, bool)
        sel[3] = True
        grown = PS.grow(sel, edges, 2, inv)
        self.assertEqual(list(np.where(grown)[0]), [1, 2, 3, 4, 5, 6])  # the coincident vertex joins

    def test_smooth_weights_mixes_only_the_region_and_sums_to_one(self):
        pts, edges = strip(8)
        W = np.zeros((8, 3))
        W[:4, 0] = 1.0
        W[4:, 1] = 1.0
        W[:, 2] = 0.5                                      # a non-bone mask column that must stay
        new, sel = PS.smooth_weights(W, edges, pts, [3, 4], rings=1, iterations=3, columns=[0, 1])
        self.assertEqual(list(np.where(sel)[0]), [2, 3, 4, 5])
        np.testing.assert_allclose(new[~sel], W[~sel])
        np.testing.assert_allclose(new[:, 2], 0.5)
        np.testing.assert_allclose(new[sel][:, :2].sum(1), 1.0)
        self.assertGreater(new[3, 1], 0.0)                 # the hard step is now blended
        self.assertGreater(new[4, 0], 0.0)

    def test_smooth_keeps_split_seam_equal(self):
        pts, edges = strip(6)
        pts = np.vstack([pts, pts[3:4]])
        edges = np.vstack([edges, [(6, 2)]])               # a duplicate of vertex 3 on the other side of a seam
        W = np.zeros((7, 2))
        W[:3, 0] = 1
        W[3:, 1] = 1
        new, sel = PS.smooth_weights(W, edges, pts, [3], rings=1, iterations=4)
        np.testing.assert_allclose(new[3], new[6])

    def test_small_weights_are_dropped(self):
        pts, edges = strip(4)
        W = np.array([[1, 0], [1, 0], [0.995, 0.005], [1, 0]], float)
        new, _ = PS.smooth_weights(W, edges, pts, [2], rings=0, iterations=0)
        self.assertEqual(new[2, 1], 0.0)
        self.assertAlmostEqual(new[2, 0], 1.0)

    def test_resolve_steps_expands_chains_and_humanoid(self):
        bones = ['Hips', 'L_Arm', 'Hair_A_1', 'Hair_A_2', 'Hair_A_end', 'Hair_B_1']
        steps = [{'bone': '@leftUpperArm', 'axis': [0, 1, 0], 'deg': 60},
                 {'chain': 'Hair_', 'axis': [1, 0, 0], 'deg': 10},
                 {'bone': '@head', 'axis': [0, 0, 1], 'deg': 5},
                 {'bone': 'Missing', 'axis': [0, 0, 1], 'deg': 5}]
        out, warnings = PS.resolve_steps(steps, bones, {'leftUpperArm': 'L_Arm'})
        self.assertEqual([b for b, _, _ in out], ['L_Arm', 'Hair_A_1', 'Hair_A_2', 'Hair_B_1'])
        self.assertEqual(len(warnings), 2)

    def test_default_poses_use_humanoid_names(self):
        for steps in PS.DEFAULT_POSES.values():
            for s in steps:
                self.assertTrue(s['bone'].startswith('@'))


if __name__ == '__main__':
    unittest.main()
