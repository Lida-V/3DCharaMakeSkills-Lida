"""Portable checks of the spring-build numeric core; Blender runs stay outside this package."""
import importlib.util
import math
from pathlib import Path
import unittest

try:
    import numpy as np
except ImportError:                                     # the core needs numpy; Blender bundles it
    np = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_spring_build.py'
SB = None
if np is not None:
    spec = importlib.util.spec_from_file_location('portable_spring_build', SCRIPT)
    SB = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(SB)


def skirt(columns=8, rings=12, top=1.0, bottom=0.4, radius=0.2):
    """A cylinder of points around the z axis."""
    pts = []
    for r in range(rings):
        z = top - (top - bottom) * r / (rings - 1)
        for a in range(columns * 6):
            ang = 2 * math.pi * a / (columns * 6)
            pts.append((radius * math.cos(ang), radius * math.sin(ang), z))
    return np.array(pts)


@unittest.skipIf(np is None, 'numpy is required for the numeric core')
class SpringBuildCore(unittest.TestCase):
    def test_chain_weights_sum_to_one_and_peak_mid_bone(self):
        for n in (1, 3, 5):
            for t in np.linspace(0, n, 41):
                w = SB.chain_weights(float(t), n)
                self.assertAlmostEqual(sum(w.values()), 1.0, places=9)
                self.assertTrue(all(0 <= k < n for k in w))
        self.assertEqual(SB.chain_weights(1.5, 3), {1: 1.0})
        self.assertEqual(SB.chain_weights(2.0, 3), {2: 0.5, 1: 0.5})

    def test_smoothstep_ends(self):
        self.assertEqual(SB.smoothstep(-1), 0.0)
        self.assertEqual(SB.smoothstep(2), 1.0)
        self.assertAlmostEqual(SB.smoothstep(0.5), 0.5)

    def test_radial_grid_joints_follow_the_surface_and_weights_sum(self):
        P = skirt()
        cols = 8
        u = SB.radial_coordinate(P, (0.0, 0.0), cols)
        mask = P[:, 2] < 0.95
        joints, zb, assign, sparse = SB.grid_chains(P, mask, u, cols, True, 3, 0.95, 0.05)
        self.assertEqual(joints.shape, (cols, 4, 3))
        self.assertEqual(sparse, [])
        np.testing.assert_allclose(zb, 0.4, atol=1e-9)
        r = np.linalg.norm(joints[:, 1:, :2], axis=2)        # below the top ring the joints sit on the skirt
        self.assertTrue((r > 0.17).all() and (r < 0.21).all(), r)
        for i, a, row in assign:
            self.assertGreaterEqual(a, 0.0)
            self.assertLessEqual(a, 1.0)
            self.assertAlmostEqual(sum(row.values()), 1.0, places=9)
            self.assertTrue(all(0 <= c < cols for c, _ in row))

    def test_radial_columns_wrap_around(self):
        P = np.array([(0.2, -1e-4, 0.5)])                    # just below angle 0, i.e. near 2*pi
        u = SB.radial_coordinate(P, (0.0, 0.0), 8)
        self.assertGreater(u[0], 7.99)

    def test_blend_into_fades_old_weights(self):
        M = np.array([[1.0, 0.0, 0.0]])
        assign = [(0, 0.25, {(0, 0): 1.0})]
        SB.blend_into(M, 1, assign, {(0, 0): 2})
        np.testing.assert_allclose(M[0], [0.75, 0.0, 0.25])

    def test_linear_coordinate_edge_fades_in(self):
        P = np.array([(0.20, 0, 1), (0.22, 0, 1), (0.40, 0, 1), (0.57, 0, 1)])
        u, extra, ax = SB.linear_coordinate(P, 0.22, 0.57, 4, side=1, edge=0.04)
        np.testing.assert_allclose(u[[1, 3]], [0.0, 3.0])
        self.assertLess(extra[0], 1.0)
        self.assertEqual(extra[1], 1.0)

    def test_axis_chain_roots_near_the_parent(self):
        t = np.linspace(0, 1, 200)
        tail = np.stack([np.zeros_like(t), -0.1 - 0.6 * t, 0.9 - 0.2 * t], 1)
        joints, u = SB.axis_chain(tail, np.array((0.0, 0.0, 1.0)), 4)
        self.assertEqual(len(joints), 5)
        self.assertLess(np.linalg.norm(joints[0] - (0, -0.1, 0.9)), 0.05)   # end joints average a half window
        self.assertLess(np.linalg.norm(joints[-1] - (0, -0.7, 0.7)), 0.05)
        self.assertLess(u.min(), 0.1)
        self.assertGreater(u.max(), 3.9)

    def test_hanging_small_pieces_stay_rigid(self):
        rng = np.random.default_rng(3)
        beads = []
        for k in range(6):                                   # six beads of 30 points below the pivot
            c = np.array((0.05, 0.0, 1.40 - 0.03 * k))
            beads.extend(c + rng.uniform(-0.004, 0.004, (30, 3)))
        P = np.array(beads)
        comps = [list(range(30 * k, 30 * k + 30)) for k in range(6)]
        joints, mask, t = SB.hanging_chain(P, comps, lambda px: SB.select_mask(px, None), 1.42, 3)
        self.assertTrue(mask.all())
        for comp in comps:                                   # one position along the chain per bead
            self.assertAlmostEqual(float(np.ptp(t[comp])), 0.0, places=12)
        self.assertAlmostEqual(joints[0][2], 1.42)

    def test_select_mask_filters(self):
        P = np.array([(-0.1, 0, 0), (0.0, 0, 0), (0.1, 0, 0)])
        self.assertEqual(list(SB.select_mask(P, {"x_min": 0.05})), [False, False, True])
        self.assertEqual(list(SB.select_mask(P, {"x_max": -0.05})), [True, False, False])
        self.assertEqual(list(SB.select_mask(P, {"abs_x_max": 0.05})), [False, True, False])

    def test_collect_chains_orders_and_skips_end_bones(self):
        names = ['J_Sec_Hair1_2', 'J_Sec_Hair1_1', 'J_Sec_Hair1_end', 'J_Sec_Hair2_1', 'J_Bip_C_Head', 'J_Sec_Hair1_10']
        chains = SB.collect_chains(names, ['J_Sec_Hair'])
        self.assertEqual(chains, {'J_Sec_Hair1': ['J_Sec_Hair1_1', 'J_Sec_Hair1_2', 'J_Sec_Hair1_10'],
                                  'J_Sec_Hair2': ['J_Sec_Hair2_1']})


if __name__ == '__main__':
    unittest.main()
