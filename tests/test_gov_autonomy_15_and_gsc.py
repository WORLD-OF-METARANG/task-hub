import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import gsc_service_account_intake as gsc  # noqa: E402


class TestGovAutonomy15AndGsc(unittest.TestCase):
    def test_bot_1001_schema_and_treasury_and_profile_exist(self):
        bot = json.loads((REPO_ROOT / "schema" / "bots" / "BOT-1001.json").read_text(encoding="utf-8"))
        self.assertEqual(bot["agent_id"], "BOT-1001")
        self.assertEqual(bot["github_login"], "metarang-bot-1001[bot]")
        self.assertEqual(bot["app_id"], 6357994)
        self.assertEqual(bot["bot_user_id"], 372631589)
        self.assertEqual(bot["xp_split"]["bot_pct"], 64)
        self.assertEqual(bot["xp_split"]["human_supervisor_pct"], 36)
        self.assertEqual(bot["status"], "ACTIVE_A1_STAGE")
        self.assertTrue((REPO_ROOT / "contributors" / "profiles" / "BOT-1001.md").is_file())
        self.assertTrue((REPO_ROOT / "ledger" / "bot-autonomy-treasury.json").is_file())

    def test_repo_registry_stage_urls_and_flags(self):
        reg = json.loads((REPO_ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        by_name = {r["name"]: r for r in reg["repositories"]}
        self.assertEqual(by_name["web-nextjs"]["stage_url"], "https://dev-nextjs.metarang.com")
        self.assertEqual(by_name["core-microservices"]["stage_url"], "https://dev-api.metarang.com")
        self.assertTrue(by_name["geo-maps"]["has_staging_branch"])
        self.assertFalse(by_name["geo-maps"]["dokploy_stage_enabled"])
        self.assertFalse(by_name["ai-mcp-server"]["auto_stage_a1_allowed"])

    def test_gsc_script_loc_and_route_dedup(self):
        lines = (REPO_ROOT / "scripts" / "gsc_service_account_intake.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 140)
        self.assertEqual(gsc.normalize_route_pattern("https://metarang.com/fa/news/12345"), "/fa/news/:id")
        wrapped = gsc.wrap_untrusted_url("https://metarang.com/fa/news/12345")
        self.assertTrue(wrapped.startswith("<untrusted_telemetry_url>"))
        self.assertTrue(wrapped.endswith("</untrusted_telemetry_url>"))
        clusters = gsc.deduplicate_clusters([
            "https://metarang.com/fa/news/100",
            "https://metarang.com/fa/news/200",
        ])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["sample_count"], 2)


    def test_post_batch_issue_rca_idempotent(self):
        bp = REPO_ROOT / "ledger" / "bot1001-rca-blueprints.json"
        self.assertTrue(bp.is_file())
        calls = []
        def fake_req(url, tok, method="GET", payload=None):
            calls.append((method, url))
            if method == "GET":
                return [{"id": 91, "html_url": "https://github.com/x", "body": "<!-- METARANG-BOT1001-RCA:BUG-TH-FBT-ROWREF-01 -->"}] if "issues/231/" in url else []
            return {"id": 99, "html_url": "https://github.com/y"}
        res = gsc.post_batch_issue_rca(bp, token="test-tok", req_fn=fake_req)
        self.assertTrue(res["ok"])
        exp_n = len(json.loads(bp.read_text(encoding="utf-8"))["blueprints"])
        self.assertEqual((res["total"], res["skipped_count"], res["posted_count"]), (exp_n, 1, exp_n - 1))

if __name__ == "__main__":
    unittest.main()
