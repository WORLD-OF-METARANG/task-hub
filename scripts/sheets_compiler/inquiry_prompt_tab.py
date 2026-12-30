"""Tab 3 Builder — Inquiry_Prompt_Bench Q-01..Q-12, Dynamic B1/D1/F1, STEP_STAGE & Wave Context (<= 126 LOC)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

DECISION_ENUM = ["PENDING_HUMAN_REVIEW", "CONFIRMED", "DEEP_AUDIT_REQUIRED", "HOLD_WAVE"]
INQUIRY_TABLE_HEADERS = ["QUESTION_ID", "STEP_STAGE", "ARBITER_AND_LAW_CODES", "HIGH_VALUE_QUESTION_EN", "HIGH_VALUE_QUESTION_FA", "AUTO_WAVE_SIGNAL_CONTEXT", "HUMAN_DECISION", "ARCHITECT_CONSTRAINT_NOTES"]
_HUB_ROOT = Path(__file__).resolve().parents[2]
_SEQ_CLEAN = 'ARRAYFORMULA(IF(ISNUMBER(Remediation_Waves!B$3:B$200),TEXT(Remediation_Waves!B$3:B$200,"m/d"),Remediation_Waves!B$3:B$200))'
_WAVE_TELEM_SFX = '&" | DAO_Net="&IFERROR(SUMIFS(DAO_Prompt_Votes!L$3:L$200,DAO_Prompt_Votes!C$3:C$200,B$1),0)&" | EF_Fail="&IFERROR(SUMPRODUCT((LEN(Execution_Failures_Ledger!F$3:F$500)>0)*ISNUMBER(SEARCH(", "&Execution_Failures_Ledger!F$3:F$500&",",", "&D$1&","))),0)'

def load_inquiry_questions(hub_root: Path | None = None) -> list[tuple[str, str, str, str, str]]:
    p = (hub_root or _HUB_ROOT) / "ledger/inquiry_questions_bank.json"
    if p.is_file():
        doc = json.loads(p.read_text(encoding="utf-8"))
        qs = [(str(q["question_id"]), str(q["step_stage"]), str(q["arbiter_and_law_codes"]), str(q["question_en"]), str(q["question_fa"])) for q in (doc.get("questions") or []) if isinstance(q, dict) and q.get("question_id")]
        if qs: return qs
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
        ("Q-11", "11_TH04_OPEN_PR_CONFLICTS", "ALG-DAO-04 · TH-04 · PR-CONFLICT", "Are active TH-04 leases and conflicting open PRs audited and sequenced cleanly?", "آیا اجاره‌های فعال TH-04 و PRهای باز متداخل بدون تداخل تعیین‌تکلیف شده‌اند؟"),
        ("Q-12", "12_STAGE11_AND_DAO_VOTE", "GOV-STAGE-11 · AUD-05 · GOV-DAO-24H", "Is 2-stage GOV-STAGE-11 promotion and 24h DAO PROMPT_SHA256 vote verified?", "آیا ارتقای دو مرحله‌ای GOV-STAGE-11 و رای ۲۴ساعته DAO احراز شده است؟"),
    ]

def inquiry_b1_formula(fallback_wid: str = "ALL_WAVES_MERGED") -> str:
    safe_w = str(fallback_wid or "ALL_WAVES_MERGED").replace('"', "").strip() or "ALL_WAVES_MERGED"
    return f'=IFERROR(INDEX(FILTER(Remediation_Waves!A$3:A$200,Remediation_Waves!O$3:O$200<>"MERGED"),1),IFERROR(Remediation_Waves!A3,"{safe_w}"))'

def inquiry_step_stage_formula(r: int, base_stage: str) -> str:
    return f'=IF(A{r}="","",IF(G{r}="CONFIRMED","CONFIRMED · {base_stage}",IF(G{r}="HOLD_WAVE","HELD · {base_stage}",IF(G{r}="DEEP_AUDIT_REQUIRED","DEEP_AUDIT · {base_stage}","REVIEW · {base_stage}"))))'

def build_inquiry_formulas(q_count: int) -> tuple[str, str, int, int]:
    last_q, p_row = 3 + max(1, q_count), 6 + max(1, q_count)
    f_h1 = f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,"HELD_BY_ARCHITECT",IF(IFERROR(SUMIFS(DAO_Prompt_Votes!L$3:L$200,DAO_Prompt_Votes!C$3:C$200,B1),0)<0,"BLOCKED_BY_DAO_VETO",IF(COUNTIF(G4:G{last_q},"CONFIRMED")={q_count},"READY_FOR_EXECUTION",IF(IFERROR(SUMIFS(DAO_Prompt_Votes!L$3:L$200,DAO_Prompt_Votes!C$3:C$200,B1),0)>=18,"READY_DAO_FAST_TRACK","AWAITING_STEP_REVIEW"))))'
    f_prompt = (
        f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,"[WAVE HELD BY ARCHITECT] Resolve HOLD_WAVE items in G4:H{last_q} for "&B1&" ("&D1&") before execution.",'
        'TEXTJOIN(CHAR(10),TRUE,"ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0)","TARGET_WAVE: "&B1&" | COUPLED_REPOS: "&D1&" | MAX_PRIORITY_SCORE: "&F1&" | READINESS: "&H1,'
        f'"WAVE_TOPOLOGICAL_PR_LEDGER (SEQ | REPO | FINDINGS | TASK_UIDS):",IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER({_SEQ_CLEAN}&" | "&Remediation_Waves!E$3:E$200&" | "&Remediation_Waves!F$3:F$200&" | "&Remediation_Waves!G$3:G$200,Remediation_Waves!A$3:A$200=B$1)),"NO_WAVE_ROWS"),'
        f'"STEP_BY_STEP_HUMAN_INQUIRY_DECISIONS (Q-01..Q-{q_count:02d}):",TEXTJOIN(CHAR(10),TRUE,ARRAYFORMULA(A4:A{last_q}&" ["&B4:B{last_q}&"] decision="&G4:G{last_q}&IF(LEN(H4:H{last_q})>0," | note="&H4:H{last_q},"")))))'
    )
    return f_h1, f_prompt, last_q, p_row

def build_banner_and_baseline_formulas(last_q: int, c_r1: int) -> tuple[str, str]:
    f_c17 = f'=IF(Dashboard_Summary!$H$1="🇮🇷 IR","سنتزشده از "&B$1&" و گیت‌های Q-01..Q-"&COUNTA(A4:A{last_q})&" | آمادگی: "&H$1,"SYNTHESIZED_FROM_"&B$1&"_AND_Q01_Q"&COUNTA(A4:A{last_q})&" | READINESS="&H$1)'
    f_b19 = (
        '=TEXTJOIN(CHAR(10),TRUE,"ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0)",'
        f'"BASELINE_TARGET_WAVE: "&B$1&" | COUPLED_REPOS: "&D$1&" | MAX_PRIORITY_SCORE: "&F$1&" | DAO_VERDICT: "&D${c_r1}&" (units="&H${c_r1}&")",'
        '"BOT1001_AUTONOMOUS_DISPATCH: workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch | pr_responder: bot-1001-pr-responder.yml",'
        f'"TOPOLOGICAL_PR_PLAN (1 PR PER REPO, ZERO --admin, STRICT MERGE_SEQ):",IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER("  "&{_SEQ_CLEAN}&":"&Remediation_Waves!E$3:E$200&" | findings=["&Remediation_Waves!F$3:F$200&"] | uids=["&Remediation_Waves!G$3:G$200&"] | state="&Remediation_Waves!O$3:O$200,Remediation_Waves!A$3:A$200=B$1)),"  NO_WAVE_ROWS"),'
        f'"MANDATORY_"&COUNTA(A4:A{last_q})&"_STEP_GATES:",TEXTJOIN(CHAR(10),TRUE,ARRAYFORMULA("  "&A4:A{last_q}&" ["&B4:B{last_q}&"] ("&C4:C{last_q}&"): ENFORCE")))'
    )
    return f_c17, f_b19

def build_reactive_context_and_dao_formulas(c_r1: int = 21, c_r2: int = 22) -> tuple[list[str], list[Any], list[Any]]:
    bases = [
        (f'B$1&" ("&COUNTIF(Remediation_Waves!A$3:A$200,B$1)&" repos): "&TEXTJOIN(" -> ",TRUE,FILTER({_SEQ_CLEAN}&":"&Remediation_Waves!E$3:E$200,Remediation_Waves!A$3:A$200=B$1))&" | fleet="&Repo_Registry!B$2', "NO_WAVE"),
        ('"Findings: "&TEXTJOIN("; ",TRUE,FILTER(Remediation_Waves!F$3:F$200,Remediation_Waves!A$3:A$200=B$1))&" | UIDs: "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!G$3:G$200,Remediation_Waves!A$3:A$200=B$1))', "NO_FINDINGS"),
        ('"Wave "&B$1&" stages: "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$3:E$200&"="&Remediation_Waves!H$3:H$200,Remediation_Waves!A$3:A$200=B$1))', "NO_LEASES"),
        ('"AST & summary ("&B$1&"): "&TEXTJOIN(" || ",TRUE,FILTER(Remediation_Waves!E$3:E$200&": "&Remediation_Waves!J$3:J$200,Remediation_Waves!A$3:A$200=B$1))', "AST_LOCKED"),
        ('"Provider->Consumer DAG locked ("&B$1&"): "&D$1&" | max_score="&F$1', "DAG_LOCKED"),
        ('"Branches & BOT-1001 ("&B$1&"): "&TEXTJOIN("; ",TRUE,FILTER(Remediation_Waves!E$3:E$200&" ["&Remediation_Waves!D$3:D$200&"]",Remediation_Waves!A$3:A$200=B$1))', "STAGE11_READY"),
        ('"Isolated /tmp 17-tab check + AUD-04 + 0 SAST for "&B$1&" ("&D$1&")"', "AUD04_ENFORCED"),
        ('"Acyclic [skip ci] + HB-03 safe | CI rollup ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$3:E$200&"="&Remediation_Waves!K$3:K$200,Remediation_Waves!A$3:A$200=B$1))', "HB03_SAFE"),
        ('"5-Vault quorum ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$3:E$200&"="&Remediation_Waves!L$3:L$200&"/"&Remediation_Waves!O$3:O$200,Remediation_Waves!A$3:A$200=B$1))', "QUORUM_GATED"),
        ('"Remaining unmerged in "&B$1&": "&COUNTIFS(Remediation_Waves!A$3:A$200,B$1,Remediation_Waves!O$3:O$200,"<>MERGED")&"/"&COUNTIF(Remediation_Waves!A$3:A$200,B$1)', "0/0"),
        ('"Open PRs ("&B$1&"): "&TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$3:E$200&"->"&IF(LEN(Remediation_Waves!M$3:M$200)>0,Remediation_Waves!M$3:M$200,"NO_PR"),Remediation_Waves!A$3:A$200=B$1))', "NO_OPEN_PRS"),
        (f'"Wave "&B$1&" readiness="&H$1&" | DAO verdict="&D${c_r1}&" (dev+="&F${c_r1}&", total="&H${c_r1}&", voters="&H${c_r2}&")"', "DAO_PENDING"),
    ]
    col_f = [f'=IFERROR({expr}{_WAVE_TELEM_SFX},"{fb}")' for expr, fb in bases]
    dao_r1 = ["DAO_24H_PROMPT_VOTING_CARD", '="PROMPT-"&B$1', "DAO_VERDICT", f'=IF(LEN(B$1)=0,"PENDING_24H_DAO_VOTE",IF(OR(F{c_r1}<0,H{c_r1}<0),"BLOCKED_BY_DAO_IMPACT",IF(AND(F{c_r1}>=18,H{c_r1}>=18),"APPROVED_FAST_TRACK",IF(H{c_r2}>0,"IN_24H_VOTING_WINDOW","PENDING_24H_DAO_VOTE"))))', "DEV_PLUS_NET_UNITS", '=IFERROR(SUMIFS(DAO_Prompt_Votes!L$3:L$200,DAO_Prompt_Votes!C$3:C$200,B$1,DAO_Prompt_Votes!I$3:I$200,"<>L0*",DAO_Prompt_Votes!I$3:I$200,"<>L1*",DAO_Prompt_Votes!I$3:I$200,"<>L2*",DAO_Prompt_Votes!I$3:I$200,"<>L3*"),0)', "TOTAL_NET_UNITS", "=IFERROR(SUMIFS(DAO_Prompt_Votes!L$3:L$200,DAO_Prompt_Votes!C$3:C$200,B$1),0)"]
    dao_r2 = ["DAO_DISCUSSION_URL", '=IFERROR(INDEX(FILTER(DAO_Prompt_Votes!D$3:D$200,DAO_Prompt_Votes!C$3:C$200=B$1,LEN(DAO_Prompt_Votes!D$3:D$200)>0),1),"AWAITING_DISCUSSION_PUBLISH")', "EXPIRES_AT_UTC", '=IFERROR("VOTED@"&INDEX(FILTER(DAO_Prompt_Votes!M$3:M$200,DAO_Prompt_Votes!C$3:C$200=B$1,LEN(DAO_Prompt_Votes!M$3:M$200)>0),1)&" (+24h)","PENDING_24H_WINDOW")', "PROMPT_SHA256", f'=IF(H{c_r2}>0,"DAO_LOCKED:"&B$1&" ("&H{c_r2}&" voters)","PENDING_SHA256:"&B$1)', "VOTER_COUNT", '=IFERROR(COUNTIFS(DAO_Prompt_Votes!C$3:C$200,B$1,DAO_Prompt_Votes!K$3:K$200,"<>AWAITING_VOTES"),0)']
    return col_f, dao_r1, dao_r2

_DEFAULT_QS = load_inquiry_questions()
FORMULA_A2_BANNER = '=IF(Dashboard_Summary!$H$1="🇮🇷 IR","📊 BOT-1002-MONITOR | میز داوری ۱۲گانه پیش‌پرواز موج ("&B$1&") — وضعیت آمادگی: "&H$1&" | تغییر زبان از سلول H1 صفحه اول","📊 BOT-1002-MONITOR | 12-Step Wave Preflight Inquiry Workbench ("&B$1&") — Readiness: "&H$1&" | Toggle language via Page-1 H1")'
FORMULA_B1 = inquiry_b1_formula("GOV-WAVE-03")
FORMULA_D1 = '=IFERROR(TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E$3:E$200,Remediation_Waves!A$3:A$200=B1)),IFERROR(Remediation_Waves!E3,"NONE"))'
FORMULA_F1 = "=IFERROR(MAX(FILTER(Remediation_Waves!C$3:C$200,Remediation_Waves!A$3:A$200=B1)),IFERROR(Remediation_Waves!C2,0))"
FORMULA_H1, FORMULA_LIVE_PROMPT, LAST_Q_ROW_1IDX, PROMPT_ROW_1IDX = build_inquiry_formulas(len(_DEFAULT_QS))
FORMULA_B16 = FORMULA_LIVE_PROMPT
FORMULA_C17, FORMULA_B19 = build_banner_and_baseline_formulas(LAST_Q_ROW_1IDX, PROMPT_ROW_1IDX + 3)
_DEF_COL_F, _DEF_DAO_R1, _DEF_DAO_R2 = build_reactive_context_and_dao_formulas(PROMPT_ROW_1IDX + 3, PROMPT_ROW_1IDX + 4)
_DEF_STEP_FORMULAS = [inquiry_step_stage_formula(4 + i, stg) for i, (_, stg, *_) in enumerate(_DEFAULT_QS)]
_B1_VARIANTS = [inquiry_b1_formula(w) for w in ("ALL_WAVES_MERGED", *(f"GOV-WAVE-{i:02d}" for i in range(1, 15)), *(f"WAVE-{i:02d}" for i in range(1, 30)))]
INQUIRY_SEALED_FORMULAS: frozenset[str] = frozenset({FORMULA_A2_BANNER, *_B1_VARIANTS, FORMULA_D1, FORMULA_F1, FORMULA_H1, FORMULA_LIVE_PROMPT, FORMULA_C17, FORMULA_B19, *_DEF_COL_F, *_DEF_STEP_FORMULAS} | {str(x) for x in (_DEF_DAO_R1 + _DEF_DAO_R2) if str(x).startswith("=")})

def build_inquiry_prompt_bench_rows(
    reconciled: dict[str, Any], wave_rows: list[list[Any]], dao_votes_doc: dict[str, Any] | None = None,
    hub_root: Path | None = None, preflight: dict[str, Any] | None = None,
) -> list[list[Any]]:
    _ = (wave_rows, dao_votes_doc, preflight)
    questions = load_inquiry_questions(hub_root)
    f_h1, f_prompt, last_q, p_row = build_inquiry_formulas(len(questions))
    f_c17, f_b19 = build_banner_and_baseline_formulas(last_q, p_row + 3)
    col_f, dao_r1, dao_r2 = build_reactive_context_and_dao_formulas(p_row + 3, p_row + 4)
    waves = (reconciled or {}).get("waves") or []
    top_w = str((waves[0] if waves else {}).get("wave_id") or "GOV-WAVE-03")
    grid: list[list[Any]] = [["ACTIVE_TARGET_WAVE", inquiry_b1_formula(top_w), "COUPLED_REPOS", FORMULA_D1, "MAX_PRIORITY_SCORE", FORMULA_F1, "INQUIRY_READINESS", f_h1], [FORMULA_A2_BANNER, *[""] * 7], INQUIRY_TABLE_HEADERS[:]]
    for idx, (qid, stg, laws, q_en, q_fa) in enumerate(questions):
        grid.append([qid, inquiry_step_stage_formula(4 + idx, stg), laws, q_en, q_fa, col_f[idx] if idx < len(col_f) else col_f[-1], "PENDING_HUMAN_REVIEW", ""])
    grid.extend([[""] * 8, ["GENERATED_EXECUTION_PROMPT_BELOW_INQUIRY", "LIVE_STEP_BY_STEP_ANTIGRAVITY_PROMPT", f_c17, "", "", "", "", ""], ["LIVE_SYNTHESIZED_PROMPT", f_prompt, "", "", "", "", "", ""], ["BASELINE_WAVE01_PROMPT", f_b19, "", "", "", "", "", ""], [""] * 8, dao_r1, dao_r2])
    return grid
