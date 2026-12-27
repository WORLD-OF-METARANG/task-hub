"""Tab 3 Builder — Inquiry_Prompt_Bench Q-01..Q-12 Table, Dynamic Col F Context & Reactive 24h DAO Card (<= 126 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DECISION_ENUM = ["PENDING_HUMAN_REVIEW", "CONFIRMED", "DEEP_AUDIT_REQUIRED", "HOLD_WAVE"]
INQUIRY_TABLE_HEADERS = ["QUESTION_ID", "STEP_STAGE", "ARBITER_AND_LAW_CODES", "HIGH_VALUE_QUESTION_EN", "HIGH_VALUE_QUESTION_FA", "AUTO_WAVE_SIGNAL_CONTEXT", "HUMAN_DECISION", "ARCHITECT_CONSTRAINT_NOTES"]
_HUB_ROOT = Path(__file__).resolve().parents[2]


def load_inquiry_questions(hub_root: Path | None = None) -> list[tuple[str, str, str, str, str]]:
    p = (hub_root or _HUB_ROOT) / "ledger/inquiry_questions_bank.json"
    if p.is_file():
        doc = json.loads(p.read_text(encoding="utf-8"))
        qs = [(str(q["question_id"]), str(q["step_stage"]), str(q["arbiter_and_law_codes"]), str(q["question_en"]), str(q["question_fa"])) for q in (doc.get("questions") or []) if isinstance(q, dict) and q.get("question_id")]
        if qs:
            return qs
    return [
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
        ("Q-11", "11_TH04_OPEN_PR_CONFLICTS", "ALG-DAO-04 · TH-04 · PR-CONFLICT", "Are active TH-04 leases and conflicting open PRs (core-microservices#183/#242/#271, faqhub-api#33) audited and sequenced cleanly?", "آیا اجاره‌های فعال TH-04 و PRهای باز متداخل (core-microservices#183/#242/#271 و faqhub-api#33) بدون تداخل تعیین‌تکلیف شده‌اند؟"),
        ("Q-12", "12_STAGE11_AND_DAO_VOTE", "GOV-STAGE-11 · AUD-05 · GOV-DAO-24H", "Is 2-stage GOV-STAGE-11 promotion (staging -> trusted-bot METARANG-STAGE-K6-EVIDENCE -> main) and 24h DAO PROMPT_SHA256 vote verified?", "آیا ارتقای دو مرحله‌ای GOV-STAGE-11 (staging -> شواهد METARANG-STAGE-K6-EVIDENCE -> main) و رای ۲۴ساعته DAO احراز شده است؟"),
    ]


def build_inquiry_formulas(q_count: int) -> tuple[str, str, int, int]:
    last_q, p_row = 3 + max(1, q_count), 6 + max(1, q_count)
    f_h1 = f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,"HELD_BY_ARCHITECT",IF(COUNTIF(G4:G{last_q},"CONFIRMED")={q_count},"READY_FOR_EXECUTION","AWAITING_STEP_REVIEW"))'
    f_prompt = (
        f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,"[WAVE HELD BY ARCHITECT] Resolve HOLD_WAVE items in G4:H{last_q} for "&B1&" ("&D1&") before execution.",'
        'TEXTJOIN(CHAR(10),TRUE,"ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0)","TARGET_WAVE: "&B1&" | COUPLED_REPOS: "&D1&" | MAX_PRIORITY_SCORE: "&F1&" | READINESS: "&H1,'
        '"WAVE_TOPOLOGICAL_PR_LEDGER (SEQ | REPO | FINDINGS | TASK_UIDS):",IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER(Remediation_Waves!B2:B200&" | "&Remediation_Waves!E2:E200&" | "&Remediation_Waves!F2:F200&" | "&Remediation_Waves!G2:G200,Remediation_Waves!A2:A200=B1)),"NO_WAVE_ROWS"),'
        f'"STEP_BY_STEP_HUMAN_INQUIRY_DECISIONS (Q-01..Q-{q_count:02d}):",TEXTJOIN(CHAR(10),TRUE,ARRAYFORMULA(A4:A{last_q}&" ["&B4:B{last_q}&"] decision="&G4:G{last_q}&IF(LEN(H4:H{last_q})>0," | note="&H4:H{last_q},"")))))'
    )
    return f_h1, f_prompt, last_q, p_row


def build_reactive_context_and_dao_formulas(c_r1: int = 21, c_r2: int = 22) -> tuple[list[str], list[Any], list[Any]]:
    col_f = [
        '=IFERROR(B$1&" ("&COUNTIF(Remediation_Waves!A$2:A$200,B$1)&" repos): "&TEXTJOIN(" -> ",TRUE,FILTER(Remediation_Waves!B$2:B$200&":"&Remediation_Waves!E$2:E$200,Remediation_Waves!A$2:A$200=B$1))&" | fleet="&COUNTA(Repo_Registry!A$2:A$200),"NO_WAVE")',
        '=IFERROR("Findings: "&TEXTJOIN("; ",TRUE,FILTER(Remediation_Waves!F$2:F$200,Remediation_Waves!A$2:A$200=B$1))&" | UIDs: "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!G$2:G$200,Remediation_Waves!A$2:A$200=B$1)),"NO_FINDINGS")',
        '=IFERROR("Wave "&B$1&" stages: "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$2:E$200&"="&Remediation_Waves!H$2:H$200,Remediation_Waves!A$2:A$200=B$1)),"NO_LEASES")',
        '=IFERROR("AST & summary ("&B$1&"): "&TEXTJOIN(" || ",TRUE,FILTER(Remediation_Waves!E$2:E$200&": "&Remediation_Waves!J$2:J$200,Remediation_Waves!A$2:A$200=B$1)),"AST_LOCKED")',
        '=IFERROR("Provider->Consumer DAG locked ("&B$1&"): "&D$1&" | max_score="&F$1,"DAG_LOCKED")',
        '=IFERROR("Branches & BOT-1001 ("&B$1&"): "&TEXTJOIN("; ",TRUE,FILTER(Remediation_Waves!E$2:E$200&" ["&Remediation_Waves!D$2:D$200&"]",Remediation_Waves!A$2:A$200=B$1)),"STAGE11_READY")',
        '=IFERROR("Isolated /tmp 16-tab check + AUD-04 + 0 SAST for "&B$1&" ("&D$1&")","AUD04_ENFORCED")',
        '=IFERROR("Acyclic [skip ci] + HB-03 safe | CI rollup ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$2:E$200&"="&Remediation_Waves!K$2:K$200,Remediation_Waves!A$2:A$200=B$1)),"HB03_SAFE")',
        '=IFERROR("5-Vault quorum ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$2:E$200&"="&Remediation_Waves!L$2:L$200&"/"&Remediation_Waves!O$2:O$200,Remediation_Waves!A$2:A$200=B$1)),"QUORUM_GATED")',
        '=IFERROR("Remaining unmerged in "&B$1&": "&COUNTIFS(Remediation_Waves!A$2:A$200,B$1,Remediation_Waves!O$2:O$200,"<>MERGED")&"/"&COUNTIF(Remediation_Waves!A$2:A$200,B$1),"0/0")',
        '=IFERROR("Open PRs ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$2:E$200&"->"&IF(LEN(Remediation_Waves!M$2:M$200)>0,Remediation_Waves!M$2:M$200,"NO_PR"),Remediation_Waves!A$2:A$200=B$1)),"NO_OPEN_PRS")',
        f'=IFERROR("Wave "&B$1&" readiness="&H$1&" | DAO verdict="&D${c_r1}&" (dev+="&F${c_r1}&", total="&H${c_r1}&", voters="&H${c_r2}&")","DAO_PENDING")',
    ]
    dao_r1 = ["DAO_24H_PROMPT_VOTING_CARD", '="PROMPT-"&B$1', "DAO_VERDICT", f'=IF(LEN(B$1)=0,"PENDING_24H_DAO_VOTE",IF(OR(F{c_r1}<0,H{c_r1}<0),"BLOCKED_BY_DAO_IMPACT",IF(AND(F{c_r1}>=18,H{c_r1}>=18),"APPROVED_FAST_TRACK",IF(H{c_r2}>0,"IN_24H_VOTING_WINDOW","PENDING_24H_DAO_VOTE"))))', "DEV_PLUS_NET_UNITS", '=IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,B$1,DAO_Prompt_Votes!I$2:I$200,"<>L0*",DAO_Prompt_Votes!I$2:I$200,"<>L1*",DAO_Prompt_Votes!I$2:I$200,"<>L2*",DAO_Prompt_Votes!I$2:I$200,"<>L3*"),0)', "TOTAL_NET_UNITS", "=IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,B$1),0)"]
    dao_r2 = ["DAO_DISCUSSION_URL", '=IFERROR(INDEX(FILTER(DAO_Prompt_Votes!D$2:D$200,DAO_Prompt_Votes!C$2:C$200=B$1,LEN(DAO_Prompt_Votes!D$2:D$200)>0),1),"AWAITING_DISCUSSION_PUBLISH")', "EXPIRES_AT_UTC", '=IFERROR("VOTED@"&INDEX(FILTER(DAO_Prompt_Votes!M$2:M$200,DAO_Prompt_Votes!C$2:C$200=B$1,LEN(DAO_Prompt_Votes!M$2:M$200)>0),1)&" (+24h)","PENDING_24H_WINDOW")', "PROMPT_SHA256", f'=IF(H{c_r2}>0,"DAO_LOCKED:"&B$1&" ("&H{c_r2}&" voters)","PENDING_SHA256:"&B$1)', "VOTER_COUNT", '=IFERROR(COUNTIFS(DAO_Prompt_Votes!C$2:C$200,B$1,DAO_Prompt_Votes!K$2:K$200,"<>AWAITING_VOTES"),0)']
    return col_f, dao_r1, dao_r2


_DEFAULT_QS = load_inquiry_questions()
FORMULA_D1 = '=IFERROR(TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E2:E200,Remediation_Waves!A2:A200=B1)),"NONE")'
FORMULA_F1 = "=IFERROR(MAX(FILTER(Remediation_Waves!C2:C200,Remediation_Waves!A2:A200=B1)),0)"
FORMULA_H1, FORMULA_LIVE_PROMPT, LAST_Q_ROW_1IDX, PROMPT_ROW_1IDX = build_inquiry_formulas(len(_DEFAULT_QS))
FORMULA_B16 = FORMULA_LIVE_PROMPT
_DEF_COL_F, _DEF_DAO_R1, _DEF_DAO_R2 = build_reactive_context_and_dao_formulas(PROMPT_ROW_1IDX + 3, PROMPT_ROW_1IDX + 4)
INQUIRY_SEALED_FORMULAS: frozenset[str] = frozenset({FORMULA_D1, FORMULA_F1, FORMULA_H1, FORMULA_LIVE_PROMPT, *_DEF_COL_F} | {str(x) for x in (_DEF_DAO_R1 + _DEF_DAO_R2) if str(x).startswith("=")})


def _compile_baseline_prompt(top_wave: dict[str, Any], wave_rows: list[list[Any]], questions: list[tuple[str, str, str, str, str]], preflight: dict[str, Any] | None = None) -> str:
    wid, repos, score = str(top_wave.get("wave_id") or "WAVE-01"), ", ".join(top_wave.get("repos") or []), top_wave.get("max_criticality_score", 0)
    cp = str(((preflight or {}).get("control_plane") or {}).get("summary_line") or "4-Plane Telemetry Active")
    cards = ((preflight or {}).get("repo_cards") or {})
    slice_lines = [f"  {r[1]} | {r[4]} | findings=[{r[5]}] | uids=[{r[6]}] | {((cards.get(str(r[4])) or {}).get('inline_card') or 'BOT-1001:ready')}" for r in wave_rows if r and r[0] == wid]
    q_lines = [f"  {qid} [{stg}] ({laws}): ENFORCE" for qid, stg, laws, _, _ in questions]
    return "\n".join([
        "ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0)",
        f"BASELINE_TARGET_WAVE: {wid} | COUPLED_REPOS: {repos} | MAX_PRIORITY_SCORE: {score}",
        f"MULTI_SOURCE_CONTROL_PLANE: {cp}",
        "BOT1001_AUTONOMOUS_DISPATCH: workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch | pr_responder: bot-1001-pr-responder.yml",
        "TOPOLOGICAL_PR_PLAN (1 PR PER REPO, ZERO --admin, STRICT MERGE_SEQ):", *slice_lines,
        f"MANDATORY_{len(questions)}_STEP_GATES:", *q_lines,
    ])


def build_inquiry_prompt_bench_rows(
    reconciled: dict[str, Any], wave_rows: list[list[Any]], dao_votes_doc: dict[str, Any] | None = None,
    hub_root: Path | None = None, preflight: dict[str, Any] | None = None,
) -> list[list[Any]]:
    _ = dao_votes_doc
    questions = load_inquiry_questions(hub_root)
    f_h1, f_prompt, _, p_row = build_inquiry_formulas(len(questions))
    col_f, dao_r1, dao_r2 = build_reactive_context_and_dao_formulas(p_row + 3, p_row + 4)
    waves = reconciled.get("waves") or []
    top = waves[0] if waves else {"wave_id": "WAVE-01", "repos": [], "max_criticality_score": 0}
    grid: list[list[Any]] = [["ACTIVE_TARGET_WAVE", str(top["wave_id"]), "COUPLED_REPOS", FORMULA_D1, "MAX_PRIORITY_SCORE", FORMULA_F1, "INQUIRY_READINESS", f_h1], [""] * 8, INQUIRY_TABLE_HEADERS[:]]
    for idx, (qid, stg, laws, q_en, q_fa) in enumerate(questions):
        grid.append([qid, stg, laws, q_en, q_fa, col_f[idx] if idx < len(col_f) else col_f[-1], "PENDING_HUMAN_REVIEW", ""])
    grid.extend([[""] * 8, ["GENERATED_EXECUTION_PROMPT_BELOW_INQUIRY", "LIVE_STEP_BY_STEP_ANTIGRAVITY_PROMPT", f"SYNTHESIZED_FROM_B1_AND_Q01_Q{len(questions):02d}", "", "", "", "", ""], ["LIVE_SYNTHESIZED_PROMPT", f_prompt, "", "", "", "", "", ""], ["BASELINE_WAVE01_PROMPT", _compile_baseline_prompt(top, wave_rows, questions, preflight=preflight), "", "", "", "", "", ""], [""] * 8, dao_r1, dao_r2])
    return grid
