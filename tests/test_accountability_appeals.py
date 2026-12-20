import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import rebuild_ledgers  # noqa: E402
import verify_appeal_ownership  # noqa: E402


class TestAccountabilityAppeals(unittest.TestCase):
    def setUp(self):
        self.acc_doc = json.loads((ROOT / "ledger" / "accountability-log.json").read_text(encoding="utf-8"))
        self.appeals_doc = json.loads((ROOT / "ledger" / "accountability-appeals.json").read_text(encoding="utf-8"))
        self.schema_doc = json.loads((ROOT / "schema" / "accountability-appeals.schema.json").read_text(encoding="utf-8"))

    def test_schema_ledger_and_issue_template_exist_and_conform(self):
        self.assertEqual(self.appeals_doc["protocol_id"], "GOV-PROTO-2026-001")
        self.assertEqual(self.appeals_doc["policy"]["authentication_mode"], "STRICT_GITHUB_WEBHOOK_OWNER_MATCH")
        self.assertIsInstance(self.appeals_doc["appeals"], dict)
        self.assertIn("appealRecord", self.schema_doc["$defs"])
        required_fields = set(self.schema_doc["$defs"]["appealRecord"]["required"])
        for key in (
            "appeal_id",
            "incident_id",
            "incident_ids",
            "profile_owner_login",
            "citizen_id",
            "submitted_by_github_id",
            "submitted_at_utc",
            "contested_xp",
            "defense_statement",
            "evidence_links",
            "requested_remedy",
            "status",
            "smart_arbitration_verdict",
        ):
            self.assertIn(key, required_fields)

        tpl_path = ROOT / ".github" / "ISSUE_TEMPLATE" / "08-accountability-defense-appeal.yml"
        self.assertTrue(tpl_path.is_file())
        tpl_txt = tpl_path.read_text(encoding="utf-8")
        for token in (
            "[APPEAL-DEFENSE]",
            "target_profile_login",
            "citizen_id",
            "contested_incident_ids",
            "requested_remedy",
            "ANNUL_PENALTY",
            "RECLASSIFY_BASELINE_OR_TEMPLATE",
            "RECALCULATE_WEIGHT",
            "defense_statement",
            "evidence_links",
        ):
            self.assertIn(token, tpl_txt)

    def test_verify_appeal_ownership_accepts_owner_and_rejects_non_owner(self):
        valid_appeal = {
            "appeal_id": "APL-2026-0199",
            "incident_id": "INC-2026-WN-009",
            "incident_ids": ["INC-2026-WN-009", "INC-2026-001"],
            "profile_owner_login": "hosseinqadiri",
            "citizen_id": "HM-2000001",
            "submitted_by_github_login": "hosseinqadiri",
            "submitted_by_github_id": 123456,
            "submitted_at_utc": "2026-12-20T22:00:00Z",
            "contested_xp": -414.0,
            "defense_statement": "Automated baseline template generated before ci-actions@v2 sequential queue rule.",
            "evidence_links": ["https://github.com/WORLD-OF-METARANG/web-nextjs/pull/246"],
            "requested_remedy": "RECLASSIFY_BASELINE_OR_TEMPLATE",
            "status": "APPEAL_FILED_PENDING_AI_ARBITRATION",
            "smart_arbitration_verdict": {
                "council_votes": [],
                "had_e_tasar_quorum": None,
                "final_ruling": None,
            },
        }
        head_doc = {"appeals": {"APL-2026-0199": valid_appeal}}
        base_doc = {"appeals": {}}

        # 1. Exact profile owner PR passes (covers both author incident and 33% preview-miss incident)
        ok_res = verify_appeal_ownership.verify_appeals_change(
            base_doc, head_doc, self.acc_doc, pr_author="hosseinqadiri"
        )
        self.assertTrue(ok_res["ok"], ok_res)

        # 2. Non-owner GitHub account PR MUST be rejected
        bad_actor_res = verify_appeal_ownership.verify_appeals_change(
            base_doc, head_doc, self.acc_doc, pr_author="theAwmin"
        )
        self.assertFalse(bad_actor_res["ok"])
        self.assertTrue(any("رد خودکار" in err for err in bad_actor_res["errors"]))

        # 3. Cross-owner incident spoofing (hosseinqadiri contesting theAwmin's INC-2026-WN-001) MUST be rejected
        spoof_appeal = dict(valid_appeal, incident_id="INC-2026-WN-001", incident_ids=["INC-2026-WN-001"])
        spoof_res = verify_appeal_ownership.verify_appeals_change(
            base_doc, {"appeals": {"APL-2026-0200": spoof_appeal}}, self.acc_doc, pr_author="hosseinqadiri"
        )
        self.assertFalse(spoof_res["ok"])
        self.assertTrue(any("does not own incident" in err for err in spoof_res["errors"]))

        # 4. Automated [bot] ledger rebuild commit passes when ownership is valid
        bot_res = verify_appeal_ownership.verify_appeals_change(
            base_doc,
            head_doc,
            self.acc_doc,
            pr_author="world-of-metarang-governance-app[bot]",
            pr_author_type="Bot",
        )
        self.assertTrue(bot_res["ok"], bot_res)

    def test_profile_renders_defense_section_1click_url_and_inline_owner_appeal(self):
        appeals_doc = {
            "appeals": {
                "APL-2026-0501": {
                    "appeal_id": "APL-2026-0501",
                    "incident_id": "INC-2026-WN-009",
                    "incident_ids": ["INC-2026-WN-009", "INC-2026-001"],
                    "profile_owner_login": "hosseinqadiri",
                    "citizen_id": "HM-2000001",
                    "submitted_by_github_login": "hosseinqadiri",
                    "submitted_by_github_id": 10001,
                    "submitted_at_utc": "2026-12-20T22:10:00Z",
                    "issue_number": 501,
                    "issue_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/501",
                    "contested_xp": -414.0,
                    "defense_statement": "Template rollout predated sequential ai-spec-gate requirement; remediated in wave 2.",
                    "evidence_links": [
                        "https://github.com/WORLD-OF-METARANG/ci-actions/pull/19",
                        "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/249",
                    ],
                    "requested_remedy": "RECLASSIFY_BASELINE_OR_TEMPLATE",
                    "status": "APPEAL_FILED_PENDING_AI_ARBITRATION",
                    "smart_arbitration_verdict": {
                        "council_votes": [],
                        "had_e_tasar_quorum": None,
                        "final_ruling": None,
                    },
                },
                "APL-2026-0502": {
                    "appeal_id": "APL-2026-0502",
                    "incident_id": "INC-2026-WN-001",
                    "incident_ids": ["INC-2026-WN-001"],
                    "profile_owner_login": "theAwmin",
                    "citizen_id": "HM-2000007",
                    "submitted_by_github_login": "impostor-user",
                    "submitted_by_github_id": 99999,
                    "submitted_at_utc": "2026-12-20T22:15:00Z",
                    "contested_xp": -800.0,
                    "defense_statement": "Unauthorized third-party spoofing attempt that must never render.",
                    "evidence_links": ["https://example.com/fake"],
                    "requested_remedy": "ANNUL_PENALTY",
                    "status": "APPEAL_FILED_PENDING_AI_ARBITRATION",
                    "smart_arbitration_verdict": {
                        "council_votes": [],
                        "had_e_tasar_quorum": None,
                        "final_ruling": None,
                    },
                },
            }
        }

        completions_doc = json.loads((ROOT / "ledger" / "verified-completions.json").read_text(encoding="utf-8"))
        historical_doc = json.loads((ROOT / "ledger" / "historical-deliveries.json").read_text(encoding="utf-8"))
        registry_doc = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))

        dual = rebuild_ledgers.compute_dual_ledger_stats(
            completions_doc,
            historical_doc=historical_doc,
            accountability_doc=self.acc_doc,
            registry=registry_doc,
            appeals_doc=appeals_doc,
        )

        # Claimed profile HM-2000001 (@hosseinqadiri)
        hm1_md = rebuild_ledgers.render_contributor_profile_markdown(dual["contrib_stats"]["HM-2000001"])
        self.assertIn(
            "### 🛡️ جایگاه ثبت دفاعیه، اعتراض رسمی و مستندات متخصص (Specialist Defense & Evidence Record)",
            hm1_md,
        )
        self.assertIn("⚖️ ثبت دفاعیه و مستندات برای این کارنامه (مخصوص حساب @hosseinqadiri)", hm1_md)
        self.assertIn("template=08-accountability-defense-appeal.yml", hm1_md)
        self.assertIn("target_profile_login=hosseinqadiri", hm1_md)
        self.assertIn("APL-2026-0501", hm1_md)
        self.assertIn("Template rollout predated sequential ai-spec-gate requirement", hm1_md)
        self.assertIn("https://github.com/WORLD-OF-METARANG/ci-actions/pull/19", hm1_md)
        self.assertIn("2026-12-20T22:10:00Z", hm1_md)
        self.assertIn("⚖️ اعتراض مستند ثبت‌شده — در صف رسیدگی داوران هوشمند حاکمیتی", hm1_md)
        # Must NOT contain the other user's spoofed appeal
        self.assertNotIn("APL-2026-0502", hm1_md)

        # Claimed profile HM-2000007 (@theAwmin): spoofed appeal with mismatched submitter must NOT render
        hm7_md = rebuild_ledgers.render_contributor_profile_markdown(dual["contrib_stats"]["HM-2000007"])
        self.assertIn("⚖️ ثبت دفاعیه و مستندات برای این کارنامه (مخصوص حساب @theAwmin)", hm7_md)
        self.assertNotIn("APL-2026-0502", hm7_md)
        self.assertNotIn("Unauthorized third-party spoofing attempt", hm7_md)

        # Unclaimed profile with accountability incident (@mraura-dev) also gets 1-click appeal section
        unclaimed_key = "unclaimed:mraura-dev"
        self.assertIn(unclaimed_key, dual["contrib_stats"])
        unclaimed_md = rebuild_ledgers.render_contributor_profile_markdown(dual["contrib_stats"][unclaimed_key])
        self.assertIn(
            "### 🛡️ جایگاه ثبت دفاعیه، اعتراض رسمی و مستندات متخصص (Specialist Defense & Evidence Record)",
            unclaimed_md,
        )
        self.assertIn("⚖️ ثبت دفاعیه و مستندات برای این کارنامه (مخصوص حساب @mraura-dev)", unclaimed_md)
        self.assertIn("INC-2026-001", unclaimed_md)


if __name__ == "__main__":
    unittest.main()
