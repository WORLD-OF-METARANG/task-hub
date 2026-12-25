"""Regression tests for .github/workflows/refresh-sheets-manifest.yml (MR-GOV-SHEETS-MANIFEST-FAST-SYNC-01)."""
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
        wf_loc = len(wf_bytes.decode("utf-8").splitlines())
        test_loc = len(test_bytes.decode("utf-8").splitlines())
        self.assertLessEqual(wf_loc, 120, f"refresh-sheets-manifest.yml exceeds 120 LOC ({wf_loc})")
        self.assertLessEqual(test_loc, 140, f"{THIS_FILE.name} exceeds 140 LOC ({test_loc})")

    def test_workflow_structure_permissions_concurrency_and_trigger(self):
        text = WF_PATH.read_text(encoding="utf-8")
        lines = text.splitlines()
        top_keys = [
            ln.split(":", 1)[0]
            for ln in lines
            if ln and not ln.startswith((" ", "#")) and ":" in ln
        ]
        self.assertEqual(top_keys, ["name", "on", "concurrency", "permissions", "jobs"])
        self.assertIn("\non:\n  workflow_dispatch:\n    inputs:\n      reason:\n", text)
        self.assertIn("        required: false\n        type: string\n        default: \"media-queue-update\"\n", text)
        self.assertIn(
            "\nconcurrency:\n  group: task-hub-refresh-sheets-manifest\n  cancel-in-progress: false\n",
            text,
        )
        self.assertIn("\npermissions: {}\n", text, "Root workflow permissions must be empty {}")
        self.assertIn(
            "\njobs:\n  refresh-manifest:\n",
            text,
        )
        self.assertIn("    runs-on: ubuntu-latest\n", text)
        self.assertIn(
            "    permissions:\n      contents: write\n      pull-requests: write\n",
            text,
        )

    def test_40char_sha_pins_online_compile_and_fail_closed_row_count_guard(self):
        text = WF_PATH.read_text(encoding="utf-8")
        self.assertNotIn("--offline", text, "refresh-sheets-manifest.yml must not pass --offline")
        lines = text.splitlines()
        uses_values: list[str] = []
        for ln in lines:
            stripped = ln.split("#", 1)[0].rstrip()
            m = USES_LINE_RE.match(stripped)
            if m:
                uses_values.append(m.group(1))
        self.assertEqual(len(uses_values), 3)
        expected_shas = {
            "actions/create-github-app-token@acaece7d8da19e4b5d04e168913c70a76932682e",
            "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0",
        }
        for u in uses_values:
            self.assertRegex(u, SHA_PIN_RE, f"Unpinned action reference: {u}")
        self.assertEqual(set(uses_values), expected_shas)

        run_blocks = _extract_run_blocks(lines)
        self.assertEqual(len(run_blocks), 1)
        script = run_blocks[0]
        self.assertIsNone(
            RAW_INPUT_INTERP_RE.search(script),
            "Must never interpolate raw ${{ inputs.* }} inside shell run block",
        )
        self.assertIn("INPUT_REASON: ${{ inputs.reason }}", text)
        self.assertIn("^[A-Za-z0-9._:-]{0,80}$", script)
        self.assertIn("for attempt in 1 2 3; do", script)
        self.assertIn("git fetch origin main && git reset --hard origin/main", script)
        compile_cmd = "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py"
        self.assertIn(compile_cmd, script)
        self.assertIn("core_algorithms_registry.json", script)
        self.assertIn("forensic_bugs_tracker.json", script)
        self.assertIn(">= 65", script)
        self.assertIn(">= 205", script)
        compile_pos = script.index(compile_cmd)
        guard_pos = script.index("core_algorithms_registry.json")
        exit_pos = script.index("exit 1", guard_pos)
        git_add_pos = script.index("git add ledger/sheets/")
        self.assertLess(compile_pos, guard_pos)
        self.assertLess(guard_pos, exit_pos)
        self.assertLess(exit_pos, git_add_pos)
        self.assertIn(
            'git commit -s -m "chore(sheets): auto-refresh 10-tab manifest after media-queue update [skip ci]"',
            script,
        )
        self.assertIn('BRANCH="chore/auto-sync-master-google-sheet"', script)


if __name__ == "__main__":
    unittest.main()
