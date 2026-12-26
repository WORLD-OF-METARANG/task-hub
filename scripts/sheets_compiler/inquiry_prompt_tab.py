"""Tab 2 Builder — Inquiry_Prompt_Bench Step-by-Step Questions Table + Live Synthesized Prompt (<= 110 LOC)."""
from __future__ import annotations

from typing import Any

DECISION_ENUM = ["PENDING_HUMAN_REVIEW", "CONFIRMED", "DEEP_AUDIT_REQUIRED", "HOLD_WAVE"]
INQUIRY_TABLE_HEADERS = [
    "QUESTION_ID", "STEP_STAGE", "ARBITER_AND_LAW_CODES", "HIGH_VALUE_QUESTION_EN",
    "HIGH_VALUE_QUESTION_FA", "AUTO_WAVE_SIGNAL_CONTEXT", "HUMAN_DECISION", "ARCHITECT_CONSTRAINT_NOTES",
]
FORMULA_D1 = '=IFERROR(TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E2:E200,Remediation_Waves!A2:A200=B1)),"NONE")'
FORMULA_F1 = "=IFERROR(MAX(FILTER(Remediation_Waves!C2:C200,Remediation_Waves!A2:A200=B1)),0)"
FORMULA_H1 = '=IF(COUNTIF(G4:G13,"HOLD_WAVE")>0,"HELD_BY_ARCHITECT",IF(COUNTIF(G4:G13,"CONFIRMED")=10,"READY_FOR_EXECUTION","AWAITING_STEP_REVIEW"))'
FORMULA_B16 = (
    '=IF(COUNTIF(G4:G13,"HOLD_WAVE")>0,'
    '"[WAVE HELD BY ARCHITECT] Resolve HOLD_WAVE items in G4:H13 for "&B1&" ("&D1&") before execution.",'
    'TEXTJOIN(CHAR(10),TRUE,'
    '"ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0 | Operator Citizen-ID: HM-2000001)",'
    '"TARGET_WAVE: "&B1&" | COUPLED_REPOS: "&D1&" | MAX_PRIORITY_SCORE: "&F1&" | READINESS: "&H1,'
    '"WAVE_TOPOLOGICAL_PR_LEDGER (SEQ | REPO | FINDINGS | TASK_UIDS):",'
    'IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER(Remediation_Waves!B2:B200&" | "&Remediation_Waves!E2:E200&" | "&Remediation_Waves!F2:F200&" | "&Remediation_Waves!G2:G200,Remediation_Waves!A2:A200=B1)),"NO_WAVE_ROWS"),'
    '"STEP_BY_STEP_HUMAN_INQUIRY_DECISIONS (Q-01..Q-10):",'
    'TEXTJOIN(CHAR(10),TRUE,ARRAYFORMULA(A4:A13&" ["&B4:B13&"] decision="&G4:G13&IF(LEN(H4:H13)>0," | note="&H4:H13,"")))))'
)

_QUESTIONS: list[tuple[str, str, str, str, str]] = [
    ("Q-01", "01_WAVE_SCOPE", "AE-HC-02 · TOPO-DAG", "Are the 2-3 coupled wave repositories and upstream-to-downstream topological MERGE_SEQ (1/3..3/3) confirmed?", "آیا دامنه موج ۲ تا ۳ مخزنی و ترتیب ادغام توپولوژیک از بالادست به پایین‌دست (MERGE_SEQ) تایید است؟"),
    ("Q-02", "02_BUGFIRST_UIDS", "GOV-BUGFIRST-16 · TH-01", "Does every finding map 1:1 to a registered Task-UID & Closes #<issue> without prematurely closing multi-finding umbrellas?", "آیا هر یافته نگاشت ۱:۱ به Task-UID و Closes #<issue> دارد بدون آنکه ایشوهای چتری زودهنگام بسته شوند؟"),
    ("Q-03", "03_LEASES_MILESTONES", "ALG-DAO-04 · TH-04 · GOV-MILESTONE-18", "Are active TH-04 MR-RCA-* priority leases and MILE-* milestone locks reconciled cleanly across target repos?", "آیا اجاره‌های اولویت‌دار فعال TH-04 (MR-RCA-*) و قفل‌های مایلستون MILE-* تعیین‌تکلیف شده‌اند؟"),
    ("Q-04", "04_AST_MODULAR_CAPS", "CG-ALGO-01 · AE-MOD-01", "Are all cataloged AST-locked functions preserved untouched and per-directory LOC caps enforced?", "آیا تمام توابع قفل‌شده AST دست‌نخورده مانده و سقف خطوط کد دایرکتوری (AE-MOD-01) رعایت می‌شود؟"),
    ("Q-05", "05_CONSUMER_ARBITER", "ALG-DAO-05 · CONS-01", "Are downstream consumer contracts (ABI/Proto/OpenAPI/SDK/DTO) backward-compatible or paired with LOCKSTEP_READY PRs?", "آیا قراردادهای مصرف‌کنندگان پایین‌دست سازگار با قبل هستند یا با PRهای همگام LOCKSTEP_READY جفت شده‌اند؟"),
    ("Q-06", "06_DOMAIN_GATES_TPL", "GOV-TEAMS-17 · GOV-STAGE-11", "Are domain specialist gates, branch targets (main vs staging), and canonical task-hub issue/PR forms aligned?", "آیا گیت‌های تخصصی دامنه، شاخه مقصد (GOV-STAGE-11) و فرم‌های استاندارد task-hub هم‌تراز هستند؟"),
    ("Q-07", "07_ISOLATED_SAST", "AUD-01 · AUD-04 · SEC-SAST", "Are isolated /tmp runner tests, AUD-04 negative tamper tests, Semgrep SAST, and Gitleaks (0 secrets) mandatory?", "آیا تست ایزوله /tmp، تست منفی AUD-04، اسکن SAST و عدم افشای رازها (Gitleaks=0) الزام شده‌اند؟"),
    ("Q-08", "08_ACYCLIC_HB03", "HB-03 · GOV-EDGE-08", "Are acyclic workflow triggers (0 webhook loops) and HB-03 fault-isolated API error handling guaranteed?", "آیا گراف بدون حلقه ورک‌فلوها و ایزوله‌سازی خطا برای پایداری HB-03 تضمین شده است؟"),
    ("Q-09", "09_FIVE_VAULT_MERGE", "5-VAULT · ALG-XP-02", "Must live checkbox merge enforce 5-Vault + Consumer quorum, 5 constitutional gates, bot APPROVED, and mergeable_state=='clean'?", "آیا ادغام چک‌باکسی ملزم به حدنصاب ۵ داور + مصرف‌کننده، ۵ گیت اصلی، تایید بات و mergeable_state=='clean' است؟"),
    ("Q-10", "10_POSTMERGE_RESCORE", "RCA-INV-04 · GAP-GOV-03", "Will post-merge settlement verify upstream main CI green and run reconcile_forensic_bug_closures.py before next step?", "آیا پس از هر ادغام، سبز بودن CI شاخه main بالادست و بازمحاسبه خودکار شیت قبل از گام بعدی اجرا می‌شود؟"),
]


