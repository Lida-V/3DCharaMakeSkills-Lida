"""Portable checks of the cloth-fit numeric core and script safety guards."""
import importlib.util
from pathlib import Path
import unittest

try:
    import numpy as np
except ImportError:                                     # the core needs numpy; Blender bundles it
    np = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_cloth_fit.py'
CF = None
if np is not None:
    spec = importlib.util.spec_from_file_location('portable_cloth_fit', SCRIPT)
    CF = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(CF)


class ClothFitSafety(unittest.TestCase):
    def test_script_is_ascii_gpl_and_non_destructive(self):
        text = SCRIPT.read_text(encoding='utf-8')
        text.encode('ascii')
        self.assertTrue(text.startswith('# SPDX-License-Identifier: GPL-3.0-or-later\n'))
        self.assertNotIn('save_mainfile', text)
        self.assertNotIn('unlink(', text)


@unittest.skipIf(np is None, 'numpy is required for the numeric core')
class ClothFitCore(unittest.TestCase):
    def test_inspect_clearance_counts_penetrating_and_below_gap(self):
        pts = np.array([
            [0.0, 0.0, 0.0],    # -1 mm (penetrating)
            [0.0, 0.0, 0.0005], # +0.5 mm (below 1.2 mm)
            [0.0, 0.0, 0.0020], # +2.0 mm (ok)
            [0.0, 0.0, 0.0],    # unmeasured
        ])
        locs = np.array([
            [0.0, 0.0, 0.0010],
            [0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0],
        ])
        nors = np.tile([0.0, 0.0, 1.0], (4, 1))
        valid = np.array([True, True, True, False])
        stats = CF.inspect_clearance(pts, locs, nors, valid, gap=0.0012)
        self.assertEqual(stats['vertex_count'], 4)
        self.assertEqual(stats['measured_count'], 3)
        self.assertEqual(stats['penetrating_count'], 1)
        self.assertEqual(stats['below_gap_count'], 2)
        self.assertAlmostEqual(stats['min_gap_mm'], -1.0, places=3)
        self.assertAlmostEqual(stats['max_gap_mm'], 2.0, places=3)

    def test_push_out_preserves_minimum_need_and_smooths_neighbours(self):
        pts = np.array([(0.01 * i, 0.0, 0.0) for i in range(5)])
        locs = pts.copy()
        locs[2, 2] = 0.001  # vertex 2 is 1 mm inside along -Z normal
        nors = np.tile([0.0, 0.0, 1.0], (5, 1))
        valid = np.array([False, False, True, False, False])
        edges = np.array([(i, i + 1) for i in range(4)])

        disp = CF.push_out_displacements(pts, locs, nors, valid, edges, gap=0.0012, iterations=3)
        # Vertex 2 needed at least 2.2 mm along +Z and must never drop below that
        self.assertGreaterEqual(disp[2, 2], 0.0022 - 1e-9)
        # Neighbours 1 and 3 smoothly share the push so cloth bends smoothly
        self.assertGreater(disp[1, 2], 0.0)
        self.assertGreater(disp[3, 2], 0.0)

    def test_push_out_leaves_vertices_above_gap_unchanged_without_neighbours(self):
        pts = np.array([[0.0, 0.0, 0.003], [0.05, 0.0, 0.004]])
        locs = np.array([[0.0, 0.0, 0.0], [0.05, 0.0, 0.0]])
        nors = np.tile([0.0, 0.0, 1.0], (2, 1))
        valid = np.array([True, True])
        edges = np.zeros((0, 2), int)
        disp = CF.push_out_displacements(pts, locs, nors, valid, edges, gap=0.0012, iterations=2)
        np.testing.assert_allclose(disp, 0.0)

    def test_push_out_unifies_split_seam_displacements(self):
        pts = np.array([
            [0.0, 0.0, 0.0],
            [0.01, 0.0, 0.0],
            [0.01, 0.0, 0.0],  # duplicate seam vertex at vertex 1
        ])
        locs = np.array([
            [0.0, 0.0, 0.0],
            [0.01, 0.0, 0.001],
            [0.01, 0.0, 0.0],
        ])
        nors = np.tile([0.0, 0.0, 1.0], (3, 1))
        valid = np.array([False, True, True])
        edges = np.array([[0, 1]])
        disp = CF.push_out_displacements(pts, locs, nors, valid, edges, gap=0.0012, iterations=2)
        np.testing.assert_allclose(disp[1], disp[2])
        self.assertGreaterEqual(disp[1, 2], 0.0022 - 1e-9)

    def test_conform_depth_shift_follows_curved_surface_with_gap(self):
        xs = np.linspace(-0.02, 0.02, 5)
        zs = np.linspace(1.0, 1.04, 5)
        pts = np.array([[x, 0.0, z] for x in xs for z in zs])
        # Curved surface depth along front (0, -1, 0): y_surf(x) = -0.01 * (1 - (x/0.03)^2)
        # In front = (0, -1, 0) coordinates, depth = -y.

        def sampler(origins, _ray_dir):
            ox = origins[:, 0]
            y_surf = -0.010 * (1.0 - (ox / 0.04) ** 2)
            return -y_surf

        disp, stats = CF.conform_depth_shift(pts, sampler, front=(0.0, -1.0, 0.0), gap=0.001, grid=16, smooth_passes=1)
        moved = pts + disp
        for p in moved:
            target_y = -0.010 * (1.0 - (p[0] / 0.04) ** 2) - 0.001
            self.assertAlmostEqual(p[1], target_y, delta=0.0005)
        self.assertGreater(stats['max_shift_mm'], 5.0)

    def test_conform_depth_shift_fills_nan_holes(self):
        pts = np.array([
            [-0.01, 0.0, 1.0],
            [0.0, 0.0, 1.0],
            [0.01, 0.0, 1.0],
            [0.0, 0.0, 1.01],
        ])

        def sampler(origins, _ray_dir):
            out = np.full(len(origins), 0.005, float)
            out[len(origins) // 2] = np.nan
            return out

        disp, stats = CF.conform_depth_shift(pts, sampler, front=(0.0, -1.0, 0.0), gap=0.001, grid=6, smooth_passes=1)
        self.assertGreaterEqual(stats['filled_cells'], 1)
        np.testing.assert_allclose(disp[:, 1], -0.006, atol=1e-4)

    def test_merge_groups_handles_empty(self):
        inv, counts = CF.merge_groups(np.zeros((0, 3)))
        self.assertEqual(len(inv), 0)
        self.assertEqual(len(counts), 0)


if __name__ == '__main__':
    unittest.main()
