"""Frozen Row-2 Live Formulaic Top Monitor Ribbon (📊 BOT-1002-MONITOR) Across Tabs 2, 4..17 (<= 124 LOC)."""
from __future__ import annotations
from typing import Any
from sheets_compiler.tabs7_to_17_formulas import TABS7_TO_17_MONITOR_OVERRIDES
MONITOR_TAG = "📊 BOT-1002-MONITOR"
MONITOR_REPO_KEY = "__BOT_1002_MONITOR__"
MONITOR_AUDIT_KEY = "BOT-1002-MONITOR"
ICY_BLUE = {"red": 0.878, "green": 0.949, "blue": 0.996}
NAVY_INK = {"red": 0.118, "green": 0.227, "blue": 0.373}
TEAL_BORDER = {"red": 0.051, "green": 0.580, "blue": 0.533}
TABULAR_MONITOR_SPECS: dict[str, tuple[int, dict[int, Any]]] = {
    "remediation_waves": (18, {
        1: "=COUNTA(A3:A100)", 2: "=IFERROR(MAX(C3:C100),0)",
        3: '="GOV="&COUNTIF(A3:A100,"GOV-WAVE-*")&" | PROD="&COUNTIF(A3:A100,"WAVE-*")',
        4: MONITOR_REPO_KEY, 5: '="OpenSlices="&COUNTIF(O3:O100,"<>MERGED")',
        6: '="Waves="&IFERROR(COUNTUNIQUE(A3:A100),0)', 7: '="Top="&IFERROR(INDEX(A3:A100,1),"NONE")',
        8: '="Verified="&COUNTIF(I3:I100,"VERIFIED")', 9: '="Ready="&COUNTIF(O3:O100,"READY_TO_MERGE")',
        10: '="GreenCI="&COUNTIF(K3:K100,"*GREEN*")', 11: '="Approved="&COUNTIF(L3:L100,"*APPROVE*")',
        12: '="WavePRs="&COUNTA(M3:M100)&" (TopWave="&COUNTIFS(A3:A100,INDEX(A3:A100,1),M3:M100,"<>")&")"',
        13: "ROW2_MONITOR_LOCKED", 14: "MONITOR_ACTIVE",
        15: "", 16: "BOT-1002 Row-2 Live Monitor (A3:R100)", 17: '=IFERROR(INDEX(R3:R100,1),"LIVE")',
    }),
    "dao_prompt_votes": (13, {
        1: "=COUNTA(A3:A80)", 2: "=IFERROR(COUNTUNIQUE(C3:C80),0)",
        7: "=IFERROR(MAX(H3:H80),0)", 9: "=IFERROR(SUM(J3:J80),0)",
        10: '="Approve="&COUNTIF(K3:K200,"APPROVE")&" | Veto="&COUNTIF(K3:K200,"VETO")&" | Net="&SUM(L3:L200)', 11: "=IFERROR(SUM(L3:L80),0)",
        12: '=IFERROR(INDEX(M3:M80,1),"LIVE")',
    }),
    "discussions_queue": (22, {
        1: "=COUNTA(A3:A700)", 2: '="Cats="&IFERROR(COUNTUNIQUE(C3:C700),0)',
        3: '=IFERROR(LET(u,UNIQUE(FILTER(D3:D1000,LEN(D3:D1000)>0)),unreg,IFERROR(TEXTJOIN(",",TRUE,FILTER(u,ARRAYFORMULA(COUNTIF(Repo_Registry!C$3:C$200,u)=0))),""),"Repos="&COUNTA(u)&"/"&Repo_Registry!B2&IF(LEN(unreg)>0," (Unreg:"&unreg&")"," (Δ=0)")),"Repos=0")',
        5: '="Published="&COUNTIF(F3:F700,"PUBLISHED*")&" | Triage="&COUNTIF(F3:F700,"TRIAGE*")',
        21: '=IFERROR(INDEX(V3:V700,1),"LIVE")',
    }),
    "repo_registry": (11, {
        1: "=COUNTA(C3:C100)", 2: MONITOR_REPO_KEY,
        3: '="Synced="&COUNTIF(H3:H100,"*SYNCED*")', 7: '=IF(ISNUMBER(SEARCH("DRIFT",IFERROR(INDEX(Automations_Registry!L$3:L$200,MATCH("AUTO-001",Automations_Registry!A$3:A$200,0)),Automations_Registry!L3))),"ci-actions@v2 (DRIFT)","ci-actions@v2 (SYNCED)")',
        8: '="Clean="&COUNTIF(I3:I200,"*CLEAN*")&" | Alert="&COUNTIF(I3:I200,"*⚠️*")', 9: '="WaveOpen="&COUNTIF(J3:J200,"*WAVE_OPEN*")',
    }),
    "issues_queue": (35, {
        1: "=COUNTA(A3:A650)",
        4: '=LET(tot,COUNTA(A3:A650),c,COUNTIF(E3:E650,"COMPLETED"),h,COUNTIF(E3:E650,"IN_HUB"),s,COUNTIF(E3:E650,"SCHEDULED"),d,COUNTIF(E3:E650,"DRAFT"),act,MAX(0,tot-c-h-s-d),"Completed="&c&" | InHub="&h&" | Scheduled="&s&" | Draft="&d&" | Active="&act)',
        5: "MONITOR_LOCKED", 7: "", 12: "=IFERROR(MAX(M3:M650),0)", 16: "=IFERROR(SUM(Q3:Q650),0)",
    }),
    "repo_readmes_master": (14, {
        1: "=COUNTA(A3:A100)", 6: '=IFERROR(INDEX(F3:F100,1),"AUDIT-LIVE")',
        8: '="Staged="&COUNTIF(I3:I100,"STAGED*")', 10: '="Synced7="&COUNTIF(K3:K100,"7/7*")',
    }),
    "org_audit_snapshots": (12, {
        1: MONITOR_AUDIT_KEY, 2: "=COUNTA(A3:A60)", 3: "=IFERROR(MAX(D3:D60),0)",
        4: "=IFERROR(MAX(E3:E60),0)", 10: '="Snapshots="&COUNTA(A3:A60)',
    }),
    "contributors_master": (19, {
        1: "=COUNTA(D3:D100)", 6: "=IFERROR(SUM(G3:G100),0)", 7: "=IFERROR(SUM(H3:H100),0)",
        8: "=IFERROR(SUM(I3:I100),0)", 10: "=IFERROR(ROUND(MAX(K3:K100),1),0)",
        11: "=IFERROR(ROUND(SUM(L3:L100),1),0)", 16: "=IFERROR(ROUND(SUM(Q3:Q100),1),0)",
    }),
    "forensic_bugs_tracker": (14, {
        1: "=COUNTA(A3:A450)", 2: '="CRIT="&COUNTIF(C3:C450,"CRITICAL")&" | HIGH="&COUNTIF(C3:C450,"HIGH")',
        6: '="INC="&COUNTIF(A3:A450,"INC-*")',
        7: '="Closed="&(COUNTIF(H3:H450,"COMPLETED")+COUNTIF(H3:H450,"SELF_REMEDIATED")+COUNTIF(H3:H450,"REMEDIATED_BY_PEER")+COUNTIF(H3:H450,"SKIPPED_ALREADY_CLOSED")+COUNTIF(H3:H450,"CLOSED_ON_GITHUB"))',
    }),
    "historical_tasks_catalog": (13, {
        1: "=COUNTA(A3:A2000)", 2: "=IFERROR(COUNTUNIQUE(B3:B2000),0)",
        10: "=IFERROR(ROUND(SUM(K3:K2000),1),0)", 11: '="Roots="&COUNTIF(L3:L3000,"GENESIS_ROOT")',
    }),
    "core_algorithms_registry": (18, {
        1: '="Total="&COUNTA(A3:A500)&" | Code="&COUNTIF(B3:B500,"CODE_AST")&" | Sheet="&COUNTIF(B3:B500,"SHEET_CELL_FORMULA")&" | Hybrid="&COUNTIF(B3:B500,"HYBRID_DUAL_LOCKED")', 2: '="Cats="&IFERROR(COUNTUNIQUE(C3:C500),0)', 3: '="Sources="&IFERROR(COUNTUNIQUE(D3:D500),0)',
        7: '="LiveLinks="&COUNTIFS(H3:H500,"<>CODE_AST_ONLY",H3:H500,"<>")', 8: '="DAG="&COUNTIF(I3:I500,"*->*")', 9: '="Locked="&COUNTIF(J3:J500,"LOCKED*")&" | Heavy="&(COUNTIF(J3:J500,"*O(N^2)*")+COUNTIF(J3:J500,"*R * L*")+COUNTIF(J3:J500,"*V + E*")+COUNTIF(J3:J500,"*F + I*"))',
        10: '="Inst="&IFERROR(SUM(K3:K500),0)&" | ZeroUse="&COUNTIFS(A3:A500,"<>",K3:K500,0)', 11: '="Daily="&IFERROR(SUM(L3:L500),0)&" | Peak="&IFERROR(MAX(L3:L500),0)', 12: '="TopShare="&TEXT(IFERROR(MAX(M3:M500),0),"0.0%")',
        13: '="🔥P0="&COUNTIF(N3:N500,"🔥*")&" | ⚡P1="&COUNTIF(N3:N500,"⚡*")&" | ⚪Dormant="&COUNTIF(N3:N500,"⚪*")', 14: '="Covered="&COUNTIF(O3:O500,"covered*")', 17: '=IFERROR(INDEX(R3:R500,1),"LIVE")',
    }),
    "template_schema": (12, {
        1: "=COUNTA(E3:E150)", 2: "=IFERROR(COUNTUNIQUE(C3:C150),0)",
        6: '="Mandatory="&COUNTIF(G3:G150,"mandatory")', 11: '="Required="&COUNTIF(L3:L150,TRUE)',
    }),
    "master_task_backlog": (29, {
        1: "=COUNTA(B3:B350)", 4: '="Done="&COUNTIF(H3:H500,"DONE")',
        7: '="Open="&COUNTIF(H3:H500,"<>DONE")', 18: "=IFERROR(SUM(S3:S350),0)",
        19: "=IFERROR(ROUND(SUM(T3:T350),1),0)", 23: "MONITOR_RIBBON",
    }),
    "automations_registry": (14, {1: "=COUNTA(A3:A140)", 2: "=IFERROR(COUNTUNIQUE(C3:C140),0)", 11: '="Healthy="&COUNTIF(B3:B140,"IMPLEMENTED_HEALTHY")&" | Fix="&COUNTIF(B3:B140,"IMPLEMENTED_NEEDS_FIX")'}),
    "execution_failures_ledger": (18, {
        1: '=IFERROR(INDEX(SORT(FILTER(B3:B600,LEN(B3:B600)>0),1,FALSE),1),"LIVE")', 2: '="Total="&COUNTA(A3:A600)&" | WF="&COUNTIF(C3:C600,"WORKFLOW_RUNTIME_FAIL")', 3: '="Veto="&COUNTIF(C3:C600,"ARBITER_VETO")&" | Sec="&COUNTIF(C3:C600,"SECURITY_GATE_BLOCK")',
        4: '="CRIT="&COUNTIF(E3:E600,"CRITICAL")&" | HIGH="&COUNTIF(E3:E600,"HIGH")', 5: '="Repos="&IFERROR(COUNTUNIQUE(F3:F600),0)', 6: '="L0="&COUNTIF(G3:G600,"L0*")&" | L1="&COUNTIF(G3:G600,"L1*")', 7: '="Agent="&COUNTIF(H3:H600,"AI_AGENT")&" | Bot="&COUNTIF(H3:H600,"BOT_*")&" | Human="&COUNTIF(H3:H600,"HUMAN*")',
        8: '="Worker="&COUNTIF(H3:H600,"CLOUDFLARE_WORKER")&" | Ext="&COUNTIF(H3:H600,"EXTERNAL_USER")', 9: '="PRs="&COUNTIF(J3:J600,"PR#*")&" | Runs="&COUNTIF(J3:J600,"RUN#*")', 10: '="Evidence="&COUNTA(K3:K600)', 11: '="GH006="&COUNTIF(L3:L600,"*GH006*")&" | 429="&COUNTIF(L3:L600,"*429*")',
        12: "=IFERROR(MAX(M3:M600),0)", 13: '="GovGap="&COUNTIF(N3:N600,"GOVERNANCE_DESIGN_GAP")', 14: '="🚨Struct="&COUNTIF(O3:O600,"🚨 STRUCTURAL_REVIEW")', 15: '="Open="&COUNTIF(P3:P600,"OPEN_ACTIVE")&" | Locked="&COUNTIF(P3:P600,"GUARDRAIL_LOCKED")', 16: "=IFERROR(ROUND(AVERAGE(Q3:Q600),1),0)", 17: '="INC_Born="&COUNTIF(R3:R600,"*INC-*")',
    }),
}
def is_monitor_row(row: list[Any] | None) -> bool:
    return bool(row) and (str(row[0]).strip() == MONITOR_TAG or str(row[0]).strip().startswith("📊 BOT-1002-MONITOR"))