def _compile_baseline_prompt(top_wave: dict[str, Any], wave_rows: list[list[Any]]) -> str:
    wid = str(top_wave.get("wave_id") or "WAVE-01")
    repos = ", ".join(top_wave.get("repos") or [])
    score = top_wave.get("max_criticality_score", 0)
    slice_lines = [
        f"  {r[1]} | {r[4]} | findings=[{r[5]}] | uids=[{r[6]}]"
        for r in wave_rows if r and r[0] == wid
    ]
    q_lines = [f"  {qid} [{stg}] ({laws}): ENFORCE" for qid, stg, laws, _, _ in _QUESTIONS]
    return "\n".join([
        "ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0 | Citizen-ID: HM-2000001)",
        f"BASELINE_TARGET_WAVE: {wid} | COUPLED_REPOS: {repos} | MAX_PRIORITY_SCORE: {score}",
        "TOPOLOGICAL_PR_PLAN (1 PR PER REPO, ZERO --admin, STRICT MERGE_SEQ):",
        *slice_lines,
        "MANDATORY_10_STEP_GATES:",
        *q_lines,
    ])


def build_inquiry_prompt_bench_rows(
    reconciled: dict[str, Any], wave_rows: list[list[Any]]
) -> list[list[Any]]:
    waves = reconciled.get("waves") or []
    leases = reconciled.get("active_leases_by_repo") or {}
    top = waves[0] if waves else {"wave_id": "WAVE-01", "repos": [], "max_criticality_score": 0, "open_findings_count": 0, "official_task_uids": []}
    top_repos = list(top.get("repos") or [])
    lease_ctx = ", ".join(f"{r}:{','.join(leases[r])}" for r in top_repos if r in leases) or "none"
    ctxs = [
        f"{top['wave_id']} ({len(top_repos)} repos): {' -> '.join(top_repos)} ({len(waves)} total waves)",
        f"{top['open_findings_count']} open signals; Task-UIDs: {', '.join((top.get('official_task_uids') or [])[:5])}",
        f"Active TH-04 leases in {top['wave_id']}: {lease_ctx}",
        "9 task-hub + org cataloged AST locks; strict AE-MOD-01 per-dir LOC caps",
        f"Provider->Consumer DAG order locked for {', '.join(top_repos)}",
        "GOV-STAGE-11 branch targets + canonical task-hub forms enforced",
        "Isolated /tmp determinism + AUD-04 negative tests + 0 Semgrep/Gitleaks",
        "Acyclic [skip ci] commits + 0 telemetry workflow dispatches + HB-03 safe",
        "Live 5-Vault + Consumer arbiters + 5 gates + mergeable_state=='clean'",
        "Upstream main 0 failed checks + reconcile_forensic_bug_closures.py rescore",
    ]
    grid: list[list[Any]] = [
        ["ACTIVE_TARGET_WAVE", str(top["wave_id"]), "COUPLED_REPOS", FORMULA_D1, "MAX_PRIORITY_SCORE", FORMULA_F1, "INQUIRY_READINESS", FORMULA_H1],
        [""] * 8,
        INQUIRY_TABLE_HEADERS[:],
    ]
    for idx, (qid, stg, laws, q_en, q_fa) in enumerate(_QUESTIONS):
        grid.append([qid, stg, laws, q_en, q_fa, ctxs[idx], "PENDING_HUMAN_REVIEW", ""])
    grid.extend([
        [""] * 8,
        ["GENERATED_EXECUTION_PROMPT_BELOW_INQUIRY", "LIVE_STEP_BY_STEP_ANTIGRAVITY_PROMPT", "SYNTHESIZED_FROM_B1_AND_Q01_Q10", "", "", "", "", ""],
        ["LIVE_SYNTHESIZED_PROMPT", FORMULA_B16, "", "", "", "", "", ""],
        ["BASELINE_WAVE01_PROMPT", _compile_baseline_prompt(top, wave_rows), "", "", "", "", "", ""],
    ])
    return grid
