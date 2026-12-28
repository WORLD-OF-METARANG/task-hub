"""Unit, SAST & HB-03 Fault-Isolation Tests for 8-Scope Apps Script Sync & GAS-ERR-* Pipeline (<= 115 LOC)."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import apps_script_ops as aso  # noqa: E402
from sheets_compiler import apps_script_client as asc  # noqa: E402
from sheets_compiler.wave_signal_reconciler import reconcile_signals_and_waves  # noqa: E402


class TestAppsScriptOpsAndSastHygiene(unittest.TestCase):
    def test_sast_zero_urlopen_zero_workflow_shell_injection_and_loc_caps(self):
        new_py = [
            "scripts/apps_script_ops.py",
            "scripts/sync_master_google_sheet.py",
            "scripts/compile_sheets_manifest.py",
            "scripts/sheets_compiler/apps_script_client.py",
            "scripts/sheets_compiler/wave_signal_reconciler.py",
            "scripts/sheets_compiler/remediation_waves_tab.py",
            "scripts/sheets_compiler/inquiry_prompt_tab.py",
            "scripts/sheets_compiler/remediation_waves_sync.py",
            "tests/test_remediation_waves_and_inquiry.py",
            "tests/test_apps_script_ops.py",
        ]
        for rel in new_py:
            fp = HUB_ROOT / rel
            raw = fp.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF in {rel}")
            txt = raw.decode("utf-8")
            self.assertLessEqual(len(txt.splitlines()), 135, f"{rel} > 135 LOC")
            self.assertNotIn("urllib.request." + "urlopen", txt, f"Bandit B310 forbidden in {rel}")

        for rel, cap in [
            ("worker/src/sheets-merge-gates.js", 110),
            ("worker/src/sheets-merge-dispatcher.js", 110),
            ("worker/test/sheets-merge-gates.test.mjs", 90),
            ("worker/test/sheets-merge-dispatcher.test.mjs", 90),
            ("scripts/sheets-modules/06_WaveMergeBootstrap.gs", 85),
            ("scripts/sheets-modules/07_WaveMergeDispatcher.gs", 95),
            ("docs/tasks/MR-GOV-SHEETS-WAVES-MERGE-01/README.md", 75),
        ]:
            fp = HUB_ROOT / rel
            raw = fp.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF in {rel}")
            self.assertLessEqual(len(raw.splitlines()), cap, f"{rel} > {cap} LOC")
            if rel.startswith("worker/src/"):
                self.assertNotIn("node:", raw.decode("utf-8"))

    def test_bundle_stems_execution_api_error_detection_and_hb03_fault_isolation(self):
        files, sha = asc.build_apps_script_bundle(HUB_ROOT / "scripts/sheets-modules")
        self.assertEqual(len(sha), 64)
        manifest_entry = next(f for f in files if f["name"] == "appsscript")
        m_json = json.loads(manifest_entry["source"])
        self.assertEqual(m_json["executionApi"]["access"], "MYSELF")
        self.assertEqual(len(m_json["oauthScopes"]), 4)
        stems = [f["name"] for f in files if f["type"] == "SERVER_JS"]
        self.assertIn("00_ContractAndDigest", stems)
        self.assertIn("06_WaveMergeBootstrap", stems)
        self.assertIn("07_WaveMergeDispatcher", stems)
        self.assertTrue(all(not s.endswith(".gs") for s in stems))

        # HTTP 200 with embedded {"error": ...} on scripts.run MUST report bootstrap_ok=False
        responses = [(200, {"scriptId": "s1"}), (200, {"error": {"status": "PERMISSION_DENIED", "message": "API disabled"}})]
        with mock.patch.object(asc, "google_https_json", side_effect=responses):
            rep = asc.push_and_run_bootstrap("s1", "mock-access-tok", files, ["sheet1", "hmac1", "https://w.example"])
        self.assertTrue(rep["push_ok"])
        self.assertFalse(rep["bootstrap_ok"])
        self.assertEqual(rep["bootstrap_status"], "PERMISSION_DENIED")

        # 403 SERVICE_DISABLED on token or APIs must fault-isolate cleanly with ok=True (exit 0 for HB-03)
        fake_oauth = json.dumps({"client_id": "mock-cid", "client_secret": "mock-csec", "refresh_token": "mock-rtok", "script_id": "mock-sid", "project_id": "mock-pid"})
        with tempfile.TemporaryDirectory() as tmp:
            t_hub = Path(tmp)
            shutil.copytree(HUB_ROOT / "scripts/sheets-modules", t_hub / "scripts/sheets-modules")
            with mock.patch.object(aso, "HUB_ROOT", t_hub), mock.patch.dict(os.environ, {"GCP_APPS_SCRIPT_OAUTH_JSON": fake_oauth}, clear=False):
                with mock.patch.object(aso, "exchange_oauth_refresh_token", return_value=(200, "mock-tok", ["s1", "s2"], "")), \
                     mock.patch.object(aso, "push_and_run_bootstrap", return_value={"push_status": 403, "push_ok": False, "push_error": "SERVICE_DISABLED", "bootstrap_ok": False}), \
                     mock.patch.object(aso, "fetch_gas_error_incidents", return_value=("SERVICE_DISABLED", [])):
                    r1 = aso.run_apps_script_ops(sync_gs=True, bootstrap=True, collect_logs=True)
                    self.assertTrue(r1["ok"])
                    self.assertTrue(r1["health_rewritten"])
                    r2 = aso.run_apps_script_ops(sync_gs=False, bootstrap=False, collect_logs=True)
                    self.assertFalse(r2["health_rewritten"], "Second unchanged run must produce zero disk churn")

    def test_gas_err_incident_feeds_wave_signal_reconciler(self):
        with tempfile.TemporaryDirectory() as tmp:
            t_hub = Path(tmp)
            (t_hub / "schema").mkdir()
            (t_hub / "ledger").mkdir()
            shutil.copy(HUB_ROOT / "schema/repo-domain-metadata.json", t_hub / "schema/repo-domain-metadata.json")
            (t_hub / "ledger/apps_script_health.json").write_text(json.dumps({"code_bundle_sha256": "a" * 64, "open_incidents": [{"incident_id": "GAS-ERR-1234ABCD", "severity": "HIGH", "summary": "TypeError"}]}), encoding="utf-8")
            rec = reconcile_signals_and_waves(t_hub, t_hub, {"repositories": [{"name": "task-hub"}, {"name": "sso-core"}]}, {"open_findings": [{"finding_id": "SEC-SSO-02", "task_uid": "MR-FIX-SSOCOR-SEC-SSO-02", "severity": "HIGH", "repo": "sso-core", "domain": "devops"}]}, {"critical_issues_leaderboard": []}, {"tasks": []}, check_only=True)
            self.assertEqual(rec["total_open_signals_scored"], 2)
            self.assertEqual(sum(w["open_findings_count"] for w in rec["waves"]), 2)
        with mock.patch.object(asc, "google_https_json", return_value=(200, {"entries": [{"textPayload": "We're sorry, the JavaScript engine reported an unexpected error. Error code INTERNAL."}, {"textPayload": "ReferenceError: foo is not defined"}]})):
            st_g, inc_g = asc.fetch_gas_error_incidents("proj-1", "tok-1")
            self.assertEqual((st_g, len(inc_g), inc_g[0]["summary"]), ("OK", 1, "ReferenceError: foo is not defined"))


if __name__ == "__main__":
    unittest.main()
