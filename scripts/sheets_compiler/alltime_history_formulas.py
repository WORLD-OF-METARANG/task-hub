"""All-Time (Historical + Live) Formula Builders for Tabs 1, 6 & 10 (ALG-SH-ALLTIME-*; <= 100 LOC, AE-MOD-01).

Historical baseline = `Historical_Tasks_Catalog!B2` (unique HT-* rows, never split-author credits).
Live = unique governed-era task_uids across `Issues_Queue!A` and `Master_Task_Backlog!B` (overlap counted once).
Governed-era control metrics (SLA, VETO rate, MTTR) intentionally stay live-scoped and are NOT built here.
"""
from __future__ import annotations

_LIVE_UIDS = "{Issues_Queue!A3:A1000;Master_Task_Backlog!B3:B500}"
_LIVE_STATES = "{Issues_Queue!E3:E1000;Master_Task_Backlog!E3:E500}"
_HIST = "IFERROR(Historical_Tasks_Catalog!B2,0)"
_HIST_G = "Historical_Tasks_Catalog!G$3:G$2500"

ALLTIME_FORMULAS: dict[str, str] = {
    "alltime_registered_tasks": (
        f'=LET(live,IFERROR(COUNTUNIQUE(FILTER({_LIVE_UIDS},LEN({_LIVE_UIDS})>0)),0),hist,{_HIST},'
        '(live+hist)&" (Live "&live&" + "&hist&" Historical)")'
    ),
    "alltime_completed_tasks": (
        f'=LET(done,IFERROR(COUNTUNIQUE(FILTER({_LIVE_UIDS},LEN({_LIVE_UIDS})>0,(({_LIVE_STATES}="COMPLETED")+({_LIVE_STATES}="NEW_DONE_VERIFIED"))>0)),0),'
        f'hist,{_HIST},(done+hist)&" (Live "&done&" + "&hist&" Historical)")'
    ),
    "alltime_merged_prs": (
        f'=LET(live,IFERROR(Contributors_Master!H2,0),hpr,IFERROR(COUNTIF({_HIST_G},"*PR*"),0),'
        '(live+hpr)&" PRs (Live "&live&" + "&hpr&" Historical MERGED_PR)")'
    ),
    "alltime_verified_code_deliveries": (
        f'=LET(live,IFERROR(Contributors_Master!H2,0),hist,{_HIST},dp,IFERROR(COUNTIF({_HIST_G},"DIRECT_PUSH_MAIN"),0),'
        '(live+hist)&" Deliveries (Live PRs "&live&" + "&hist&" Historical incl. "&dp&" DIRECT_PUSH_MAIN)")'
    ),
    "alltime_tier_distribution_l1_l4": (
        '=ARRAYFORMULA(LET(t,{LEFT(Issues_Queue!K3:K1000,2);LEFT(Historical_Tasks_Catalog!F3:F2500,2)},'
        '"L1="&SUMPRODUCT(--(t="L1"))&" | L2="&SUMPRODUCT(--(t="L2"))&" | L3="&SUMPRODUCT(--(t="L3"))&" | L4="&SUMPRODUCT(--(t="L4"))))'
    ),
}
ALLTIME_ZA_KEYS: tuple[str, ...] = tuple(ALLTIME_FORMULAS.keys())

# Canonical science_branch -> SCI-0x mapping (mirrors SCI_REPO_FORMULAS repo taxonomy).
SCI_BRANCH_NAMES: dict[str, tuple[str, ...]] = {
    "SCI-01": ("ai-agents-mcp", "automated-media-intelligence", "ai-mcp-governance"),
    "SCI-02": ("ai-codebase-intelligence", "algorithmic-specifications", "contract-bridge-specs", "shared-client-runtime-sdk"),
    "SCI-03": ("blockchain-cryptography",),
    "SCI-04": ("3d-spatial-unity",),
    "SCI-05": ("backend-distributed", "notification-routing"),
    "SCI-06": ("devops-*", "devsecops-automation"),
    "SCI-07": ("ui-ux-design-systems", "frontend-engineering"),
    "SCI-08": ("architecture-topology", "executive-architecture-rfcs", "governance-*"),
}


def sci_alltime_tasks_formula(code: str) -> str:
    names = SCI_BRANCH_NAMES.get(code, ())
    if not names:
        return "=0"
    terms = "+".join(
        f'COUNTIF(Issues_Queue!AG$3:AG$1000,"{n}")+COUNTIF(Historical_Tasks_Catalog!C$3:C$2500,"{n}")' for n in names
    )
    return f"=IFERROR({terms},0)"


def rr_hist_tasks_term(r: int) -> str:
    return f"ht,COUNTIF(Historical_Tasks_Catalog!B$3:B$2500,C{r}),"


CM_KPI_LABELS: tuple[str, ...] = ("AI-KPI", "Hist-KPI")


def cm_kpi_label(raw: object) -> str:
    s = str(raw or "").strip()
    if s.startswith("=") and '"' in s:
        s = next((lbl for lbl in CM_KPI_LABELS if f'"{lbl} |' in s), s)
    return s if s in CM_KPI_LABELS else "Hist-KPI"


def cm_kpi_alltime_formula(r: int, raw_label: object) -> str:
    return f'=IF(D{r}="","","{cm_kpi_label(raw_label)} | AllTimeTasks="&(G{r}+I{r}))'


def alltime_sealed_formulas() -> set[str]:
    out: set[str] = set(ALLTIME_FORMULAS.values()) | {sci_alltime_tasks_formula(c) for c in SCI_BRANCH_NAMES}
    for r in range(2, 220):
        out.update(cm_kpi_alltime_formula(r, lbl) for lbl in CM_KPI_LABELS)
    return out
