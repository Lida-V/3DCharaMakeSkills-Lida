import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_face_ratio.py"
spec = importlib.util.spec_from_file_location("face_ratio", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FaceRatioTests(unittest.TestCase):
    def test_different_scales_and_signed_directions(self):
        result = module.estimate([(80, 24), (160, 56)], (120, 30), 100, (240, 78))
        self.assertAlmostEqual(result["chin_down_mm"], 7.5)
        self.assertAlmostEqual(result["after_minus_target"], 0)
        self.assertAlmostEqual(module.estimate([(40, 10)], (80, 24), 80)["chin_down_mm"], -4.0)

    def test_invalid_inputs(self):
        for refs, model, width in [([], (2, 1), 10), ([(0, 1)], (2, 1), 10),
                                   ([(3, 1)], (2, 1), float("nan")), ([(3, 1)], (2, -1), 10)]:
            with self.assertRaises(ValueError):
                module.estimate(refs, model, width)
