import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
ORG_ROOT = HUB_ROOT.parent
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import render_org_governance_graph as rgg  # noqa: E402
import sync_repo_about_metadata as about_sync  # noqa: E402


class TestPath1Step4AboutAndGovGraph(unittest.TestCase):
    def test_phase3_scripts_satisfy_ae_mod_01_and_ae_hc_02(self):
        new_scripts = [
            HUB_ROOT / "scripts" / "sync_repo_about_metadata.py",
            HUB_ROOT / "scripts" / "render_org_governance_graph.py",
            HUB_ROOT / "scripts" / "gov_graph" / "loaders.py",
            HUB_ROOT / "scripts" / "gov_graph" / "i18n_templates.py",
        ]
        descriptors = []
        for fp in new_scripts:
            self.assertTrue(fp.is_file(), f"Missing {fp}")
            raw = fp.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"CRLF forbidden in {fp.name}")
            txt = raw.decode("utf-8")
            loc = len(txt.splitlines())
            self.assertLessEqual(loc, 250, f"{fp.name} has {loc} LOC (must be <= 250)")
            descriptors.append({
                "filename": fp.relative_to(HUB_ROOT).as_posix(),
                "status": "added",
                "content": txt,
                "line_count": loc,
            })

        auditor_path = ORG_ROOT / "audit-engine" / "engine" / "modular_anti_hardcode_auditor.py"
        if auditor_path.is_file():
            sys.path.insert(0, str(auditor_path.parent)) if str(auditor_path.parent) not in sys.path else None; spec = importlib.util.spec_from_file_location("ae_auditor", auditor_path)
            mod = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(mod)
            findings = mod.evaluate_ae_mod_rules(descriptors)
            self.assertEqual(findings, [], f"AE-MOD/AE-HC violations: {findings}")

    def test_about_sync_diff_only_dry_run_and_apply(self):
        reg = json.loads((HUB_ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        sample = reg["repositories"][0]
        slug = sample["name"]

        same_diff = about_sync.compute_about_diff(
            {
                "description": sample["about_description"],
                "homepage": sample["homepage_url"],
                "topics": list(reversed(sample["topics"])),
            },
            {
                "slug": slug,
                "description": sample["about_description"],
                "homepage": sample["homepage_url"],
                "topics": sample["topics"],
            },
        )
        self.assertFalse(same_diff["changed"])

        calls = []

        def fake_api(method, endpoint, payload=None):
            calls.append((method, endpoint, payload))
            if method == "GET":
                return {
                    "description": "Outdated description",
                    "homepage": sample["homepage_url"],
                    "topics": sample["topics"],
                }
            return {"ok": True}

        dry = about_sync.sync_all_about(apply=False, filter_repos={slug}, api_call=fake_api)
        self.assertTrue(dry["ok"])
        self.assertEqual(dry["planned"], 1)
        self.assertEqual(dry["updated"], 0)
        self.assertEqual([c[0] for c in calls], ["GET"])

        calls.clear()
        applied = about_sync.sync_all_about(apply=True, filter_repos={slug}, api_call=fake_api)
        self.assertTrue(applied["ok"])
        self.assertEqual(applied["updated"], 1)
        self.assertEqual([c[0] for c in calls], ["GET", "PATCH"])

    def test_governance_graph_renderer_7lang_rtl_zwnj_and_idempotency(self):
        sources = rgg.load_governance_sources(ORG_ROOT)
        self.assertGreaterEqual(len(sources["active_repos"]), 40)
        self.assertGreaterEqual(len(sources["sheet_tabs"]), 12)
        self.assertTrue(sources["control_plane_repos"])

        ctx_web = rgg.build_repo_context(sources, ORG_ROOT, "web-nextjs")
        en_block = rgg.render_readme_gov_graph(ctx_web, "en")
        fa_block = rgg.render_readme_gov_graph(ctx_web, "fa")
        ar_block = rgg.render_readme_gov_graph(ctx_web, "ar")
        gem_block = rgg.render_gemini_gov_graph(ctx_web)

        self.assertIn("GOV-STAGE-11", en_block)
        self.assertIn("staging", en_block)
        self.assertIn("\u200c", fa_block, "Persian governance graph must use ZWNJ half-space typography")
        self.assertIn("gid=1003", en_block)
        self.assertIn("gid=1804485187", fa_block)
        self.assertIn("gid=0", ar_block)
        self.assertIn("metarang_preflight.py --repos web-nextjs", gem_block)
        self.assertIn("governance-constitution.json", gem_block)

        # Idempotent injection preserving existing RTL wrapper & repo-specific docs
        existing_fa = '<div dir="rtl" lang="fa-IR">\n\n<!-- METARANG-DOC-REV: 2026-12-22T09:00:00Z | abc1234 -->\n\n# Repo Docs\n\nCustom text.\n\n</div>\n'
        first = rgg.inject_bounded_block(existing_fa, fa_block, rtl=True)
        second = rgg.inject_bounded_block(first, fa_block, rtl=True)
        self.assertEqual(first, second, "Bounded governance graph injection must be strictly idempotent")
        self.assertIn("Custom text.", first)
        self.assertIn("METARANG-DOC-REV: 2026-12-22T09:00:00Z | abc1234", first)
        self.assertTrue(first.rstrip().endswith("</div>"))
        self.assertNotIn("\r\n", first)

        # Verify all 7 languages render cleanly
        for lang in ("en", "fa", "ar", "ru", "zh", "tr", "ja"):
            rendered = rgg.render_readme_gov_graph(ctx_web, lang)
            self.assertIn("`Core_Algorithms_Registry`", rendered)

        # Smoke test check mode on a synthetic temp repo dir
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "README.md").write_text("# Hello\n", encoding="utf-8")
            (p / "GEMINI.md").write_text("# Gemini\n", encoding="utf-8")
            targets = rgg.discover_repo_doc_targets(p)
            self.assertEqual([t[1] for t in targets], ["en", "gemini"])


if __name__ == "__main__":
    unittest.main()
