import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestLightweightAuditWebhookClient(unittest.TestCase):
    def test_40_repo_registry_and_lightweight_audit_endpoints(self):
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        repos = reg.get("repositories", reg) if isinstance(reg, dict) else reg
        self.assertGreaterEqual(len(repos), 41)
        self.assertTrue(any((r.get("repo_slug") or r.get("name")) == "audit-engine" for r in repos))
        self.assertTrue(any((r.get("repo_slug") or r.get("name")) == "multiverse-foundation" for r in repos))

        summary = json.loads((ROOT / "ledger/audit-summary-latest.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["producer_repo"], "WORLD-OF-METARANG/audit-engine")
        self.assertEqual(summary["total_combined_signals"], len(repos) * 10 + 8)

        w_src = (ROOT / "worker/src/index.js").read_text(encoding="utf-8")
        self.assertIn('"/api/audit/ingest"', w_src)
        self.assertIn('"/api/audit/notify-infra"', w_src)
        self.assertFalse((ROOT / "scripts/run_org_39_repo_audit.py").exists())


if __name__ == "__main__":
    unittest.main()
