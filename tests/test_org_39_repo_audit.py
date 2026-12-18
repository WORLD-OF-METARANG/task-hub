import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import run_org_39_repo_audit as aud  # noqa: E402


class TestOrg39RepoAudit(unittest.TestCase):
    def test_committed_audit_report_covers_all_39_repositories(self):
        rep = aud.validate_committed_report()
        self.assertEqual(rep["total_repositories"], 39)
        self.assertEqual(rep["total_checks_executed"], 312)
        self.assertTrue(str(rep["audit_version"]).startswith("AUDIT-v"))
        for r in rep["repositories"]:
            self.assertGreaterEqual(r["stability_score_pct"], 0)
            self.assertLessEqual(r["stability_score_pct"], 100)
            self.assertEqual(set(r["scores"].keys()), set(aud.RUBRIC_WEIGHTS.keys()))

    def test_live_single_repo_audit_on_task_hub_checkout(self):
        res = aud.audit_single_repo_directory(
            {
                "repo_id": "REPO-001",
                "slug": "task-hub",
                "domain_category": "Task, Algorithms & Code Graph",
                "primary_stack": "Python/Cloudflare Workers",
                "governance_mode": "Master-Hub-Entry",
            },
            ROOT,
            [],
            {"abi_bundle_ready": True, "i18n_7lang_ready": True},
        )
        self.assertTrue(res["checked_out"])
        self.assertGreaterEqual(res["stability_score_pct"], 85)


if __name__ == "__main__":
    unittest.main()

    def test_eight_architectural_domain_clusters_and_worker_endpoint(self):
        rep = aud.validate_committed_report()
        self.assertEqual(rep["remediation_clusters_count"], 8)
        w_src = (ROOT / "worker" / "src" / "index.js").read_text(encoding="utf-8")
        self.assertIn('/api/audit/latest', w_src)
        gs_src = (ROOT / "scripts" / "google-sheets-oneway-discussions-sync.gs").read_text(encoding="utf-8")
        self.assertIn("youtube_status_url", gs_src)
        self.assertIn("metaverse_university_url", gs_src)
        self.assertIn("syncRepoReadmesMasterFromAudit", gs_src)

