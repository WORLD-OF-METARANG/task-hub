import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rebuild_ledgers as rl  # noqa: E402


class TestPath1Step4bXpKpiRecalibration(unittest.TestCase):
    def test_option_a_multi_repo_xp_cap_formula_and_idempotency(self):
        doc = {
            "completions": [
                {
                    "task_uid": "MR-TEST-SWEEP-41",
                    "citizen_id": "HM-2000001",
                    "github": "hosseinqadiri",
                    "target_repo": f"repo-{i}",
                    "base_score": 1500,
                    "q_exec": 1.25,
                    "gamma_sla": 1.0,
                    "final_score": 1875.0,
                }
                for i in range(41)
            ]
        }
        tasks_doc = {"tasks": [{"task_uid": "MR-TEST-SWEEP-41", "base_score": 1500}]}
        res = rl.recalibrate_multi_repo_completions(doc, tasks_doc)
        self.assertTrue(res["changed"])
        self.assertEqual(res["groups_recalibrated"], 1)
        # 1500 * 1.25 * 1.0 * min(2.0, 1.0 + 0.05 * 40) = 1500 * 1.25 * 2.0 = 3750.0
        self.assertAlmostEqual(res["total_new_xp"], 3750.0, places=1)
        actual_sum = round(sum(float(c["final_score"]) for c in doc["completions"]), 1)
        self.assertAlmostEqual(actual_sum, 3750.0, places=1)
        for c in doc["completions"]:
            self.assertEqual(c["multi_repo_count"], 41)
            self.assertAlmostEqual(c["multi_repo_multiplier"], 2.0, places=4)
            self.assertAlmostEqual(c["task_total_xp"], 3750.0, places=1)

        # Second run must be strictly idempotent
        res2 = rl.recalibrate_multi_repo_completions(doc, tasks_doc)
        self.assertFalse(res2["changed"])

    def test_option_b_hist_kpi_and_zero_misleading_zero_kpi_globally(self):
        cxp = json.loads((ROOT / "ledger" / "contributors-xp.json").read_text(encoding="utf-8"))
        self.assertEqual(cxp["total_contributors"], 26)
        for c in cxp["contributors"]:
            self.assertIn(c["kpi_type"], ("AI-KPI", "Hist-KPI"))
            self.assertGreaterEqual(float(c["kpi_score_100"]), 35.0)
            self.assertLessEqual(float(c["kpi_score_100"]), 100.0)
            if c["live_tasks_count"] > 0:
                self.assertEqual(c["kpi_type"], "AI-KPI")
                self.assertLessEqual(c["live_tasks_count"], c["live_prs_count"])
            else:
                self.assertEqual(c["kpi_type"], "Hist-KPI")

        # Verify HM-2000001 live tasks are counted by unique Task-UID (< total PRs) and capped
        hm1 = next(c for c in cxp["contributors"] if c["citizen_id"] == "HM-2000001")
        self.assertLess(hm1["live_tasks_count"], hm1["live_prs_count"])
        self.assertLessEqual(hm1["live_xp"], hm1["live_tasks_count"] * 3750.0)

        # Ensure zero `KPI: 0.0/100` in README, 6 i18n READMEs, LEADERBOARD.md, and all profiles
        targets = [
            ROOT / "README.md",
            ROOT / "contributors" / "LEADERBOARD.md",
            *sorted((ROOT / "docs" / "i18n").glob("README.*.md")),
            *sorted((ROOT / "contributors" / "profiles").glob("*.md")),
        ]
        bad_re = re.compile(r"KPI:(?:\s*<strong>)?\s*0\.0/100")
        for fp in targets:
            txt = fp.read_text(encoding="utf-8")
            self.assertIsNone(bad_re.search(txt), f"Misleading 0.0/100 KPI found in {fp}")

    def test_clean_unclaimed_identity_headers_and_roster_verification(self):
        roster = rl.load_citizen_roster_map(str(ROOT / "schema" / "citizen-roster.json"))
        self.assertEqual(
            rl.resolve_unclaimed_identity_label("abbasajorlou1371", roster),
            "🆔 Roster Verified · Pending Claim",
        )
        self.assertEqual(
            rl.resolve_unclaimed_identity_label("m6hdix", roster),
            "🆔 Roster Verified · Pending Claim",
        )
        self.assertEqual(
            rl.resolve_unclaimed_identity_label("ParsaAbolhasani", roster),
            "🆔 Internal Team · Pending HM",
        )
        self.assertEqual(
            rl.resolve_unclaimed_identity_label("loveumom", roster),
            "🆔 Open-Source Contributor",
        )
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Roster Verified · Pending Claim", readme)
        self.assertIn("Open-Source Contributor", readme)
        self.assertNotIn("Unclaimed (@abbasajorlou1371)", readme)
        # Unclaimed profile filenames MUST remain intact
        self.assertTrue((ROOT / "contributors" / "profiles" / "abbasajorlou1371.md").is_file())
        self.assertTrue((ROOT / "contributors" / "profiles" / "m6hdix.md").is_file())


if __name__ == "__main__":
    unittest.main()
