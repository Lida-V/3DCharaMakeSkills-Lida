import importlib.util
import pathlib
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "lida-avatar-workflow" / "scripts" / "lida_cel_toon.py"


def load_module():
    spec = importlib.util.spec_from_file_location("lida_cel_toon", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCelToon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()

    def test_script_is_ascii_gpl_and_non_destructive(self):
        text = SCRIPT.read_text(encoding="utf-8")
        text.encode("ascii")
        self.assertIn("SPDX-License-Identifier: GPL-3.0-or-later", text)
        self.assertIn("Lida", text)
        self.assertNotIn("save_mainfile", text)
        self.assertNotIn("unlink(", text)
        self.assertIn("unverified", text)

    def test_role_classification_supports_en_and_ja(self):
        c = self.mod.classify_material_role
        self.assertEqual(c("Eyelash_L", "Mat_Lash"), "eyelash")
        self.assertEqual(c("\u776b\u6bdb_L", ""), "eyelash")
        self.assertEqual(c("Eye_L", "Iris_Mat"), "eye")
        self.assertEqual(c("Hair_Bangs", "Mat_Hair"), "hair")
        self.assertEqual(c("\u524d\u9aea", ""), "hair")
        self.assertEqual(c("Head_Face", "Skin_Mat"), "face")
        self.assertEqual(c("Headphone_L", "Metal_Pink"), "prop")
        self.assertEqual(c("Jacket_Body", "Fabric"), "cloth")

    def test_hair_cel_shading_has_warm_shadow_stepped_spec_and_rim(self):
        base = np.array([0.85, 0.45, 0.22])
        lit = self.mod.evaluate_cel_ink_shading(0.8, 0.9, 0.2, base, role="hair")
        sh1 = self.mod.evaluate_cel_ink_shading(-0.1, 0.9, 0.2, base, role="hair")
        sh2 = self.mod.evaluate_cel_ink_shading(-0.7, 0.9, 0.2, base, role="hair")
        spec = self.mod.evaluate_cel_ink_shading(0.8, 0.9, 0.96, base, role="hair")
        rim = self.mod.evaluate_cel_ink_shading(0.8, 0.12, 0.2, base, role="hair")
        # Crisp 2-band progression: sh2 < sh1 < lit
        self.assertLess(sh2.mean(), sh1.mean())
        self.assertLess(sh1.mean(), lit.mean())
        # Warm shadow tint preserves red > blue ratio (no muddy grey)
        self.assertGreater(sh1[0] / max(sh1[2], 1e-6), base[0] / max(base[2], 1e-6))
        # Stepped specular highlight and rim light brighten over plain lit
        self.assertGreater(spec.mean(), lit.mean() + 0.1)
        self.assertGreater(rim.mean(), lit.mean() + 0.05)

    def test_face_stays_clean_and_outline_is_tinted_not_pure_black(self):
        base = np.array([0.92, 0.78, 0.72])
        mid = self.mod.evaluate_cel_ink_shading(0.0, 0.85, 0.2, base, role="face")
        # Face remains lit near NL=0 (avoids harsh nose/cheek shadows)
        self.assertGreater(mid.mean(), 0.75)
        self.assertFalse(self.mod.ROLE_PRESETS["face"]["use_outline"])
        self.assertFalse(self.mod.ROLE_PRESETS["eye"]["use_outline"])
        self.assertFalse(self.mod.ROLE_PRESETS["eyelash"]["use_outline"])
        out_col = self.mod.compute_outline_color(np.array([0.85, 0.45, 0.22]), role="hair")
        self.assertGreater(out_col[0], out_col[2])
        self.assertGreater(out_col.mean(), 0.05)

    def test_cli_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)
            inp = p / "in.blend"
            out = p / "out.blend"
            rep = p / "rep.json"
            inp.write_bytes(b"BLENDER")
            out.write_bytes(b"EXISTS")
            code = self.mod.main(["apply", "--input", str(inp), "--out", str(out), "--report", str(rep)])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
