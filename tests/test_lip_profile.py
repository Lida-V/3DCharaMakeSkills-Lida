# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
import unittest
import numpy as np

script = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_facial_builder.py"
spec = importlib.util.spec_from_file_location("facial", script)
facial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(facial)


class LipProfileTests(unittest.TestCase):
    def setUp(self):
        self.points = np.array([[x, y, z*side] for side in (1, -1) for x in (-6, 0, 6)
                                for y, z in [(1, 4), (-2, 2), (3, .3)]] + [[0, 0, -20], [0, 0, -21]], float) * .001
        self.sections = {str(i): list(range(i, i+3)) for i in range(0, 18, 3)}

    def generate(self, jaw=-.020):
        return facial.compute_vowel_displacements(self.points, [0, 0, 0], .010, range(9), range(9, 20),
                                                  jaw_fixed_z=jaw, lip_band_m=.0045)["vowels"]

    def test_preserves_both_profiles_and_opens_mouth(self):
        keys = self.generate()
        self.assertEqual(len(keys), 5)
        for d in list(keys.values()) + [.4*keys["aa"]+.6*keys["ou"]]:
            self.assertGreater(d[4, 2], 0)
            self.assertLess(d[13, 2], 0)
            self.assertFalse(d[-2:].any())
            for rows in facial.lip_profile_audit(self.points, self.points+d, self.sections).values():
                for row in rows:
                    self.assertLess(row["profile_drift_mm"], 1e-8)
                    for field in ("depth_mm", "height_mm", "roll_mm"):
                        self.assertAlmostEqual(row[field], rows[0][field])

    def test_detects_flattening_with_unchanged_endpoints(self):
        target = self.points.copy()
        target[1] = (target[0]+target[2])*.5
        rows = facial.lip_profile_audit(self.points, target, self.sections)["0"]
        self.assertGreater(rows[0]["roll_mm"], 1.)
        self.assertLess(rows[-1]["roll_mm"], 1e-8)
        self.assertGreater(rows[-1]["profile_drift_mm"], 1.)

    def test_conflicting_masks(self):
        with self.assertRaises(ValueError):
            self.generate(-.003)
        with self.assertRaises(ValueError):
            facial.lip_profile_audit(self.points, self.points, {"bad": [1, 1, 0]})
