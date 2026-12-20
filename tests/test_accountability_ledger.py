import json
import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER_PATH = REPO_ROOT / "ledger" / "accountability-log.json"

ALLOWED_SEVERITIES = {"CRITICAL": -800, "HIGH": -400, "MEDIUM": -150}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class TestAccountabilityLedger(unittest.TestCase):
    def setUp(self):
        self.assertTrue(LEDGER_PATH.is_file(), f"Missing {LEDGER_PATH}")
        self.data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))

    def test_protocol_policy_constants(self):
        self.assertEqual(self.data["schema_version"], "1.0.0")
        self.assertEqual(self.data["protocol_id"], "GOV-PROTO-2026-001")
        policy = self.data["penalty_policy"]
        self.assertEqual(policy["severity_base_xp"], ALLOWED_SEVERITIES)
        self.assertEqual(policy["preview_miss_shared_liability_pct"], 33)
        self.assertEqual(policy["self_remediation_forgiveness_pct"], 75)
        self.assertEqual(
            policy["finder_bounty_xp"],
            {"CRITICAL": 2000, "HIGH": 1000, "MEDIUM": 400},
        )
        self.assertEqual(
            policy["repeat_escalation_multipliers"],
            {"1": 1.0, "2": 1.5, "3": 2.25, "4_plus": 3.5},
        )

    def test_inc_2026_001_structure_and_redaction(self):
        records = self.data["records"]
        self.assertGreaterEqual(len(records), 1)
        inc = next((r for r in records if r["incident_id"] == "INC-2026-001"), None)
        self.assertIsNotNone(inc, "INC-2026-001 record must be present")

        self.assertEqual(inc["task_uid"], "MR-SSO-SEC-01")
        self.assertEqual(inc["repository"], "WORLD-OF-METARANG/sso-core")
        self.assertEqual(inc["severity"], "CRITICAL")
        self.assertEqual(inc["base_xp_penalty"], -800)
        self.assertEqual(inc["self_remediation_forgiveness_pct"], 75)
        self.assertEqual(inc["purge_authorized_by"], "HM-2000001 (@hosseinqadiri)")
        self.assertEqual(inc["resume_sync_status"], "STAGED_FOR_PROFILE_ENGINE")
        self.assertTrue(inc["redaction_verified"])

        author = inc["responsible_author"]
        self.assertTrue(author["github_login"].startswith("@"))
        self.assertTrue(
            author["citizen_id"] == "PENDING_CITIZEN_BINDING"
            or re.match(r"^HM-\d{4,10}$", author["citizen_id"])
        )

        pm = inc["preview_miss_reviewer"]
        self.assertTrue(pm["applicable"])
        self.assertEqual(pm["shared_liability_pct"], 33)
        self.assertEqual(pm["xp_penalty"], round(inc["base_xp_penalty"] * 0.33))

        self.assertEqual(len(inc["purged_blobs"]), 3)
        for blob in inc["purged_blobs"]:
            self.assertGreater(blob["size_bytes"], 0)
            self.assertRegex(blob["sha256"], SHA256_RE)

        for commit in inc["introducing_commits"]:
            self.assertRegex(commit["sha"], COMMIT_SHA_RE)

        raw_text = LEDGER_PATH.read_text(encoding="utf-8")
        # Ensure no bcrypt hashes or SQL INSERT credential dumps leaked into ledger
        self.assertNotIn("$2a$", raw_text)
        self.assertNotIn("$2y$", raw_text)
        self.assertNotIn("INSERT INTO", raw_text)


if __name__ == "__main__":
    unittest.main()
