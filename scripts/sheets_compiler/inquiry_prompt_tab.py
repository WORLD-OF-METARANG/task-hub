"""Tab 3 Builder — Inquiry_Prompt_Bench Q-01..Q-12 Table, Dynamic Prompt & 24h DAO Tally Card (<= 122 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DECISION_ENUM = ["PENDING_HUMAN_REVIEW", "CONFIRMED", "DEEP_AUDIT_REQUIRED", "HOLD_WAVE"]
INQUIRY_TABLE_HEADERS = [
    "QUESTION_ID", "STEP_STAGE", "ARBITER_AND_LAW_CODES", "HIGH_VALUE_QUESTION_EN",
    "HIGH_VALUE_QUESTION_FA", "AUTO_WAVE_SIGNAL_CONTEXT", "HUMAN_DECISION", "ARCHITECT_CONSTRAINT_NOTES",
]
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
    last_q = 3 + max(1, q_count)
    p_row = last_q + 3
    f_h1 = f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,"HELD_BY_ARCHITECT",IF(COUNTIF(G4:G{last_q},"CONFIRMED")={q_count},"READY_FOR_EXECUTION","AWAITING_STEP_REVIEW"))'
    f_prompt = (
        f'=IF(COUNTIF(G4:G{last_q},"HOLD_WAVE")>0,'
        f'"[WAVE HELD BY ARCHITECT] Resolve HOLD_WAVE items in G4:H{last_q} for "&B1&" ("&D1&") before execution.",'
        'TEXTJOIN(CHAR(10),TRUE,'
        '"ROLE: Decentralized Wave Remediation Architect (Constitution v2.9.0)",'
        '"TARGET_WAVE: "&B1&" | COUPLED_REPOS: "&D1&" | MAX_PRIORITY_SCORE: "&F1&" | READINESS: "&H1,'
        '"WAVE_TOPOLOGICAL_PR_LEDGER (SEQ | REPO | FINDINGS | TASK_UIDS):",'
        'IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER(Remediation_Waves!B2:B200&" | "&Remediation_Waves!E2:E200&" | "&Remediation_Waves!F2:F200&" | "&Remediation_Waves!G2:G200,Remediation_Waves!A2:A200=B1)),"NO_WAVE_ROWS"),'
        f'"STEP_BY_STEP_HUMAN_INQUIRY_DECISIONS (Q-01..Q-{q_count:02d}):",'
        f'TEXTJOIN(CHAR(10),TRUE,ARRAYFORMULA(A4:A{last_q}&" ["&B4:B{last_q}&"] decision="&G4:G{last_q}&IF(LEN(H4:H{last_q})>0," | note="&H4:H{last_q},"")))))'
    )
    return f_h1, f_prompt, last_q, p_row


_DEFAULT_QS = load_inquiry_questions()
FORMULA_D1 = '=IFERROR(TEXTJOIN(", ",TRUE,FILTER(Remediation_Waves!E2:E200,Remediation_Waves!A2:A200=B1)),"NONE")'
FORMULA_F1 = "=IFERROR(MAX(FILTER(Remediation_Waves!C2:C200,Remediation_Waves!A2:A200=B1)),0)"
FORMULA_H1, FORMULA_LIVE_PROMPT, LAST_Q_ROW_1IDX, PROMPT_ROW_1IDX = build_inquiry_formulas(len(_DEFAULT_QS))
FORMULA_B16 = FORMULA_LIVE_PROMPT  # Backward-compatible export alias (REV-05)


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
    questions = load_inquiry_questions(hub_root)
    f_h1, f_prompt, _, _ = build_inquiry_formulas(len(questions))
    waves, leases = (reconciled.get("waves") or []), (reconciled.get("active_leases_by_repo") or {})
    top = waves[0] if waves else {"wave_id": "WAVE-01", "repos": [], "max_criticality_score": 0, "open_findings_count": 0, "official_task_uids": []}
    top_repos = list(top.get("repos") or [])
    lease_ctx = ", ".join(f"{r}:{','.join(leases[r])}" for r in top_repos if r in leases) or "none"
    dao_p = (((dao_votes_doc or {}).get("prompts") or {}).get(str(top["wave_id"])) or {}) if isinstance((dao_votes_doc or {}).get("prompts"), dict) else {}
    dao_verdict = str(dao_p.get("verdict") or "PENDING_24H_DAO_VOTE")
    cards = ((preflight or {}).get("repo_cards") or {})
    cp_line = str(((preflight or {}).get("control_plane") or {}).get("summary_line") or "GitHub+Cloudflare+Google+CitizenAPI")
    st11_ctx = ", ".join(f"{r}->{(cards.get(r) or {}).get('gov_stage_11_flow', 'direct->main')}" for r in top_repos) or "direct->main"
    ast_ctx = "; ".join(f"{r}:{','.join((cards.get(r) or {}).get('ast_locked_symbols', [])[:2]) or '0-locks'}" for r in top_repos) or "9 task-hub + org AST locks"
    base_ctxs = [
        f"{top['wave_id']} ({len(top_repos)} repos): {' -> '.join(top_repos)} ({len(waves)} waves) | {cp_line}",
        f"{top['open_findings_count']} open signals; Task-UIDs: {', '.join((top.get('official_task_uids') or [])[:5])}",
        f"Active TH-04 leases in {top['wave_id']}: {lease_ctx}",
        f"AST locks ({ast_ctx}); strict AE-MOD-01 per-dir LOC caps enforced",
        f"Provider->Consumer DAG order locked for {', '.join(top_repos)}",
        f"GOV-STAGE-11 targets ({st11_ctx}) | workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch",
        "Isolated /tmp 16-tab determinism + AUD-04 negative tests + 0 Semgrep/Gitleaks",
        "Acyclic [skip ci] commits + 0 telemetry workflow dispatches + HB-03 safe",
        "Live 5-Vault + Consumer arbiters + 5 gates + mergeable_state=='clean'",
        "Upstream main 0 failed checks + reconcile_forensic_bug_closures.py rescore",
        f"TH-04 & open PR conflict check ({lease_ctx}; core-microservices#242,#271, faqhub-api#33)",
        f"GOV-STAGE-11 ({st11_ctx}) & 24h DAO verdict={dao_verdict}",
    ]
    grid: list[list[Any]] = [["ACTIVE_TARGET_WAVE", str(top["wave_id"]), "COUPLED_REPOS", FORMULA_D1, "MAX_PRIORITY_SCORE", FORMULA_F1, "INQUIRY_READINESS", f_h1], [""] * 8, INQUIRY_TABLE_HEADERS[:]]
    for idx, (qid, stg, laws, q_en, q_fa) in enumerate(questions):
        grid.append([qid, stg, laws, q_en, q_fa, base_ctxs[idx] if idx < len(base_ctxs) else f"{top['wave_id']} gate {qid}", "PENDING_HUMAN_REVIEW", ""])
    grid.extend([
        [""] * 8,
        ["GENERATED_EXECUTION_PROMPT_BELOW_INQUIRY", "LIVE_STEP_BY_STEP_ANTIGRAVITY_PROMPT", f"SYNTHESIZED_FROM_B1_AND_Q01_Q{len(questions):02d}", "", "", "", "", ""],
        ["LIVE_SYNTHESIZED_PROMPT", f_prompt, "", "", "", "", "", ""],
        ["BASELINE_WAVE01_PROMPT", _compile_baseline_prompt(top, wave_rows, questions, preflight=preflight), "", "", "", "", "", ""],
        [""] * 8,
        ["DAO_24H_PROMPT_VOTING_CARD", f"PROMPT-{top['wave_id']}", "DAO_VERDICT", dao_verdict, "DEV_PLUS_NET_UNITS", int(dao_p.get("developer_plus_net_units") or 0), "TOTAL_NET_UNITS", int(dao_p.get("total_net_units") or 0)],
        ["DAO_DISCUSSION_URL", str(dao_p.get("discussion_url") or "AWAITING_DISCUSSION_PUBLISH"), "EXPIRES_AT_UTC", str(dao_p.get("expires_at_utc") or "PENDING_24H_WINDOW"), "PROMPT_SHA256", str(dao_p.get("prompt_sha256") or "PENDING_SHA256"), "VOTER_COUNT", int(dao_p.get("voter_count") or 0)],
    ])
    return grid
