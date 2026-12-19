"""Keep the published workflow discoverable in both languages."""
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/lida-avatar-workflow"


class WorkflowCoverage(unittest.TestCase):
    def test_readmes_cover_current_package(self):
        version = (ROOT / "VERSION").read_text().strip()
        scripts = {p.name for p in (SKILL / "scripts").glob("*.py")}
        manifest = json.loads((ROOT / "publication-manifest.json").read_bytes())
        for en in (False, True):
            text = (ROOT / ("README.en.md" if en else "README.md")).read_text(encoding="utf8")
            self.assertIn(version, text.split("## ")[0])
            refs = SKILL / "references" / ("en" if en else "")
            chapters = {p.name for p in refs.glob("*.md")} - {"README.md"}
            self.assertEqual(chapters, set(re.findall(r"references/(?:en/)?([\w-]+\.md)\)", text)) - {"README.md"})
            self.assertEqual(scripts, set(re.findall(r"`([\w-]+\.py)`", text)))
            for count in (len(chapters), len(scripts), manifest["visible_provenance"]["diagram_pairs"]):
                self.assertRegex(text, rf"(?m)^\| [^|]+ \| {count}\b|^\| [^|]+ \| {count}[\u4e00-\u9fff]")

    def test_documented_scripts_exist(self):
        for page in SKILL.rglob("*.md"):
            for name in re.findall(r"lida_[a-z_0-9]+\.py", page.read_text(encoding="utf8")):
                self.assertTrue((SKILL / "scripts" / name).is_file(), (page, name))

    def test_routes(self):
        for en in (False, True):
            refs = SKILL / "references" / ("en" if en else "")
            for entry in (SKILL / ("SKILL.en.md" if en else "SKILL.md"), refs / "process-index.md"):
                text = entry.read_text(encoding="utf8")
                for chapter in ("rig-motion", "dental-build", "chin-ink", "knee-edge-placement", "expression-adjustment"):
                    self.assertIn(chapter + ".md)", text)
            for chapter, helper in (("mouth-shapes", "lida_dental_arch.py"),
                                    ("expression-adjustment", "lida_face_weights.py"),
                                    ("knee-edge-placement", "lida_joint_check.py")):
                self.assertIn(helper, (refs / (chapter + ".md")).read_text(encoding="utf8"))

    def test_face_weights_module_and_mapping(self):
        path = SKILL / "scripts/lida_face_weights.py"
        spec = importlib.util.spec_from_file_location("weights", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        names = mod.elyse_r4_names()
        self.assertEqual(names["Head_Face"], "Face.Head52")
        for side in "LR":
            self.assertNotEqual(names["Head_Eyelashes_U_" + side], names["Head_Eyelashes_D_" + side])
        self.assertNotEqual(names["blink_L"], names["blink_R"])


if __name__ == "__main__":
    unittest.main()