def build_tab_monitor_row(tab_id: str, headers: list[str] | None = None) -> list[Any]:
    spec = TABULAR_MONITOR_SPECS.get(tab_id)
    if not spec: return []
    width = len(headers) if headers else spec[0]
    row: list[Any] = [MONITOR_TAG] + [""] * max(0, width - 1)
    for col_idx, val in spec[1].items():
        if 0 <= col_idx < width: row[col_idx] = val
    return row
def prepend_all_tabular_monitors(rows_by_tab: dict[str, list[list[Any]]], headers_by_tab: dict[str, list[str]]) -> None:
    for tid in TABULAR_MONITOR_SPECS:
        if tid in rows_by_tab:
            rows_by_tab[tid] = [build_tab_monitor_row(tid, headers_by_tab.get(tid))] + [r for r in rows_by_tab[tid] if not is_monitor_row(r)]
def build_row2_monitor_style_requests(sheet_id: int, col_count: int, title: str) -> list[dict[str, Any]]:
    note = "\n".join([
        f"📘 عنوان کامل: نوار پایش فرمولی زنده ردیف ۲ ({title} · BOT-1002)",
        "💡 توضیح ساده (ویژه دانشجو/تازه‌وارد): خلاصه لحظه‌ای تعداد ردیف‌ها و جمع شاخص‌های این تب از ردیف ۳ به بعد را بدون دخالت دستی نشان می‌دهد.",
        "🧪 مثال خوانش: سلول B2 شمارش زنده داده‌های A3+ است که هر ۳۰ دقیقه با گیت‌هاب مقایسه می‌شود (Δ=0).",
        "🔹 مبدأ داده: ردیف‌های داده A3+ همین تب + ممیزی متقابل گیت‌هاب توسط BOT-1002",
        "🔹 مسیر اتوماسیون: tab_top_monitors.py -> bot1002_sheet_inspector.py (SLA <= 45m)",
        "🔹 فرمول/اثر داوری: frozenRowCount=2 و جدا از داده‌های A3+ (گاردهای INC-20..INC-22).",
    ])
    rng = {"sheetId": int(sheet_id), "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": max(1, col_count)}
    return [
        {"updateSheetProperties": {"properties": {"sheetId": int(sheet_id), "gridProperties": {"frozenRowCount": 2}}, "fields": "gridProperties.frozenRowCount"}},
        {"repeatCell": {"range": rng, "cell": {"userEnteredFormat": {"backgroundColor": ICY_BLUE, "textFormat": {"foregroundColor": NAVY_INK, "bold": True, "fontSize": 9}, "verticalAlignment": "MIDDLE", "borders": {"bottom": {"style": "SOLID_MEDIUM", "color": TEAL_BORDER}}}}, "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment,borders)"}},
        {"updateCells": {"range": {"sheetId": int(sheet_id), "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 1}, "rows": [{"values": [{"note": note}]}], "fields": "note"}},
    ]
for _tid, _ov in TABS7_TO_17_MONITOR_OVERRIDES.items():
    if _tid in TABULAR_MONITOR_SPECS: TABULAR_MONITOR_SPECS[_tid][1].update(_ov)
MONITOR_SEALED_FORMULAS: frozenset[str] = frozenset(
    str(v) for _, cmap in TABULAR_MONITOR_SPECS.values() for v in cmap.values() if isinstance(v, str) and v.startswith("=")
)