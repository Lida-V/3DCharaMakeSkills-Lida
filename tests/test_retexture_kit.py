"""Portable checks of the retexture-kit numeric core; Blender runs stay outside this package."""
import importlib.util
from pathlib import Path
import unittest

try:
    import numpy as np
except ImportError:                                     # the core needs numpy; Blender bundles it
    np = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_retexture_kit.py'
RK = None
if np is not None:
    spec = importlib.util.spec_from_file_location('portable_retexture_kit', SCRIPT)
    RK = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RK)


@unittest.skipIf(np is None, 'numpy is required for the numeric core')
class RetextureKitCore(unittest.TestCase):
    def test_frame_fit_identity_and_normalised_return(self):
        rng = np.random.default_rng(2)
        sent = rng.uniform((-0.2, -0.1, 0.8), (0.2, 0.1, 1.7), (300, 3))
        k, off, moved = RK.frame_fit(sent, sent + 1e-5, 1e-4)
        self.assertFalse(moved)
        lo, hi = sent.min(0), sent.max(0)
        ret = sent - (lo + hi) / 2
        ret[:, 2] -= ret[:, 2].min()
        ret /= (hi - lo).max()
        k, off, moved = RK.frame_fit(sent, ret, 1e-4)
        self.assertTrue(moved)
        np.testing.assert_allclose(ret * k + off, sent, atol=1e-9)

    def test_nearest_dist(self):
        a = np.array([(0, 0, 0), (1, 0, 0)], float)
        b = np.array([(0, 0, 0.5), (1, 0, 0)], float)
        np.testing.assert_allclose(RK.nearest_dist(a, b), [0.5, 0.0])

    def test_face_normal(self):
        n = RK.face_normal([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
        np.testing.assert_allclose(n, [0, 0, 1])

    def test_match_face_needs_close_corners_and_same_side(self):
        quad = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], float) * 0.01
        up = np.array([0, 0, 1.0])
        shifted = quad[[2, 3, 0, 1]] + 0.0002                 # same face, other corner order, 0.35 mm off
        back = quad[::-1]                                     # same corners, facing the other way
        far = quad + 0.002
        cands = [(7, back, -up), (8, far, up), (9, shifted, up)]
        m = RK.match_face(quad, up, cands, 0.0006)
        self.assertEqual(m[0], 9)
        self.assertEqual(list(m[1]), [2, 3, 0, 1])
        self.assertIsNone(RK.match_face(quad, up, [(7, back, -up), (8, far, up)], 0.0006))

    def test_mask_box_ignores_thin_lines(self):
        m = np.zeros((200, 200), bool)
        m[50:150, 60:140] = True
        m[10, :] = True                                       # a one-pixel wire line across the image
        self.assertEqual(RK.mask_box(m), (60, 50, 140, 150))

    def test_resize_keeps_constant_and_shape(self):
        img = np.ones((40, 30, 4)) * 0.25
        out = RK.resize(img, 64, 48)
        self.assertEqual(out.shape, (64, 48, 4))
        np.testing.assert_allclose(out, 0.25)

    def test_silhouette_by_alpha_or_background(self):
        img = np.zeros((50, 50, 4))
        img[:, :, 3] = 0
        img[10:40, 10:40] = (1, 0, 0, 1)
        mask, how = RK.silhouette(img)
        self.assertEqual(how, 'alpha')
        self.assertEqual(int(mask.sum()), 900)
        opaque = np.ones((50, 50, 4))
        opaque[:, :, :3] = 0.9
        opaque[10:40, 10:40, :3] = (0.2, 0.3, 0.4)
        mask, how = RK.silhouette(opaque)
        self.assertEqual(how, 'background colour')
        self.assertEqual(int(mask.sum()), 900)

    def test_fit_reference_moves_box_onto_guide(self):
        guide = np.zeros((256, 256), bool)
        guide[40:200, 60:180] = True
        ref = np.zeros((256, 256, 4))
        ref[30:206, 50:186] = (0.5, 0.5, 0.5, 1)             # about 8% larger than the guide
        out, info = RK.fit_reference(ref, guide, 256)
        self.assertIsNotNone(out)
        self.assertGreater(info['iou_after'], info['iou_before'])
        self.assertGreater(info['iou_after'], 0.97)
        far = np.zeros((256, 256, 4))
        far[100:120, 100:120] = (0.5, 0.5, 0.5, 1)
        out, info = RK.fit_reference(far, guide, 256)
        self.assertIsNone(out)
        self.assertIn('error', info)


if __name__ == '__main__':
    unittest.main()
