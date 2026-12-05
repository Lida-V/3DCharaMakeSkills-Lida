"""Portable checks of the rig-return numeric core; Blender runs stay outside this package."""
import importlib.util
from pathlib import Path
import unittest

try:
    import numpy as np
except ImportError:                                     # the core needs numpy; Blender bundles it
    np = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_rig_return.py'
RR = None
if np is not None:
    spec = importlib.util.spec_from_file_location('portable_rig_return', SCRIPT)
    RR = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RR)

PARENTS = {'Hips': None, 'Spine': 'Hips', 'Neck': 'Spine', 'Head': 'Neck',
           'L_Shoulder': 'Spine', 'L_UpperArm': 'L_Shoulder', 'R_Shoulder': 'Spine', 'R_UpperArm': 'R_Shoulder',
           'L_UpperLeg': 'Hips', 'R_UpperLeg': 'Hips'}


@unittest.skipIf(np is None, 'numpy is required for the numeric core')
class RigReturnCore(unittest.TestCase):
    def test_fit_frame_recovers_scale_and_offset(self):
        rng = np.random.default_rng(1)
        sent = rng.uniform((-0.3, -0.1, 0.0), (0.3, 0.2, 1.6), (200, 3))
        lo, hi = sent.min(0), sent.max(0)
        scale = (hi - lo).max()
        ret = sent.copy()
        ret[:, 0] -= (lo[0] + hi[0]) / 2
        ret[:, 1] -= (lo[1] + hi[1]) / 2
        ret[:, 2] -= lo[2]
        ret /= scale
        s, off = RR.fit_frame(sent, ret)
        self.assertAlmostEqual(s, scale, places=9)
        np.testing.assert_allclose(ret * s + off, sent, atol=1e-9)

    def test_map_points_by_index_and_by_nearest(self):
        pts = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], float)
        idx, how, dist = RR.map_points(pts, pts.copy())
        self.assertEqual(how, 'index')
        self.assertEqual(list(idx), [0, 1, 2])
        shuffled = pts[[2, 0, 1]]
        idx, how, dist = RR.map_points(pts, shuffled)
        self.assertEqual(how, 'nearest')
        self.assertEqual(list(idx), [1, 2, 0])
        self.assertAlmostEqual(dist, 0.0)
        merged = pts[:2]                                  # one vertex merged away in the return
        idx, how, dist = RR.map_points(pts, merged)
        self.assertEqual(how, 'nearest')
        self.assertAlmostEqual(dist, 1.0)

    def test_branch_shares_flags_shoulder_on_hair_but_not_two_legs(self):
        hair = [{'Head': 0.7, 'L_Shoulder': 0.3}, {'Head': 1.0}, {'Head': 0.5, 'Neck': 0.5}]
        shares = RR.branch_shares(PARENTS, hair)
        self.assertEqual(shares['main_bone'], 'Head')
        self.assertIn('L_Shoulder', shares['outside'])
        self.assertNotIn('Neck', shares['outside'])        # an ancestor of the vertex's own bone
        self.assertAlmostEqual(shares['outside_share'], 0.3 / 3.0)
        skirt = [{'L_UpperLeg': 1.0}, {'R_UpperLeg': 1.0}, {'L_UpperLeg': 0.8, 'Hips': 0.2}]
        self.assertEqual(RR.branch_shares(PARENTS, skirt)['outside_share'], 0.0)
        shoe = [{'L_UpperLeg': 0.6, 'R_UpperLeg': 0.4}]
        self.assertAlmostEqual(RR.branch_shares(PARENTS, shoe)['outside_share'], 0.4)

    def test_rules_remove_move_only_above_and_fallback(self):
        weights = [{'Head': 0.5, 'L_Shoulder': 0.5}, {'L_Shoulder': 1.0}, {'Neck': 1.0}]
        coords = [(0, 0, 1.5), (0, 0, 1.3), (0, 0, 1.45)]
        rules = ['drop the shoulder from hair', {'remove': ['L_Shoulder']}]
        out, stats = RR.apply_rules(weights, coords, rules, 'Head')
        self.assertEqual(out[0], {'Head': 1.0})
        self.assertEqual(out[1], {'Head': 1.0})            # nothing left -> fallback
        self.assertEqual(stats[0]['fallback'], 1)
        out, _ = RR.apply_rules(weights, coords, [{'move': {'L_Shoulder': 'Spine'}}], 'Head')
        self.assertAlmostEqual(out[0]['Spine'], 0.5)
        out, _ = RR.apply_rules(weights, coords, [{'only_above': {'z': 1.4, 'bones': ['Head']}}], 'Head')
        self.assertEqual(out[0], {'Head': 1.0})
        self.assertEqual(out[1], {'L_Shoulder': 1.0})      # below the height, untouched
        self.assertEqual(out[2], {'Head': 1.0})            # above, Neck removed -> fallback

    def test_rules_where_and_blend_above(self):
        weights = [{'Neck': 1.0}] * 3
        coords = [(0.2, 0, 1.0), (0.0, 0, 1.05), (0.0, 0, 1.2)]
        out, stats = RR.apply_rules(weights, coords, [{'where': {'abs_x_below': 0.1}, 'only': {'Head': 1.0}}], 'Hips')
        self.assertEqual(out[0], {'Neck': 1.0})
        self.assertEqual(out[1], {'Head': 1.0})
        self.assertEqual(stats[0]['verts_in_where'], 2)
        out, _ = RR.apply_rules(weights, coords, [{'blend_above': {'z0': 1.0, 'z1': 1.1, 'to': {'Head': 1.0}}}], 'Hips')
        self.assertEqual(out[0], {'Neck': 1.0})
        self.assertAlmostEqual(out[1]['Head'], 0.5)       # smoothstep at the middle
        self.assertEqual(out[2], {'Head': 1.0})

    def test_copy_from_uses_sampler_with_distance_falloff(self):
        weights = [{'L_UpperArm': 1.0}] * 3
        coords = [(0, 0, 0), (0, 0, 1), (0, 0, 2)]
        dists = {0: 0.0, 1: 0.003, 2: 0.01}

        def sample(rule, index, co):
            return {'Spine': 1.0}, dists[index]

        rule = {'copy_from': {'object': 'Top', 'material': None, 'd0': 0.002, 'd1': 0.004}}
        out, stats = RR.apply_rules(weights, coords, [rule], 'Hips', sample=sample)
        self.assertEqual(out[0], {'Spine': 1.0})
        self.assertAlmostEqual(out[1]['Spine'], 0.5)
        self.assertEqual(out[2], {'L_UpperArm': 1.0})
        self.assertEqual(stats[0]['copied'], 2)

    def test_at_most_four_influences(self):
        row = {'a': 0.3, 'b': 0.25, 'c': 0.2, 'd': 0.15, 'e': 0.1}
        out, fell = RR._normalise(row, 'Hips')
        self.assertFalse(fell)
        self.assertEqual(set(out), {'a', 'b', 'c', 'd'})
        self.assertAlmostEqual(sum(out.values()), 1.0)

    def test_band_table_and_rigid_deviation(self):
        z = np.array([1.50, 1.51, 1.53])
        matrix = np.array([[1.0, 0.0], [0.5, 0.5], [0.0, 1.0]])
        rows = RR.band_table(z, matrix, ['Head', 'Neck'], step=0.02)
        self.assertEqual(rows[0]['z'], 1.52)
        self.assertEqual(rows[0]['weights'], {'Neck': 1.0})
        self.assertEqual(rows[1]['verts'], 2)
        rest = np.array([(0, 0, 1.0), (0, 0.1, 1.0)])
        turn = np.eye(4)
        turn[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
        posed = (np.c_[rest, np.ones(2)] @ turn.T)[:, :3]
        posed[1] += (0.0, 0.0, 0.004)                     # one vertex lags 4 mm
        dev = RR.rigid_deviation(rest, posed, turn)
        np.testing.assert_allclose(dev, [0.0, 0.004], atol=1e-12)
        bands = RR.deviation_bands(rest[:, 2], dev, 0.98, 0.02)
        self.assertEqual(bands[0]['max_mm'], 4.0)

    def test_script_rules(self):
        text = SCRIPT.read_text(encoding='ascii')          # ASCII only
        self.assertTrue(text.startswith('# SPDX-License-Identifier: GPL-3.0-or-later'))
        for word in ('register_class', 'bpy.app.handlers', 'save_mainfile('):
            self.assertNotIn(word, text)
        self.assertIn('unverified', text)


if __name__ == '__main__':
    unittest.main()
