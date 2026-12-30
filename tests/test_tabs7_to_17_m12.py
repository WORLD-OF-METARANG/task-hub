"""Regression tests for M12 Unified Tabs 7-17 Cellular Formulas, M09 3-Bug Patch & 41-Repo Failure Harvester."""
from __future__ import annotations
import json
from pathlib import Path
import sys

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.core_algorithms_stage1 import verify_tab13_online_parity
from sheets_compiler.dashboard_formulas import SIBLING_FORMULAS
from sheets_compiler.failure_harvester import classify_workflow_run_failure, harvest_execution_failures
from sheets_compiler.tabs7_to_17_formulas import (
    CM_J2_MONITOR, FBT_L2_MONITOR, HTC_L2_MONITOR, MTB_Q2_MONITOR, OAS_H2_MONITOR, RRM_G2_MONITOR,
    ar_status_class_formula, cm_rank_formula, fbt_hub_link_formula,
    iq_citizen_id_formula, iq_sla_due_formula, mtb_crit_path_formula, mtb_unmet_deps_formula, rrm_dossier_status_formula,
)
from sheets_compiler.workbook_tab_formulas import WORKBOOK_SEALED_FORMULAS, apply_grid_formulas


def test_m09_three_bug_fixes_and_tabs7_to_17_sealed_parity() -> None:
    assert 'COUNTIFS(Remediation_Waves!A$3:A$200,"<>",Remediation_Waves!O$3:O$200,"<>MERGED")' in SIBLING_FORMULAS["waves_solver_progress"]
    assert "Execution_Failures_Ledger!B2" in SIBLING_FORMULAS["bot1002_last_inspection_utc"]
    for f in (
        iq_sla_due_formula(3), iq_citizen_id_formula(3, "HM-2000001"), rrm_dossier_status_formula(3),
        RRM_G2_MONITOR, OAS_H2_MONITOR, cm_rank_formula(3), CM_J2_MONITOR, fbt_hub_link_formula(3),
        FBT_L2_MONITOR, HTC_L2_MONITOR, mtb_crit_path_formula(3, "QUEUED"), mtb_unmet_deps_formula(3),
        MTB_Q2_MONITOR, ar_status_class_formula(3),
    ):
        assert f in WORKBOOK_SEALED_FORMULAS, f"Missing from WORKBOOK_SEALED_FORMULAS: {f}"

    oas_grid = [["h"] * 12, ["SNAP-001", "V1", "2026-12-20T00:00:00Z", "=OLD()", "=OLD()", "=OLD()", "=OLD()", "=OLD()", "=OLD()", "=OLD()", "=OLD()", "=OLD()"], ["SNAP-AUTO", "V2", "2026-12-30T00:00:00Z", *([""] * 9)]]
    out_oas = apply_grid_formulas("org_audit_snapshots", oas_grid)
    assert not any(isinstance(c, str) and c.startswith("=") for c in out_oas[1]), "Historical OAS row must be value-frozen"
    assert str(out_oas[2][3]).startswith("="), "Newest OAS row must retain live formulas"
    iq_hdrs = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))["tabs"][6]["headers"]
    iq_grid = [iq_hdrs, ["MR-INFRA-02", "EP-1", "", "", "COMPLETED", "COMPLETED", "PENDING_DEPS", *([""] * 28)], ["MR-CAL-01", "EP-2", "", "", "IN_HUB", "BLOCKED", "PENDING_DEPS", *([""] * 28)]]
    out_iq = apply_grid_formulas("issues_queue", iq_grid)
    assert out_iq[1][6] == "2026-12-14T20:35:00Z" and out_iq[2][6] == ""


def test_tab14_fk_zero_orphans_tab17_fleet_harvester_and_tab13_parity() -> None:
    tpl_ids = {t["id"] for t in json.loads((HUB_ROOT / "schema/template-schema.json").read_text(encoding="utf-8"))["templates"]}
    for req in ("02-backend-golang-task", "03-3d-asset-task", "05-devops-infra"):
        assert req in tpl_ids
    backlog = json.loads((HUB_ROOT / "ledger/master-task-backlog.json").read_text(encoding="utf-8"))["items"]
    assert all(str(it.get("lifecycle_status_tag") or "").strip() for it in backlog)
    assert all(str(it.get("hub_template_id") or "") in tpl_ids for it in backlog)

    cls, _, inc = classify_workflow_run_failure({"name": "CI", "head_branch": "dependabot/npm/foo", "event": "pull_request"})
    assert cls == "EXTERNAL_TRIAGE_QUARANTINE" and inc == "INC-30"
    ef_doc = harvest_execution_failures(HUB_ROOT, allow_network=False, persist=False)
    refs = {r["source_artifact_ref"] for r in ef_doc["records"]}
    for must_ref in ("RUN#51238877893", "RUN#52671978136", "RUN#52672126605", "RUN#52700319061", "PR#294", "PR#45"):
        assert must_ref in refs
    ok, drifts = verify_tab13_online_parity(HUB_ROOT)
    assert ok and drifts == 0
