"""Comprehensive regression tests for GOV-RCA-12 Comment-to-Milestone Engine & Citizen Roster."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from rca_engine import MAX_ESCALATIONS_PER_RUN, ORG_NAME  # noqa: E402
from rca_engine.cross_repo_correlator import (  # noqa: E402
    classify_code_scanning_alert,
    correlate_rca_blueprint,
)
from rca_engine.milestone_scheduler import (  # noqa: E402
    load_triage_ledger,
    save_triage_ledger,
    schedule_rca_escalation,
)
from rca_engine.recurrence_detector import evaluate_escalation_candidates  # noqa: E402
from rca_engine.signal_collector import (  # noqa: E402
    compute_rca_id,
    is_bot_dispatched_issue,
    load_citizen_roster,
    resolve_reporter_profile,
    verify_citizen_id_claim,
)

NOW_UTC = datetime(2026, 12, 22, 6, 45, 0, tzinfo=timezone.utc)


class TestGovRca12CommentToMilestoneEngine(unittest.TestCase):
    def test_privacy_safe_citizen_roster_schema_no_pii_and_unclaimed_profiles_preserved(self):
        schema = json.loads((HUB_ROOT / "schema" / "citizen-roster.schema.json").read_text(encoding="utf-8"))
        roster_doc = json.loads((HUB_ROOT / "schema" / "citizen-roster.json").read_text(encoding="utf-8"))

        for req_key in schema["required"]:
            self.assertIn(req_key, roster_doc)
        self.assertEqual(roster_doc["privacy_policy"], "ZERO_PII_NO_WALLET_NO_PHONE_NO_EMAIL_NO_FINANCIAL_DATA")

        raw_text = json.dumps(roster_doc)
        self.assertIsNone(re.search(r"0x[a-fA-F0-9]{40}", raw_text), "Wallet addresses strictly forbidden")
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw_text), "Emails strictly forbidden")
        self.assertIsNone(re.search(r"\+?98\d{9,10}|09\d{9}", raw_text), "Phone numbers strictly forbidden")

        roster = load_citizen_roster()
        self.assertGreaterEqual(len(roster), 18)

        m6hdix = resolve_reporter_profile("m6hdix", roster)
        self.assertEqual(m6hdix["citizen_id"], "HM-2000008")
        self.assertEqual(m6hdix["claim_status"], "verified_pending_self_claim")

        parsa = resolve_reporter_profile("ParsaAbolhasani", roster)
        self.assertIsNone(parsa["citizen_id"])
        self.assertEqual(parsa["claim_status"], "VERIFIED_INTERNAL_PENDING_HM")

        inspector = resolve_reporter_profile("alizadeh1999", roster)
        self.assertEqual(inspector["citizen_id"], "HM-2000003")
        self.assertEqual(inspector["reporter_priority"], "verified-inspector")
        self.assertTrue(inspector["is_verified_inspector"])
        self.assertEqual(inspector["claim_status"], "verified_pending_self_claim")

        # Anti-spoof verification (case-folded Citizen-ID)
        ok_owner, reason_owner = verify_citizen_id_claim("alizadeh1999", "hm-2000003", roster)
        self.assertTrue(ok_owner, reason_owner)
        ok_spoof, reason_spoof = verify_citizen_id_claim("attacker99", "HM-2000003", roster)
        self.assertFalse(ok_spoof)
        self.assertIn("SPOOF_BLOCKED", reason_spoof)

        # Unclaimed profile filenames MUST NOT be renamed until self-claimed via PR
        self.assertTrue((HUB_ROOT / "contributors" / "profiles" / "alizadeh1999.md").is_file())
        self.assertFalse((HUB_ROOT / "contributors" / "profiles" / "HM-2000003.md").exists())
        self.assertTrue((HUB_ROOT / "contributors" / "profiles" / "HM-2000001.md").is_file())
        self.assertTrue((HUB_ROOT / "contributors" / "profiles" / "HM-2000007.md").is_file())

    def test_cross_repo_recurrence_sso_core_49_to_web_nextjs_224_and_174_bot_issue_shield(self):
        roster = load_citizen_roster()
        closed_sso_49 = {
            "repo": "sso-core",
            "number": 49,
            "database_id": 10049,
            "title": "عدم لاگین",
            "body": "وقتی روی دکمه ورود کلیک میکنم علامت لودر میاد اما لاگین نمیشه و به بخش تونل زمان نمیره https://metarang.com/fa/admin",
            "state": "CLOSED",
            "url": "https://github.com/WORLD-OF-METARANG/sso-core/issues/49",
            "author": "alizadeh1999",
            "created_at": "2026-12-07T18:38:06Z",
            "updated_at": "2026-12-08T05:54:18Z",
            "labels": ["bug", "legacy:archived"],
            "comments": [],
        }
        open_wn_224 = {
            "repo": "web-nextjs",
            "number": 224,
            "database_id": 20224,
            "title": "عدم لاگین در پنل اخبار و مقالات",
            "body": "وقتی روی دکمه لاگین کلیک میشود لودر نمایش داده میشود ولی به صفحه تونل زمان ارجاع داده نمیشود https://metarang.com/fa/news/admin",
            "state": "OPEN",
            "url": "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/224",
            "author": "alizadeh1999",
            "created_at": "2026-12-14T09:44:49Z",
            "updated_at": "2026-12-20T12:19:08Z",
            "labels": ["bug", "domain:nextjs"],
            "comments": [{"author": "alizadeh1999", "body": "لطفا این رو برطرف کیند", "created_at": "2026-12-20T12:19:08Z"}],
            "reporter_profile": resolve_reporter_profile("alizadeh1999", roster),
            "rca_id": compute_rca_id(ORG_NAME, "web-nextjs", 224),
            "existing_rca_markers": [],
            "bot_dispatched": False,
        }
        open_wn_223 = {
            "repo": "web-nextjs",
            "number": 223,
            "database_id": 20223,
            "title": "عدم بروزرسانی تصویر رویداد",
            "body": "در پنل ادمین مجدد تصویر یک رویداد تغییر بکند در سایت تصویر آپدیت نمیشود https://metarang.com/fa/calendar/791",
            "state": "OPEN",
            "url": "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/223",
            "author": "alizadeh1999",
            "created_at": "2026-12-08T18:14:14Z",
            "updated_at": "2026-12-14T09:40:45Z",
            "labels": [],
            "comments": [{"author": "alizadeh1999", "body": "لطفا پیگیری شود", "created_at": "2026-12-14T09:40:45Z"}],
            "reporter_profile": resolve_reporter_profile("alizadeh1999", roster),
            "rca_id": compute_rca_id(ORG_NAME, "web-nextjs", 223),
            "existing_rca_markers": [],
            "bot_dispatched": False,
        }
        open_shop_19 = {
            "repo": "shop-3d-web",
            "number": 19,
            "database_id": 30019,
            "title": "عدم ایجاد دسه بندی جدید",
            "body": "در هنگام ایجاد دسته بندی جدید با ارور مواجه میشم",
            "state": "OPEN",
            "url": "https://github.com/WORLD-OF-METARANG/shop-3d-web/issues/19",
            "author": "alizadeh1999",
            "created_at": "2026-12-16T13:12:29Z",
            "updated_at": "2026-12-16T13:12:29Z",
            "labels": ["bug"],
            "comments": [],
            "reporter_profile": resolve_reporter_profile("alizadeh1999", roster),
            "rca_id": compute_rca_id(ORG_NAME, "shop-3d-web", 19),
            "existing_rca_markers": [],
            "bot_dispatched": False,
        }

        # Synthesize 174 bot-dispatched forensic issues to verify RCA-INV-05 storm suppression
        bot_storm = []
        for i in range(1, 175):
            prefix = ("[SEC-CORE-01]", "[ARCH-TOP-02]", "[MR-FIX-WEB-03]")[i % 3]
            iss = {
                "repo": "core-microservices",
                "number": 500 + i,
                "database_id": 50000 + i,
                "title": f"{prefix} Automated forensic audit item #{i}",
                "body": "Dispatched by audit-engine",
                "state": "OPEN",
                "url": f"https://github.com/WORLD-OF-METARANG/core-microservices/issues/{500 + i}",
                "author": "hosseinqadiri",
                "created_at": "2026-12-10T00:00:00Z",
                "updated_at": "2026-12-10T00:00:00Z",
                "labels": ["bug", "stage:dispatched"],
                "comments": [],
                "reporter_profile": resolve_reporter_profile("hosseinqadiri", roster),
                "rca_id": compute_rca_id(ORG_NAME, "core-microservices", 500 + i),
                "existing_rca_markers": [],
            }
            iss["bot_dispatched"] = is_bot_dispatched_issue(iss)
            self.assertTrue(iss["bot_dispatched"])
            bot_storm.append(iss)

        candidates = evaluate_escalation_candidates(
            [open_shop_19, open_wn_223, open_wn_224] + bot_storm,
            [closed_sso_49],
            now_utc=NOW_UTC,
            max_escalations=MAX_ESCALATIONS_PER_RUN,
        )
        self.assertEqual(len(candidates), 3)
        self.assertEqual([f"{c['issue']['repo']}#{c['issue']['number']}" for c in candidates], [
            "web-nextjs#224",
            "web-nextjs#223",
            "shop-3d-web#19",
        ])

        top = candidates[0]
        self.assertEqual(top["severity"], "P0")
        self.assertEqual(top["sla_hours"], 24)
        self.assertIn("WORLD-OF-METARANG/sso-core#49", top["supersedes"])
        self.assertIn("CROSS_REPO_RECURRENCE", top["triggers"])
        self.assertIn("HUMAN_FOLLOWUP_PING", top["triggers"])

        # Verify a human follow-up ping on a bot-dispatched issue DOES unblock escalation
        pinged_bot = dict(bot_storm[0])
        pinged_bot["comments"] = [{"author": "alizadeh1999", "body": "still broken, please fix!", "created_at": "2026-12-21T10:00:00Z"}]
        unblocked = evaluate_escalation_candidates([pinged_bot], [], now_utc=NOW_UTC, max_escalations=3)
        self.assertEqual(len(unblocked), 1)

    def test_cross_repo_correlator_blueprint_and_code_scanning_classification(self):
        roster = load_citizen_roster()
        cand = {
            "issue": {
                "repo": "web-nextjs",
                "number": 224,
                "database_id": 20224,
                "title": "عدم لاگین در پنل اخبار و مقالات",
                "body": "تونل زمان https://metarang.com/fa/news/admin",
                "url": "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/224",
                "author": "alizadeh1999",
                "reporter_profile": resolve_reporter_profile("alizadeh1999", roster),
            },
            "rca_id": compute_rca_id(ORG_NAME, "web-nextjs", 224),
            "triggers": ["CROSS_REPO_RECURRENCE", "HUMAN_FOLLOWUP_PING"],
            "recurrences": [{"repo": "sso-core", "number": 49, "ref": "WORLD-OF-METARANG/sso-core#49"}],
            "supersedes": ["WORLD-OF-METARANG/sso-core#49"],
            "symptom_clusters": ["auth_login_tunnel"],
            "severity": "P0",
            "sla_hours": 24,
        }
        bp = correlate_rca_blueprint(cand, allow_network=False)
        self.assertEqual(bp["task_uid"], "MR-RCA-WEB-NEXTJS-224")
        self.assertEqual(bp["execution_order_upstream_first"][0], "core-microservices")
        self.assertIn("sso-core", bp["execution_order_upstream_first"])
        self.assertIn("web-nextjs", bp["execution_order_upstream_first"])
        self.assertFalse(bp["boundary_decision"]["new_repo_idea_rfc_needed"])
        self.assertEqual(len(bp["stage_first_plan"]), 3)
        self.assertIn("web-nextjs", bp["dokploy_stage_enabled_repos"])

        # Verify core-microservices alerts #107..#110 forensic classification
        a108 = classify_code_scanning_alert({
            "number": 108,
            "state": "open",
            "rule": {"id": "_ci_actions.configs.metarang-auth-redirect-exact"},
            "most_recent_instance": {"location": {"path": "services/auth-service/internal/service/oauth_redirect.go", "start_line": 18}},
        }, "core-microservices")
        self.assertEqual(a108["verdict"], "GENUINE_ROOT_CAUSE_AUTH_REDIRECT_EXACT")

        a107 = classify_code_scanning_alert({
            "number": 107,
            "state": "open",
            "rule": {"id": "_ci_actions.configs.metarang-auth-citizen-id-case"},
            "most_recent_instance": {
                "location": {"path": "services/auth-service/internal/repository/user_repository.go", "start_line": 477},
                "message": {"text": "code != 'hm-2000000'"},
            },
        }, "core-microservices")
        self.assertEqual(a107["verdict"], "GENUINE_CITIZEN_ID_SQL_CASE_FINDING")

    def test_milestone_scheduler_idempotency_and_zero_kv_writes(self):
        roster = load_citizen_roster()
        cand = {
            "issue": {
                "repo": "web-nextjs",
                "number": 224,
                "database_id": 20224,
                "title": "عدم لاگین در پنل اخبار و مقالات",
                "body": "تونل زمان",
                "url": "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/224",
                "author": "alizadeh1999",
                "reporter_profile": resolve_reporter_profile("alizadeh1999", roster),
            },
            "rca_id": compute_rca_id(ORG_NAME, "web-nextjs", 224),
            "triggers": ["CROSS_REPO_RECURRENCE", "HUMAN_FOLLOWUP_PING"],
            "recurrences": [{"repo": "sso-core", "number": 49, "ref": "WORLD-OF-METARANG/sso-core#49"}],
            "supersedes": ["WORLD-OF-METARANG/sso-core#49"],
            "symptom_clusters": ["auth_login_tunnel"],
            "severity": "P0",
            "sla_hours": 24,
        }
        bp = correlate_rca_blueprint(cand, allow_network=False)
        api_calls: list[tuple[str, str]] = []

        def fake_gh(method, endpoint, token=None, payload=None, **kwargs):
            api_calls.append((method, endpoint))
            if method == "GET" and "/milestones" in endpoint:
                return 200, []
            if method == "POST" and "/milestones" in endpoint:
                return 201, {"number": 7, "title": payload["title"], "due_on": payload["due_on"], "html_url": f"https://github.com/{endpoint}/7"}
            if method == "GET" and "/issues?" in endpoint:
                return 200, []
            if method == "POST" and endpoint.endswith("/issues"):
                return 201, {"id": 99900 + len(api_calls), "number": 300 + len(api_calls), "html_url": f"https://github.com/{endpoint}/301"}
            if method == "POST" and "/sub_issues" in endpoint:
                return 201, {"attached": True}
            if method == "PATCH" and "/issues/" in endpoint:
                return 200, {"milestone": 7}
            if method == "POST" and endpoint.endswith("/comments"):
                return 201, {"html_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/224#issuecomment-1"}
            return 200, {}

        with tempfile.TemporaryDirectory() as tmpdir:
            ledger_file = Path(tmpdir) / "rca-triage-ledger.json"
            ledger = load_triage_ledger(ledger_file)
            with mock.patch("rca_engine.milestone_scheduler.gh_request", side_effect=fake_gh):
                first = schedule_rca_escalation(cand, bp, ledger, token="test-tok", dry_run=False)
                save_triage_ledger(ledger, ledger_file)
                calls_after_first = len(api_calls)

                # Second run MUST execute 0 GitHub writes and produce 0 duplicate issues/comments
                reloaded = load_triage_ledger(ledger_file)
                second = schedule_rca_escalation(cand, bp, reloaded, token="test-tok", dry_run=False)
                self.assertEqual(first["status"], "ESCALATED")
                self.assertEqual(second["status"], "SKIPPED_ALREADY_IN_LEDGER")
                self.assertEqual(len(api_calls), calls_after_first)
                self.assertEqual(reloaded["kv_writes_count"], 0)
                self.assertEqual(reloaded["storage_plane"], "git-only-zero-kv")

    def test_modular_loc_zero_kv_and_sha_pinned_workflow_invariants(self):
        engine_dir = HUB_ROOT / "scripts" / "rca_engine"
        py_files = sorted(engine_dir.glob("*.py"))
        self.assertGreaterEqual(len(py_files), 5)
        for fp in py_files:
            raw = fp.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"CRLF forbidden in {fp.name}")
            text = raw.decode("utf-8")
            loc = len(text.splitlines())
            self.assertLessEqual(loc, 250, f"{fp.name} exceeds 250 LOC limit ({loc})")
            self.assertNotIn("cloudflare", text.lower(), f"Zero Cloudflare KV coupling in {fp.name}")
            self.assertNotIn(".put(", text, f"Zero KV.put calls in {fp.name}")
            self.assertIsNone(re.search(r"\b(35|39|40|41)\s+repositor", text, re.IGNORECASE))

        wf = HUB_ROOT / ".github" / "workflows" / "rca-comment-to-milestone.yml"
        self.assertTrue(wf.is_file())
        wf_text = wf.read_text(encoding="utf-8")
        self.assertNotIn("\r\n", wf_text)
        self.assertIn('MAX_ESCALATIONS_PER_RUN: "3"', wf_text)
        self.assertIn("cron: '*/30 * * * *'", wf_text)
        self.assertNotIn("secrets: inherit", wf_text)
        for line in wf_text.splitlines():
            m = re.match(r"^\s*-?\s*uses:\s*([^\s#]+)", line)
            if m:
                self.assertRegex(m.group(1), r"@[a-f0-9]{40}$", f"Unpinned Action in workflow: {line}")


if __name__ == "__main__":
    unittest.main()
