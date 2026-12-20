import hashlib
import hmac
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import rebuild_ledgers  # noqa: E402


class TestRebuildLedgersXpNotify(unittest.TestCase):
    def test_repo_registry_audit_engine_metadata_parity(self):
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        audit_repo = next((r for r in reg["repositories"] if r.get("name") == "audit-engine"), None)
        self.assertIsNotNone(audit_repo)
        self.assertEqual(audit_repo["url"], "https://github.com/WORLD-OF-METARANG/audit-engine")
        self.assertEqual(audit_repo["ci_profile"], "python")

    def test_resume_url_matches_profile_path_and_guest_fallback(self):
        self.assertEqual(
            rebuild_ledgers.build_resume_url("HM-2000001"),
            "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/HM-2000001.md",
        )
        self.assertEqual(
            rebuild_ledgers.build_resume_url("HM-PENDING"),
            "https://github.com/WORLD-OF-METARANG/task-hub#readme",
        )
        self.assertEqual(
            rebuild_ledgers.build_resume_url("HM-0000000"),
            "https://github.com/WORLD-OF-METARANG/task-hub#readme",
        )
        self.assertTrue((ROOT / "contributors/profiles/HM-2000001.md").exists())

    def test_xp_award_payload_builder_and_hmac_signature(self):
        contrib_stats = {
            "HM-2000001": {
                "citizen_id": "HM-2000001",
                "github": "hosseinqadiri",
                "total_xp": 7450.5,
                "kpi_scores": [98.0, 99.0],
                "branches": {"devops-cybersecurity": 4200.5, "frontend-engineering": 3250.0},
                "completed": [{"task_uid": "T1"}, {"task_uid": "MR-XP-BALE-NOTIFY-01"}],
            },
            "HM-2000002": {
                "citizen_id": "HM-2000002",
                "github": "peerdev",
                "total_xp": 1500.0,
                "kpi_scores": [90.0],
                "branches": {"frontend-engineering": 1500.0},
                "completed": [{"task_uid": "T2"}],
            },
        }
        ranked = [contrib_stats["HM-2000001"], contrib_stats["HM-2000002"]]
        branch_titles = {
            "devops-cybersecurity": {
                "fa": "امنیت سایبری، گیت خودکار CI/CD و زیرساخت ابری",
                "en": "Cybersecurity, Automated CI/CD Gates & Cloud Infrastructure",
            }
        }
        completion = {
            "task_uid": "MR-XP-BALE-NOTIFY-01",
            "target_repo": "github-bale-router",
            "science_branch": "devops-cybersecurity",
            "citizen_id": "HM-2000001",
            "github": "hosseinqadiri",
            "pr_url": "https://github.com/WORLD-OF-METARANG/github-bale-router/pull/16",
            "base_score": 1000,
            "gamma_multiplier": 1.25,
            "q_exec": 1.24,
            "final_score": 1240.0,
            "reliability_100": 98.5,
            "review_rounds": 0,
        }

        payload = rebuild_ledgers.build_xp_award_payload_for_completion(
            completion, contrib_stats, ranked, branch_titles
        )
        self.assertEqual(payload["delivery_id"], "github-bale-router:pr-16:MR-XP-BALE-NOTIFY-01")
        self.assertEqual(payload["delivered_tasks_count"], 2)
        self.assertIsInstance(payload["delivered_tasks_count"], int)
        self.assertEqual(payload["leaderboard_rank"], 1)
        self.assertEqual(payload["total_contributors"], 2)
        self.assertEqual(payload["tier_slug"], "L3_Principal")
        self.assertEqual(payload["xp_to_next_level"], 2549.5)
        self.assertEqual(
            payload["resume_url"],
            "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/HM-2000001.md",
        )

        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ts_str, sig_header = rebuild_ledgers.sign_xp_award_payload(raw, "unit-test-hmac-secret", timestamp=1797750000)
        self.assertEqual(ts_str, "1797750000")
        expected_hex = hmac.new(
            b"unit-test-hmac-secret", b"1797750000." + raw, hashlib.sha256
        ).hexdigest()
        self.assertEqual(sig_header, f"sha256={expected_hex}")


if __name__ == "__main__":
    unittest.main()
