"""Run with python tests/test_dental_arch.py, without Blender."""
import importlib.util
from collections import Counter
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_dental_arch.py"
spec = importlib.util.spec_from_file_location("dental", path)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class DentalArch(unittest.TestCase):
    def test_visible_edges(self):
        for mode, visible in [('hidden', (False, False)), ('upper', (True, False)),
                              ('lower', (False, True)), ('both', (True, True)), ('grin', (True, True))]:
            a, b = d.edge_heights(2, -6, mode, inset=.45)
            self.assertEqual((a < 2, b > -6), visible)
            self.assertEqual(a < b, mode == 'grin')
        self.assertEqual(d.edge_heights(0, 0, 'hidden', inset=.5), (.5, -.5))

    def test_closed_oriented_and_scalable(self):
        for side in ('upper', 'lower'):
            dims = dict(half_width=8, front_y=-3, sweep=4, rise=1.2, edge_z=0,
                        height=2, thickness=1.2, rear_lift=.3)
            v, faces = d.arch(side, **dims)
            edges = Counter((a, b) for f in faces for a, b in zip(f, f[1:]+f[:1]))
            self.assertTrue(all(n == edges[b, a] == 1 for (a, b), n in edges.items()))
            self.assertEqual(len(v) - len(edges)//2 + len(faces), 2)
            self.assertAlmostEqual(min(p[1] for p in v), -3)
            self.assertTrue(all(p[2] >= 0 for p in v) if side == 'upper' else min(p[2] for p in v) < 0)
            scaled, other = d.arch(side, **{k: val*.02 for k, val in dims.items()})
            self.assertEqual(other, faces)
            for p, q in zip(v, scaled):
                for a, b in zip(p, q):
                    self.assertAlmostEqual(a*.02, b)

    def test_invalid_targets(self):
        for mode in ('both', 'invalid'):
            with self.assertRaises(ValueError):
                d.edge_heights(1, 0, mode, inset=.2, upper=.6, lower=.6)
        with self.assertRaises(ValueError):
            d.arch('upper', half_width=3, front_y=0, sweep=2, rise=0,
                   edge_z=0, height=1, thickness=0)


if __name__ == '__main__':
    unittest.main()
