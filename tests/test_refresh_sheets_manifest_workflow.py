"""Regression tests for .github/workflows/refresh-sheets-manifest.yml (<= 135 LOC)."""
from __future__ import annotations

from pathlib import Path
import re
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
WF_PATH = HUB_ROOT / ".github" / "workflows" / "refresh-sheets-manifest.yml"
THIS_FILE = Path(__file__).resolve()
SHA_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
USES_LINE_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)")
RAW_INPUT_INTERP_RE = re.compile(r"\$\{\{\s*(?:github\.event\.inputs|inputs)\b")


def _extract_run_blocks(lines: list[str]) -> list[str]:
    blocks: list[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        m = re.match(r"^(\s*)run:\s*\|\s*$", line)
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
            blocks.append("\n".join(chunk))
            continue
        m_inline = re.match(r"^\s*run:\s*(.+)$", line)
        if m_inline:
            blocks.append(m_inline.group(1))
        idx += 1
    return blocks


class TestRefreshSheetsManifestWorkflow(unittest.TestCase):
    def test_ae_mod_01_loc_ceilings_and_strict_lf_endings(self):
        wf_bytes = WF_PATH.read_bytes()
        test_bytes = THIS_FILE.read_bytes()
        self.assertNotIn(b"\r", wf_bytes, "Workflow YAML must use strict LF line endings")
        self.assertNotIn(b"\r", test_bytes, "Test file must use strict LF line endings")
        self.assertLessEqual(len(wf_bytes.decode("utf-8").splitlines()), 120)
        self.assertLessEqual(len(test_bytes.decode("utf-8").splitlines()), 135)

    def test_workflow_structure_permissions_concurrency_and_trigger(self):
        text = WF_PATH.read_text(encoding="utf-8")
        lines = text.splitlines()
        top_keys = [ln.split(":", 1)[0] for ln in lines if ln and not ln.startswith((" ", "#")) and ":" in ln]
        self.assertEqual(top_keys, ["name", "on", "concurrency", "permissions", "jobs"])
        self.assertIn("\non:\n  workflow_dispatch:\n    inputs:\n      reason:\n", text)
        for inp in ("merged_wave_id:", "merged_repo:", "merged_pr_number:", "merge_commit_sha:", "merged_at_utc:"):
            self.assertIn(inp, text)
        self.assertIn("\nconcurrency:\n  group: task-hub-refresh-sheets-manifest\n  cancel-in-progress: false\n", text)
        self.assertIn("\npermissions: {}\n", text)
        self.assertIn("\njobs:\n  refresh-manifest:\n", text)
        self.assertIn("    permissions:\n      contents: write\n      pull-requests: write\n", text)

    def test_40char_sha_pins_zero_shell_injection_4attempt_rescore_and_terminal_sheet_sync(self):
        text = WF_PATH.read_text(encoding="utf-8")
        self.assertNotIn("--offline", text)
        lines = text.splitlines()
        uses_values = [m.group(1) for ln in lines if (m := USES_LINE_RE.match(ln.split("#", 1)[0].rstrip()))]
        self.assertEqual(len(uses_values), 3)
        expected_shas = {
            "actions/create-github-app-token@acaece7d8da19e4b5d04e168913c70a76932682e",
            "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0",
        }
        for u in uses_values:
            self.assertRegex(u, SHA_PIN_RE)
        self.assertEqual(set(uses_values), expected_shas)

        run_blocks = _extract_run_blocks(lines)
        self.assertEqual(len(run_blocks), 1)
        script = run_blocks[0]
        self.assertIsNone(RAW_INPUT_INTERP_RE.search(script), "Must never interpolate ${{ inputs.* }} inside run block")
        for env_bind in (
            "INPUT_REASON: ${{ inputs.reason }}",
            "MERGED_WAVE_ID: ${{ inputs.merged_wave_id }}",
            "MERGED_REPO: ${{ inputs.merged_repo }}",
            "MERGED_PR_NUMBER: ${{ inputs.merged_pr_number }}",
            "MERGED_COMMIT_SHA: ${{ inputs.merge_commit_sha }}",
            "MERGED_AT_UTC: ${{ inputs.merged_at_utc }}",
        ):
            self.assertIn(env_bind, text)
        self.assertIn("for attempt in 1 2 3 4; do", script)
        self.assertIn("git fetch origin main && git reset --hard origin/main", script)
        self.assertIn("scripts/reconcile_forensic_bug_closures.py --live-github", script)
        self.assertIn("scripts/dao_prompt_discussions.py --publish-and-tally", script)
        self.assertIn("scripts/apps_script_ops.py --collect-logs", script)
        self.assertIn("scripts/compile_sheets_manifest.py", script)
        self.assertIn("m == 13", script)
        self.assertIn('[skip ci]', script)
        self.assertIn("scripts/sync_master_google_sheet.py", script)


if __name__ == "__main__":
    unittest.main()
