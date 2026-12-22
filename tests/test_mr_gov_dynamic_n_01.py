import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import mfl_parallel_engine  # noqa: E402
import rebuild_ledgers  # noqa: E402
import sync_master_sheets_ledgers  # noqa: E402


class TestMrGovDynamicN01(unittest.TestCase):
    def test_idea_rfc_issue_template_and_approval_gate(self):
        fp = ROOT / ".github" / "ISSUE_TEMPLATE" / "07-new-repo-idea-rfc.yml"
        self.assertTrue(fp.is_file(), "Missing 07-new-repo-idea-rfc.yml")
        txt = fp.read_text(encoding="utf-8")
        for token in (
            "[IDEA-RFC]",
            "proposed_repo_slug",
            "science_branch",
            "AGPL-3.0-only",
            "PUBLIC",
            "PRIVATE",
            "mfl_iot_device_tiers",
            "blast_radius_peers",
            "status:repo-approved",
            "@hosseinqadiri",
        ):
            self.assertIn(token, txt)

    def test_control_plane_weights_and_seven_governance_metrics(self):
        weights = sync_master_sheets_ledgers.CONTROL_PLANE_WEIGHTS
        self.assertEqual(len(weights), 10)
        self.assertAlmostEqual(sum(weights.values()), 100.0, places=4)
        self.assertEqual(weights["task-hub"], 22.0)
        self.assertEqual(weights["ci-actions"], 14.0)
        self.assertEqual(weights["audit-engine"], 12.0)
        self.assertEqual(weights[".github"], 4.0)

        summary = json.loads((ROOT / "ledger" / "audit-summary-latest.json").read_text(encoding="utf-8"))
        gm = summary.get("governance_metrics", {}).get("metrics", {})
        for key in ("GPI", "CDR", "AOR", "TTFG", "BRI", "CCR", "DCR"):
            self.assertIn(key, gm)
            self.assertGreater(float(gm[key]["value"]), 0.0)

        compiler_txt = (ROOT / "scripts" / "compile_sheets_manifest.py").read_text(encoding="utf-8")
        core_tabs_txt = (ROOT / "scripts" / "sheets_compiler" / "core_tabs.py").read_text(encoding="utf-8")
        self.assertIn("org-repo-audit-report.json", compiler_txt)
        self.assertIn("governance_metrics_flat", core_tabs_txt)

    def test_uncapped_senior_xp_tiers_above_10k(self):
        self.assertEqual(rebuild_ledgers.resolve_tier_badge(15000)[1], "L4_Grand_Architect")
        self.assertEqual(rebuild_ledgers.resolve_tier_badge(35000)[1], "L5_Distinguished_Architect")
        self.assertEqual(rebuild_ledgers.resolve_tier_badge(85000)[1], "L6_Principal_Fellow")
        self.assertEqual(rebuild_ledgers.resolve_tier_badge(175000)[1], "L7_Sovereign_Multiverse_Architect")
        prog = rebuild_ledgers.resolve_level_progress(175000)
        self.assertEqual(prog["xp_to_next_level"], 0.0)
        self.assertEqual(prog["progress_ratio"], 1.0)

    def test_parallel_telemetry_and_40_repo_ledgers(self):
        reg = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        n_active = len(reg["repositories"])

        tel = json.loads((ROOT / "ledger" / "parallel-telemetry-repos.json").read_text(encoding="utf-8"))
        self.assertEqual(tel["active_repositories_n"], n_active)
        self.assertGreater(tel["wall_clock_parallel_sec"], 0)
        self.assertTrue(tel["beats_inverse_target"])
        self.assertAlmostEqual(sum(c["tech_weight_wk_pct"] for c in tel["technology_clusters"]), 100.0, places=1)
        self.assertEqual(sum(c["repo_count_nk"] for c in tel["technology_clusters"]), n_active)
        self.assertEqual(tel["projection_n500"]["target_n"], 500)

        hist = json.loads((ROOT / "ledger" / "historical-deliveries.json").read_text(encoding="utf-8"))
        self.assertEqual(hist["total_repositories_indexed"], n_active)
        self.assertEqual(len(hist["repositories_indexed"]), n_active)

        manifest = json.loads((ROOT / "ledger" / "org-forensic-issues-manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["governance_hold"])
        self.assertEqual(manifest["total_repositories"], n_active)
        self.assertGreaterEqual(manifest["total_issues"], 180)

        # Ensure mfl_parallel_engine excludes bot accounts
        self.assertTrue(mfl_parallel_engine.is_bot_actor("cursoragent"))
        self.assertTrue(mfl_parallel_engine.is_bot_actor("dependabot[bot]"))
        self.assertFalse(mfl_parallel_engine.is_bot_actor("hosseinqadiri"))


if __name__ == "__main__":
    unittest.main()
