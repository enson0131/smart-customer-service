import tempfile
import unittest
from pathlib import Path

from service.orchestration.skills import discover_skills


class SkillDiscoveryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "sample" / "SKILL.md"
        self.path.parent.mkdir()

    def test_new_skill_discovered_and_loaded_only_by_catalog_name(self):
        self.path.write_text("---\nname: sample\ndescription: 示例场景\n---\n办理步骤", encoding="utf-8")
        catalog, load_skill = discover_skills(self.root)
        self.assertEqual(catalog, "- sample：示例场景")
        self.assertEqual(load_skill.invoke({"name": "sample"}), "办理步骤")
        self.assertIn("未找到", load_skill.invoke({"name": "sample/SKILL.md"}))

    def test_invalid_skill_reports_its_file(self):
        for metadata, body in [("name: other\ndescription: 示例", "步骤"),
                               ("name: sample", "步骤"),
                               ("name: [", "步骤"),
                               ("name: sample\ndescription: 示例", "")]:
            with self.subTest(metadata=metadata, body=body):
                self.path.write_text(f"---\n{metadata}\n---\n{body}", encoding="utf-8")
                with self.assertRaises(ValueError) as error:
                    discover_skills(self.root)
                self.assertIn(str(self.path), str(error.exception))
