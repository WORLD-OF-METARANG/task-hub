"""Unit & Security Tests for 13-Tier Had-e-Tasar Crawler, 24h DAO Prompt Engine & Cloud Logging Fix (<= 122 LOC)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import dao_prompt_discussions as dpd  # noqa: E402
from sheets_compiler import apps_script_client as asc  # noqa: E402
from sheets_compiler import citizen_impact_crawler as cic  # noqa: E402
from sheets_compiler.dao_prompt_votes_tab import build_dao_prompt_votes_rows  # noqa: E402


class TestDaoPromptVotingAndImpact(unittest.TestCase):
    def test_part1_stage_paths_and_cloud_logging_gcp_project_id_header(self):
        wf = (HUB_ROOT / ".github/workflows/build-science-resume.yml").read_text(encoding="utf-8")
        for req_path in (
            "ledger/live_governance_signals.json", "ledger/apps_script_health.json", "ledger/wave_execution_state.json",
            "ledger/inquiry_questions_bank.json", "ledger/citizen_impact_cache.json", "ledger/dao_prompt_votes.json",
        ):
            self.assertIn(req_path, wf)
        cfg = asc.parse_apps_script_oauth(json.dumps({"client_id": "cid", "client_secret": "csec", "refresh_token": "rtok", "gcp_project_id": "demo-proj-01"}))
        self.assertEqual(cfg["project_id"], "demo-proj-01")
        captured: dict[str, str] = {}
        def fake_google(host, method, path, headers, body=None, timeout=25):
            captured.update(headers)
            return 200, {"entries": []}
        with mock.patch.object(asc, "google_https_json", side_effect=fake_google):
            st, inc = asc.fetch_gas_error_incidents("demo-proj-01", "fake-oauth-tok")
        self.assertEqual(st, "OK")
        self.assertEqual(inc, [])
        self.assertEqual(captured.get("X-Goog-User-Project"), "demo-proj-01")

    def test_13_tier_table_mysql_id_clamp_progressive_burn_and_anti_spoofing(self):
        expected_caps = {0: 1, 1: 1, 2: 3, 3: 8, 4: 18, 5: 36, 6: 76, 7: 166, 8: 366, 9: 796, 10: 1696, 11: 3696, 12: 7896, 13: 16369}
        self.assertEqual({k: v[2] for k, v in cic.GOVERNANCE_TIERS.items()}, expected_caps)
        no_burn = cic.compute_progressive_vote_impact(16369, voter_level=13, target_level=13)
        self.assertEqual(no_burn, {"effective_vote": 16369.0, "burned_amount": 0.0})
        burned = cic.compute_progressive_vote_impact(16369, voter_level=13, target_level=4)
        self.assertLess(burned["effective_vote"], 300.0)
        self.assertGreater(burned["burned_amount"], 12000.0)
        # REV-03: MySQL AUTO_INCREMENT current_level.id > 13 must never raise KeyError and must clamp [1, 13]
        parsed = cic.parse_citizen_api_payload({"data": {"score": 19500, "current_level": {"id": 412, "slug": "inspector"}, "achieved_levels": [1, 2, 3, 4, 5]}})
        self.assertEqual((parsed["level"], parsed["role"], parsed["had_e_tasar_capacity"], parsed["developer_plus"]), (5, "Inspector", 36, True))
        clamped = cic.parse_citizen_api_payload({"data": {"score": 99999999, "current_level": {"id": 999}, "achieved_levels": list(range(30))}})
        self.assertEqual((clamped["level"], clamped["had_e_tasar_capacity"]), (13, 16369))

        contrib = {"contributors": [
            {"github_login": "alice_dev", "citizen_id": "HM-3000001", "is_unclaimed": False, "tier_slug": "L1_Developer"},
            {"github_login": "bob_arch", "citizen_id": "HM-3000002", "is_unclaimed": False, "tier_slug": "L7_Architect"},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            t_hub = Path(tmp)
            auto = cic.resolve_voter_impact("alice_dev", "", hub_root=t_hub, spent_budget=6, contributors_doc=contrib, http_get_fn=lambda h, p: (200, {"data": {"score": 9000}}))
            self.assertEqual((auto["citizen_id"], auto["level"], auto["effective_units"], auto["developer_plus"]), ("HM-3000001", 4, 12, True))
            spoof = cic.resolve_voter_impact("mallory_gh", "HM-3000002", hub_root=t_hub, contributors_doc=contrib, allow_network=False)
            self.assertEqual((spoof["status"], spoof["effective_units"]), ("SPOOF_REJECTED", 0))
            guest = cic.resolve_voter_impact("random_guest", "", hub_root=t_hub, contributors_doc=contrib, allow_network=False)
            self.assertEqual((guest["status"], guest["level"], guest["effective_units"], guest["developer_plus"]), ("GUEST_1_UNIT", 0, 1, False))

    def test_dao_discussion_idempotent_publish_text_override_and_dev_plus_veto(self):
        contrib = {"contributors": [
            {"github_login": "dev_vetoer", "citizen_id": "HM-4000001", "is_unclaimed": False, "tier_slug": "L1_Developer"},
            {"github_login": "cit_supporter", "citizen_id": "HM-4000002", "is_unclaimed": False, "tier_slug": "L0_Citizen"},
        ]}
        disc = {
            "id": "D_kwDO1", "number": 7, "url": "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/7",
            "createdAt": "2026-12-27T00:00:00Z", "author": {"login": "world-of-metarang-governance-app[bot]"},
            "reactions": {"nodes": [
                {"content": "THUMBS_UP", "createdAt": "2026-12-27T01:00:00Z", "user": {"login": "dev_vetoer"}},
                {"content": "THUMBS_UP", "createdAt": "2026-12-27T01:05:00Z", "user": {"login": "guest_one"}},
            ]},
            "comments": {"nodes": [
                {"body": "/veto regressions risk", "createdAt": "2026-12-27T02:00:00Z", "author": {"login": "dev_vetoer"}, "replies": {"nodes": []}},
                {"body": "/approve", "createdAt": "2026-12-27T02:10:00Z", "author": {"login": "cit_supporter"}, "replies": {"nodes": [
                    {"body": "/approve Citizen-ID: HM-4000001", "createdAt": "2026-12-27T02:15:00Z", "author": {"login": "spoof_attacker"}}
                ]}},
            ]},
        }
        def fake_api(_host, path):
            return (200, {"data": {"score": 8500}}) if path.endswith("hm-4000001") else (200, {"data": {"score": 500}})
        with tempfile.TemporaryDirectory() as tmp:
            rec = dpd.tally_discussion_votes("WAVE-01", disc, "a" * 64, Path(tmp), now_dt=datetime(2026, 12, 27, 6, 0, tzinfo=timezone.utc), contributors_doc=contrib, http_get_fn=fake_api)
        self.assertEqual(rec["verdict"], "BLOCKED_BY_DAO_IMPACT")
        self.assertEqual(rec["developer_plus_net_units"], -18)
        self.assertEqual(rec["total_net_units"], -16)
        self.assertEqual(dpd.compute_dao_prompt_verdict(18, 18, False), "APPROVED_FAST_TRACK")
        self.assertEqual(dpd.compute_dao_prompt_verdict(18, 18, True), "FINAL_DAO_APPROVED")
        genesis_rows = build_dao_prompt_votes_rows({"prompts": {}}, {"waves": [{"wave_id": "WAVE-01"}]}, "2026-12-27T00:00:00Z")
        self.assertEqual((genesis_rows[0][0], genesis_rows[0][10], genesis_rows[0][11]), ("GENESIS-WAVE-01", "AWAITING_VOTES", 0))


if __name__ == "__main__":
    unittest.main()
