import json
import pathlib
import re
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import rebuild_ledgers as rl  # noqa: E402


class TestSelfRemediationAndSecThFixes(unittest.TestCase):
    def test_self_remediated_75_percent_forgiveness_and_profile_badge(self):
        acc_doc = {
            "records": [
                {
                    "incident_id": "INC-2026-GITHUB-028",
                    "finding_id": "SEC-GH-01",
                    "task_uid": "MR-AUDIT-GITHUB-SEC-GH-01",
                    "repository": "WORLD-OF-METARANG/.github",
                    "severity": "CRITICAL",
                    "base_xp_penalty": -800.0,
                    "occurrence_in_category": 1,
                    "repeat_escalation_multiplier": 1.0,
                    "effective_xp_penalty": -800.0,
                    "self_remediation_forgiveness_pct": 75,
                    "self_remediated": False,
                    "responsible_author": {
                        "github_login": "@hosseinqadiri",
                        "citizen_id": "HM-2000001",
                    },
                }
            ]
        }
        disp_doc = {
            "dispatched": {
                "MR-FIX-GITHUB-SEC-GH-01": {
                    "task_uid": "MR-FIX-GITHUB-SEC-GH-01",
                    "finding_id": "SEC-GH-01",
                    "target_repo": ".github",
                }
            }
        }
        comp_doc = {
            "completions": [
                {
                    "task_uid": "MR-FIX-GITHUB-SEC-GH-01",
                    "target_repo": ".github",
                    "science_branch": "devops-cybersecurity",
                    "citizen_id": "HM-2000001",
                    "github": "hosseinqadiri",
                    "pr_url": "https://github.com/WORLD-OF-METARANG/.github/pull/10",
                    "merged_at": "2026-12-21T12:00:00Z",
                    "base_score": 800,
                    "q_exec": 1.15,
                    "final_score": 920.0,
                    "has_regression_test": True,
                    "ci_passed": True,
                }
            ]
        }

        res = rl.reconcile_accountability_remediations(comp_doc, acc_doc, dispatch_state_doc=disp_doc)
        self.assertTrue(res["changed"])
        self.assertEqual(res["self_remediated"], 1)
        self.assertEqual(res["peer_remediated"], 0)

        rec = acc_doc["records"][0]
        self.assertEqual(rec["remediation_status"], "SELF_REMEDIATED")
        self.assertTrue(rec["self_remediated"])
        self.assertEqual(rec["base_escalated_penalty_xp"], -800.0)
        self.assertEqual(rec["effective_penalty_xp"], -200.0)
        self.assertEqual(rec["forgiven_xp"], 600.0)

        # Idempotency check
        res2 = rl.reconcile_accountability_remediations(comp_doc, acc_doc, dispatch_state_doc=disp_doc)
        self.assertFalse(res2["changed"])
        self.assertEqual(rec["effective_penalty_xp"], -200.0)

        # Net XP & Master Sheet & Profile Badge verification
        dual = rl.compute_dual_ledger_stats(comp_doc, accountability_doc=acc_doc)
        st = dual["contrib_stats"]["HM-2000001"]
        self.assertEqual(st["live_xp"], 920.0)
        self.assertEqual(st["penalty_xp"], -200.0)
        self.assertEqual(st["total_xp"], 720.0)

        profile_md = rl.render_contributor_profile_markdown(st)
        self.assertIn("🛡️ Self-Remediated (75% Forgiven)", profile_md)

        sheet = rl.build_contributors_master_sheet_doc(dual["ranked"], "2026-12-21T12:00:00Z")
        self.assertEqual(sheet["rows"][0]["active_penalties_xp"], -200.0)
        self.assertEqual(sheet["rows"][0]["net_total_xp"], 720.0)

    def test_remediated_by_peer_preserves_original_author_penalty(self):
        acc_doc = {
            "records": [
                {
                    "incident_id": "INC-2026-WN-001",
                    "finding_id": "SEC-WN-01",
                    "pilot_repo": "web-nextjs",
                    "task_uid": "MR-WN-01-LOCK-INSPECTOR-AND-HMAC",
                    "repository": "WORLD-OF-METARANG/web-nextjs",
                    "severity": "CRITICAL",
                    "base_xp_penalty": -800.0,
                    "occurrence_in_category": 1,
                    "repeat_escalation_multiplier": 1.0,
                    "effective_xp_penalty": -800.0,
                    "self_remediation_forgiveness_pct": 75,
                    "self_remediated": False,
                    "responsible_author": {
                        "github_login": "@theAwmin",
                        "citizen_id": "HM-2000007",
                    },
                }
            ]
        }
        disp_doc = {
            "dispatched": {
                "MR-WN-01-LOCK-INSPECTOR": {
                    "task_uid": "MR-WN-01-LOCK-INSPECTOR",
                    "finding_id": "SEC-WN-01",
                    "target_repo": "web-nextjs",
                }
            }
        }
        comp_doc = {
            "completions": [
                {
                    "task_uid": "MR-WN-01-LOCK-INSPECTOR",
                    "target_repo": "web-nextjs",
                    "science_branch": "frontend-engineering",
                    "citizen_id": "HM-2000001",
                    "github": "hosseinqadiri",
                    "pr_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/260",
                    "merged_at": "2026-12-21T12:15:00Z",
                    "base_score": 800,
                    "q_exec": 1.1,
                    "final_score": 880.0,
                    "has_regression_test": True,
                    "ci_passed": True,
                }
            ]
        }

        res = rl.reconcile_accountability_remediations(comp_doc, acc_doc, dispatch_state_doc=disp_doc)
        self.assertTrue(res["changed"])
        self.assertEqual(res["self_remediated"], 0)
        self.assertEqual(res["peer_remediated"], 1)

        rec = acc_doc["records"][0]
        self.assertEqual(rec["remediation_status"], "REMEDIATED_BY_PEER")
        self.assertFalse(rec["self_remediated"])
        self.assertEqual(rec["effective_penalty_xp"], -800.0)
        self.assertEqual(rec["forgiven_xp"], 0.0)
        self.assertEqual(rec["remediated_by"], "@hosseinqadiri")

        dual = rl.compute_dual_ledger_stats(comp_doc, accountability_doc=acc_doc)
        self.assertEqual(dual["contrib_stats"]["HM-2000001"]["total_xp"], 880.0)
        self.assertEqual(dual["contrib_stats"]["HM-2000007"]["total_xp"], -800.0)

        profile_md = rl.render_contributor_profile_markdown(dual["contrib_stats"]["HM-2000007"])
        self.assertIn("Remediated by Peer (@hosseinqadiri)", profile_md)

    def test_sec_th_03_metarang_core_security_and_queue_invariants(self):
        wf = (REPO_ROOT / ".github" / "workflows" / "metarang-core.yml").read_text(encoding="utf-8")
        self.assertIn("reusable-security-gate.yml@v2", wf)
        self.assertIn("reusable-arbitration-gate.yml@v2", wf)
        self.assertIn("needs: [governance, security-gate]", wf)
        self.assertNotIn("${ secrets.", wf)

    def test_sec_th_05_dna_wrangler_and_workflow_dco_signoff(self):
        dna = json.loads((REPO_ROOT / "metarang.dna.json").read_text(encoding="utf-8"))
        self.assertTrue(dna["identity"]["has_agents_md"])
        self.assertGreaterEqual(len(dna["pre_merge_refactor_guards"]["atomic_lock_peers"]), 5)
        self.assertGreaterEqual(len(dna["pre_merge_refactor_guards"]["mandatory_verification_commands"]), 2)

        wrangler = (REPO_ROOT / "worker" / "wrangler.toml").read_text(encoding="utf-8")
        self.assertIn('crons = ["*/10 * * * *"]', wrangler)
        self.assertNotIn("every 30 minutes", wrangler)
        self.assertIn("10 minutes", wrangler)

        for wf_name in ("build-science-resume.yml", "sla-watchdog.yml"):
            text = (REPO_ROOT / ".github" / "workflows" / wf_name).read_text(encoding="utf-8")
            commits = re.findall(r"git commit[^\n]+", text)
            self.assertTrue(commits, f"Expected git commit in {wf_name}")
            for cmd in commits:
                self.assertIn(" -s ", f" {cmd} ", f"Missing DCO -s sign-off in {wf_name}: {cmd}")


if __name__ == "__main__":
    unittest.main()
