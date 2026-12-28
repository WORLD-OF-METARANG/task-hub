"""Regression Tests for GOV-WAVE-01 Slice 3/3 (task-hub #231, #232, #233, #234, #235 & Sheet UID/DAO Polish <= 125 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from preflight_pr_validator import validate_pr_governance_metadata  # noqa: E402
from sheets_compiler.dao_prompt_votes_tab import build_dao_prompt_votes_rows  # noqa: E402
from sheets_compiler.extended_tabs import build_incident_lesson_rows  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.workbook_tab_formulas import WORKBOOK_SEALED_FORMULAS, apply_grid_formulas  # noqa: E402


class TestGovWave01TaskHubRemediations(unittest.TestCase):
    def test_231_forensic_bugs_tracker_col_i_dynamic_row_binding_and_sealed_parity(self) -> None:
        inc_rows = build_incident_lesson_rows({"incidents": [{"incident_id": "INC-06", "severity": "HIGH", "lock_state": "GUARDRAIL_ACTIVE"}]})
        grid = [["finding_id", "task_uid", "sev", "pri", "repo", "dom", "tier", "status", "self_rem", "auth", "pen", "rca", "dos", "loc"]]
        for idx in range(2, 12):
            grid.append([f"SEC-TEST-{idx}", "MR-TEST-01", "HIGH", "P1", "task-hub", "devops", "L3", "COMPLETED", "", "u", "0 XP", "", "u", "x"])
        grid.extend(inc_rows)
        bound = apply_grid_formulas("forensic_bugs_tracker", grid)
        for r_num, row in enumerate(bound[1:], start=2):
            self.assertTrue(str(row[8]).startswith(f'=IF(H{r_num}='), f"Row {r_num} Col I not bound to H{r_num}: {row[8]}")
            if r_num > 2:
                self.assertIsNone(re.search(r"\bH2\b", str(row[8])))
            self.assertIn(row[8], WORKBOOK_SEALED_FORMULAS)
        merged = compute_tab_matrix(
            {"tab_id": "forensic_bugs_tracker", "strategy": "UPSERT_BY_KEY", "key_column": "finding_id", "headers": grid[0]},
            {"headers": grid[0], "rows": bound[1:]},
            [grid[0], ["INC-06", "MR-X", "HIGH", "P1", "task-hub", "devops", "L4", "SELF_REMEDIATED", '=IF(H2="SELF_REMEDIATED","75%","0%")', "h", "0", "", "u", "l"]],
            [],
            active_repo_count=41,
        )
        for r_num, row in enumerate(merged[1:], start=2):
            self.assertTrue(str(row[8]).startswith(f'=IF(H{r_num}='))

    def test_232_offline_pr_hub_meta_preflight_validator_and_anti_spoof(self) -> None:
        good_body = (
            "- **Task-UID:** `MR-BUG-TH-FBT-ROWREF-01`, `MR-BUG-TH-HUBMETA-PREFLIGHT-01`\n"
            "- **Citizen-ID:** `HM-2000001`\n"
            "- Closes WORLD-OF-METARANG/task-hub#231\n"
            "- Closes WORLD-OF-METARANG/task-hub#232\n"
            "- [x] **DCO Sign-Off:** Confirmed.\n"
            "- [x] **License Agreement:** AGPL-3.0-only.\n"
        )
        ok = validate_pr_governance_metadata("fix(gov): remediate wave 01 slice 3", good_body, pr_author="hosseinqadiri")
        self.assertTrue(ok["valid"], ok["errors"])
        bad = validate_pr_governance_metadata("bad title", good_body.replace("[x] **DCO", "[ ] **DCO").replace("#231", "231"), pr_author="intruder")
        self.assertFalse(bad["valid"])
        self.assertTrue(any("INVALID_CONVENTIONAL_TITLE" in e for e in bad["errors"]))
        self.assertTrue(any("ID_SPOOF_VETO" in e for e in bad["errors"]))
        self.assertTrue(any("MISSING_CHECKBOXES" in e for e in bad["errors"]))
        self.assertTrue(any("MISSING_HASH_ISSUE_REF" in e for e in bad["errors"]))

    def test_233_234_235_adminlock_std_monolith_and_multiwave_dao_persistence(self) -> None:
        att = json.loads((HUB_ROOT / "docs/governance/adminlock-taskhub-attestation.json").read_text(encoding="utf-8"))
        self.assertTrue(att["enforce_admins"])
        wf = (HUB_ROOT / ".github/workflows/refresh-sheets-manifest.yml").read_text(encoding="utf-8")
        self.assertIn("GH006", wf)
        self.assertLessEqual(len(wf.splitlines()), 120)
        dna = json.loads((HUB_ROOT / "metarang.dna.json").read_text(encoding="utf-8"))
        self.assertEqual(dna["dna_schema_version"], "2.1.0")
        self.assertRegex((HUB_ROOT / ".github/workflows/metarang-core.yml").read_text(encoding="utf-8"), r"(?m)^permissions:\s*\{\s*\}")
        self.assertIn("metarang_preflight.py", (HUB_ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        for py in (HUB_ROOT / "scripts").glob("*.py"):
            self.assertLessEqual(len(py.read_text(encoding="utf-8").splitlines()), 900, f"{py.name} > 900 LOC")
        for sub in ("historical_auditor", "ledger_rebuilder", "mfl_engine", "sheets_ledger_sync"):
            files = list((HUB_ROOT / "scripts" / sub).glob("*.py"))
            self.assertGreaterEqual(len(files), 2)
            for fp in files:
                self.assertLessEqual(len(fp.read_text(encoding="utf-8").splitlines()), 135, f"{sub}/{fp.name} > 135 LOC")
        dao_rows = build_dao_prompt_votes_rows(
            {"prompts": {
                "GOV-WAVE-01": {"discussion_url": "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/10", "votes": [{"vote_id": "V1", "github_voter": "hosseinqadiri", "citizen_id": "HM-2000001", "vote_direction": "APPROVE"}]},
                "GOV-WAVE-02": {"discussion_url": "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/11", "votes": []},
            }},
            {"waves": [{"wave_id": "GOV-WAVE-02"}]},
            "2026-12-28T06:00:00Z",
        )
        self.assertEqual({r[2] for r in dao_rows}, {"GOV-WAVE-01", "GOV-WAVE-02"})


if __name__ == "__main__":
    unittest.main()
