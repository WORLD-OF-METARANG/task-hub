"""Regression tests for sync-master-google-sheet.yml, rca-comment-to-milestone.yml & worker lockfile (MR-RCA-TASK-HUB-WATCHDOG-01)."""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import textwrap
import urllib.error
from pathlib import Path
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import push_master_sheet_gcp as pmsg  # noqa: E402
from rca_engine import github_client as rca_gh  # noqa: E402
from sheets_compiler import gcp_auth  # noqa: E402

CR_BYTE = bytes([13])


def _extract_run_blocks(text: str) -> list[str]:
    lines = text.splitlines()
    blocks: list[str] = []
    idx = 0
    while idx < len(lines):
        m = re.match(r"^(\s*)run:\s*\|\s*$", lines[idx])
        if m:
            base_indent = len(m.group(1))
            idx += 1
            chunk: list[str] = []
            while idx < len(lines):
                cur = lines[idx]
                if cur.strip() and (len(cur) - len(cur.lstrip(" "))) <= base_indent:
                    break
                chunk.append(cur)
                idx += 1
            blocks.append(textwrap.dedent("\n".join(chunk)))
            continue
        idx += 1
    return blocks


def test_sync_and_rca_workflows_enforce_root_least_privilege_concurrency_and_bash_syntax():
    specs = [
        ("sync-master-google-sheet.yml", "task-hub-master-google-sheet-sync", "chore/auto-sync-master-google-sheet"),
        ("rca-comment-to-milestone.yml", "task-hub-rca-milestone-triage", "chore/auto-rca-triage-ledger"),
    ]
    for wf_name, expected_group, fallback_branch in specs:
        wf_path = HUB_ROOT / ".github" / "workflows" / wf_name
        raw = wf_path.read_bytes()
        assert CR_BYTE not in raw, f"CRLF forbidden in {wf_name}"
        text = raw.decode("utf-8")
        assert "\npermissions: {}\n" in text, f"{wf_name} must enforce workflow-root permissions: {{}}"
        assert f"\nconcurrency:\n  group: {expected_group}\n  cancel-in-progress: false\n" in text
        assert "\n    permissions:\n      contents: write\n" in text
        assert "      pull-requests: write\n" in text
        assert "continue-on-error: true" not in text.split("Persist ", 1)[-1]
        assert "git fetch origin main && git rebase origin/main" in text
        assert "--force-with-lease" in text
        assert "git push --force " not in text
        assert fallback_branch in text
        run_blocks = _extract_run_blocks(text)
        assert len(run_blocks) >= 2
        for blk in run_blocks:
            proc = subprocess.run(["bash", "-n"], input=blk, text=True, capture_output=True, check=False)
            assert proc.returncode == 0, f"Bash syntax error in {wf_name}: {proc.stderr}"


def test_sheets_and_rca_http_clients_backoff_on_429_5xx_and_fail_closed_exit_code():
    calls = []

    def flaky_sheets_open(req, timeout=60):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"Retry-After": "1"}, io.BytesIO(b'{"error":{"message":"quota"}}'))
        cm = mock.MagicMock()
        cm.__enter__.return_value.status = 200
        cm.__enter__.return_value.read.return_value = b'{"sheets":[]}'
        return cm

    with mock.patch("urllib.request.urlopen", side_effect=flaky_sheets_open), mock.patch("time.sleep") as m_sleep:
        status, body = gcp_auth.sheets_api_request("GET", "sheet123", "?fields=sheets", "tok")
    assert status == 200 and body == {"sheets": []}
    assert len(calls) == 2 and m_sleep.call_count == 1

    gh_calls = []

    def flaky_gh_open(req, timeout=20):
        gh_calls.append(req.full_url)
        if len(gh_calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 502, "Bad Gateway", {}, io.BytesIO(b'{"message":"upstream"}'))
        cm = mock.MagicMock()
        cm.__enter__.return_value.status = 200
        cm.__enter__.return_value.read.return_value = b'{"ok":true}'
        return cm

    with mock.patch("urllib.request.urlopen", side_effect=flaky_gh_open), mock.patch("time.sleep") as g_sleep:
        st, payload = rca_gh.gh_request("GET", "repos/WORLD-OF-METARANG/task-hub", token="tok")
    assert st == 200 and payload == {"ok": True}
    assert len(gh_calls) == 2 and g_sleep.call_count == 1

    with mock.patch.object(pmsg, "run_live_gcp_sync", return_value={"ok": False, "failed_tabs": [{"tab": "Repo_Registry", "code": "403"}]}):
        with mock.patch.object(sys, "argv", ["push_master_sheet_gcp.py"]):
            assert pmsg.main() == 1


def test_worker_lockfile_upgrades_wrangler_v4_and_strict_lf():
    this_raw = Path(__file__).resolve().read_bytes()
    assert CR_BYTE not in this_raw and len(this_raw.splitlines()) <= 130
    pkg = json.loads((HUB_ROOT / "worker" / "package.json").read_text(encoding="utf-8"))
    lock_path = HUB_ROOT / "worker" / "package-lock.json"
    assert CR_BYTE not in lock_path.read_bytes()
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    wrangler_spec = (pkg.get("devDependencies") or {}).get("wrangler", "")
    assert wrangler_spec.startswith("^4.") or wrangler_spec.startswith("4.")
    locked_wrangler = ((lock.get("packages") or {}).get("node_modules/wrangler") or {}).get("version", "0.0.0")
    major, minor, *_ = (int(x) for x in locked_wrangler.split(".")[:2])
    assert (major, minor) >= (4, 177), f"Expected wrangler >= 4.177.0 in lockfile, got {locked_wrangler}"
