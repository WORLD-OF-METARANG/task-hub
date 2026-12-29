"""Tab 17 Execution_Failures_Ledger Row Compiler, Formulas & Validations (<= 120 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.failure_harvester import sanitize_zero_override_prose

FAILURE_CLASSES: tuple[str, ...] = (
    "WORKFLOW_RUNTIME_FAIL", "ARBITER_VETO", "SECURITY_GATE_BLOCK",
    "BRANCH_PROTECTION_BLOCK", "EXTERNAL_TRIAGE_QUARANTINE", "WEBHOOK_DELIVERY_RACE", "AUTOMATION_STALE_ARTIFACT",
)
SEVERITY_LEVELS: tuple[str, ...] = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
ACTOR_ORIGINS: tuple[str, ...] = (
    "AI_AGENT", "BOT_GOVERNANCE_APP", "BOT_GITHUB_ACTIONS", "BOT_1001_RCA",
    "BOT_1002_INSPECTOR", "CLOUDFLARE_WORKER", "HUMAN_ARCHITECT", "EXTERNAL_USER",
)
ROOT_CAUSE_NATURES: tuple[str, ...] = ("GOVERNANCE_DESIGN_GAP", "TRANSIENT_CHECK_RACE", "TRANSIENT_RUNTIME_EVENT", "EXTERNAL_NOISE_BOUNDED")
RESOLUTION_STATES: tuple[str, ...] = ("OPEN_ACTIVE", "RESOLVED_VERIFIED", "GUARDRAIL_LOCKED")


def failure_recurrence_formula(row_1idx: int) -> str:
    return f"=COUNTIFS($D$3:$D$2000,D{row_1idx},$F$3:$F$2000,F{row_1idx})"


def failure_structural_alert_formula(row_1idx: int) -> str:
    return f'=IF(OR(N{row_1idx}="GOVERNANCE_DESIGN_GAP",M{row_1idx}>=3),"🚨 STRUCTURAL_REVIEW","BOUNDED_EVENT")'


def build_execution_failures_rows(ledger_doc: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for idx, rec in enumerate(ledger_doc.get("records") or []):
        r1 = idx + 3
        f_cls = sanitize_zero_override_prose(rec.get("failure_class") or "WORKFLOW_RUNTIME_FAIL")
        sev = sanitize_zero_override_prose(rec.get("severity") or "HIGH").upper()
        rc_nat = sanitize_zero_override_prose(rec.get("root_cause_nature") or "TRANSIENT_RUNTIME_EVENT")
        res_st = sanitize_zero_override_prose(rec.get("resolution_state") or "RESOLVED_VERIFIED")
        rows.append([
            sanitize_zero_override_prose(rec.get("failure_id") or f"FAIL-{idx + 1:03d}"),
            sanitize_zero_override_prose(rec.get("occurred_at_utc") or ""),
            f_cls if f_cls in FAILURE_CLASSES else "WORKFLOW_RUNTIME_FAIL",
            sanitize_zero_override_prose(rec.get("gate_or_rule_id") or ""),
            sev if sev in SEVERITY_LEVELS else "HIGH",
            sanitize_zero_override_prose(rec.get("target_repo") or ""),
            sanitize_zero_override_prose(rec.get("wave_or_layer") or "L0_CONTROL_PLANE"),
            sanitize_zero_override_prose(rec.get("actor_origin") or "AI_AGENT"),
            sanitize_zero_override_prose(rec.get("actor_handle") or ""),
            sanitize_zero_override_prose(rec.get("source_artifact_ref") or ""),
            sanitize_zero_override_prose(rec.get("evidence_url") or ""),
            sanitize_zero_override_prose(rec.get("exit_or_status_code") or ""),
            failure_recurrence_formula(r1),
            rc_nat if rc_nat in ROOT_CAUSE_NATURES else "TRANSIENT_RUNTIME_EVENT",
            failure_structural_alert_formula(r1),
            res_st if res_st in RESOLUTION_STATES else "RESOLVED_VERIFIED",
            round(float(rec.get("mttr_minutes") or 0.0), 1),
            sanitize_zero_override_prose(rec.get("linked_guardrail_id") or "NONE"),
        ])
    return rows


def build_execution_failures_validation_requests(sheet_id: int, row_count: int) -> list[dict[str, Any]]:
    end_r = max(25, int(row_count) + 20)
    reqs: list[dict[str, Any]] = [{"setDataValidation": {"range": {"sheetId": int(sheet_id), "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 18}}}]
    for col_i, vals in ((2, FAILURE_CLASSES), (4, SEVERITY_LEVELS), (7, ACTOR_ORIGINS), (13, ROOT_CAUSE_NATURES), (15, RESOLUTION_STATES)):
        rule = {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in vals]}, "strict": False, "showCustomUi": True}
        reqs.append({"setDataValidation": {"range": {"sheetId": int(sheet_id), "startRowIndex": 2, "endRowIndex": end_r, "startColumnIndex": col_i, "endColumnIndex": col_i + 1}, "rule": rule}})
    return reqs
