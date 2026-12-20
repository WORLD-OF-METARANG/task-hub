import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import generate_org_gemini_context as ctx_gen  # noqa: E402


class TestOrgGeminiContext(unittest.TestCase):
    def test_generates_all_active_repo_blueprints_without_secrets(self):
        reg = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        expected_n = len(reg.get("repositories", []))
        manifest = ctx_gen.generate_all()
        self.assertEqual(manifest["total_repositories"], expected_n)
        self.assertGreaterEqual(expected_n, 40)
        self.assertTrue((ROOT / "GEMINI.md").is_file())
        self.assertTrue((ROOT / "docs" / "tasks" / "README.md").is_file())
        for rel in manifest["generated_files"]:
            fp = ROOT / rel
            self.assertTrue(fp.is_file(), f"Missing {rel}")
            txt = fp.read_text(encoding="utf-8")
            self.assertIn("metarang://cli/gemini-config", txt)


if __name__ == "__main__":
    unittest.main()
