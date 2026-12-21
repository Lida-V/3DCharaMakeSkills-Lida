import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts/lida_camera_review.py"
spec = importlib.util.spec_from_file_location("review", path)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class CameraReview(unittest.TestCase):
    def test_relative_rotation(self):
        front = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        turned = ((0, 0, -1), (0, 1, 0), (1, 0, 0))
        angles = review.view_angles((1, 1, 1), front)
        self.assertEqual(angles, review.view_angles((1, 1, -1), turned))
        self.assertEqual(angles[0], 45)
        self.assertAlmostEqual(angles[1], 35.26438968)
        for direction, basis in [((0, 0, 0), front), ((1, 1, 1), front[:1]*3)]:
            with self.assertRaises(ValueError):
                review.view_angles(direction, basis)

    def test_interpolation_and_return(self):
        pose = {}
        for yaw in range(-120, 121):
            pose.update(review.weights(yaw, 0))
            self.assertEqual(len(pose), 11)
            self.assertTrue(all(0 <= v <= 1 for v in pose.values()))
            if 30 <= abs(yaw) <= 90:
                self.assertAlmostEqual(sum(pose.values()), 1)
        self.assertFalse(any(pose.values()))
        self.assertEqual(review.weights(-37.5, 0, .6)["AFXF_Design45_R"], .3)
        self.assertEqual(review.weights(45, 25)["AFXF_HighOblique25"], 1)
        self.assertEqual(review.weights(0, -25)["AFXF_Low25"], 1)
        pose.update(review.weights(45, 25))
        pose.update(review.weights(0, 0))
        self.assertFalse(any(pose.values()))
        with self.assertRaises(ValueError):
            review.weights(float("nan"), 0)

    def test_paired_motion(self):
        off = {key: {"a": (0, 0, 0), "b": (1, 1, 1)} for key in review.REGIONS}
        on = dict(off, cheeks={"b": (1, 1, 1), "a": (3, 4, 0)})
        self.assertEqual(review.sample(1, off, on), [1, 0, 5, 0, 0, 0])
        for bad in [{}, {"c": (0, 0, 0)}, dict(off["eyes"], a=(0, 0, float("inf")))]:
            with self.assertRaises(ValueError):
                review.sample(0, off, dict(on, eyes=bad))
