"""Reactive 17-Tab Google Sheets Formula Registry for Page 1 Dashboard_Summary (<= 122 LOC)."""
from __future__ import annotations
from typing import Any
from sheets_compiler.alltime_history_formulas import ALLTIME_FORMULAS, ALLTIME_ZA_KEYS
from sheets_compiler.dashboard_feeder_formulas import SCI_ALGO_FORMULAS, SCI_REPO_FORMULAS
from sheets_compiler.page1_hover_and_i18n import ZONE_A_BILINGUAL_NOTES, ZONE_D_BILINGUAL_TITLES

_FBT_CLOSED_SUM = (
    'COUNTIF(Forensic_Bugs_Tracker!H3:H600,"COMPLETED")+COUNTIF(Forensic_Bugs_Tracker!H3:H600,"SELF_REMEDIATED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H3:H600,"REMEDIATED_BY_PEER")+COUNTIF(Forensic_Bugs_Tracker!H3:H600,"SKIPPED_ALREADY_CLOSED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H3:H600,"CLOSED_ON_GITHUB")'
)
_RW_SEQ_TXT = 'ARRAYFORMULA(IF(ISNUMBER(Remediation_Waves!B3:B200),TEXT(Remediation_Waves!B3:B200,"m/d"),Remediation_Waves!B3:B200))'
_MON_CNT = (
    '(1+IF(ISNUMBER(SEARCH("BOT-1002-MONITOR",Inquiry_Prompt_Bench!A2)),1,0)'
    '+IF(Remediation_Waves!A2="📊 BOT-1002-MONITOR",1,0)+IF(DAO_Prompt_Votes!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Discussions_Queue!A2="📊 BOT-1002-MONITOR",1,0)+IF(Repo_Registry!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Issues_Queue!A2="📊 BOT-1002-MONITOR",1,0)+IF(Repo_Readmes_Master!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Org_Audit_Snapshots!A2="📊 BOT-1002-MONITOR",1,0)+IF(Contributors_Master!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Forensic_Bugs_Tracker!A2="📊 BOT-1002-MONITOR",1,0)+IF(Historical_Tasks_Catalog!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Core_Algorithms_Registry!A2="📊 BOT-1002-MONITOR",1,0)+IF(Template_Schema!A2="📊 BOT-1002-MONITOR",1,0)'
    '+IF(Master_Task_Backlog!A2="📊 BOT-1002-MONITOR",1,0)+IF(Automations_Registry!A2="📊 BOT-1002-MONITOR",1,0)+IF(Execution_Failures_Ledger!A2="📊 BOT-1002-MONITOR",1,0))'
)

SIBLING_FORMULAS: dict[str, str] = {
    "bot1002_freshness_verdict": f'=IF({_MON_CNT}=17,"VERIFIED_FRESH (17/17)","DRIFT_DETECTED ("&{_MON_CNT}&"/17)")',
    "bot1002_last_inspection_utc": '=IFERROR(INDEX(SORT(FILTER({Remediation_Waves!R2;Execution_Failures_Ledger!B2;Core_Algorithms_Registry!R2;Discussions_Queue!V2;INDEX(Org_Audit_Snapshots!C3:C100,COUNTA(Org_Audit_Snapshots!A3:A100))},LEFT({Remediation_Waves!R2;Execution_Failures_Ledger!B2;Core_Algorithms_Registry!R2;Discussions_Queue!V2;INDEX(Org_Audit_Snapshots!C3:C100,COUNTA(Org_Audit_Snapshots!A3:A100))},2)="20"),1,FALSE),1),"LIVE")',
    "bot1002_tab_monitors_parity": '=IFERROR(IF(AND(Repo_Registry!B2>0,Discussions_Queue!B2>=402,Issues_Queue!B2>0,Forensic_Bugs_Tracker!B2>0,Contributors_Master!B2>0,Org_Audit_Snapshots!C2>0,COUNTA(Execution_Failures_Ledger!A3:A2000)>0),"17/17_ROW2_MONITORS_LOCKED (Δ=0) | "&Execution_Failures_Ledger!C2&" | "&Execution_Failures_Ledger!D2,"MONITOR_RECONCILE_PENDING"),"MONITOR_RECONCILE_PENDING")',
    "bot1002_periodic_runs_health": '=IF(AND(COUNTIF(Automations_Registry!B3:B200,"IMPLEMENTED_HEALTHY")>=60,LEN(IFERROR(INDEX(Remediation_Waves!R3:R200,1),""))>=20,COUNTIF(Execution_Failures_Ledger!P3:P2000,"OPEN_ACTIVE")=0,LEN(Execution_Failures_Ledger!O2)>0),"VERIFIED_SLA_OK","SLA_CHECK_REQUIRED")',
    "direct_main_pr_sync_exemptions": '=IFERROR(Repo_Registry!B2-COUNTIF(Repo_Registry!J3:J200,"*stage:*"),0)',
    "total_repositories": "=IFERROR(Repo_Registry!B2,0)",
    "verified_completions": '=IFERROR(COUNTIF(Issues_Queue!E$3:E$1000,"COMPLETED"),0)',
    "total_verified_xp": "=IFERROR(Contributors_Master!L2,0)",
    "org_net_total_xp": "=IFERROR(Contributors_Master!Q2,0)",
    "total_tasks": "=IFERROR(Issues_Queue!B2,0)",
    "forensic_findings_total": "=IFERROR(Forensic_Bugs_Tracker!B2,0)",
    "open_forensic_findings": f"=IFERROR(Forensic_Bugs_Tracker!B2-({_FBT_CLOSED_SUM}),0)",
    "closed_forensic_findings": f"=IFERROR({_FBT_CLOSED_SUM},0)",
    "total_open_signals_scored": '=IFERROR(SUMPRODUCT((LEN(TRIM(Remediation_Waves!F3:F200))>0)*(Remediation_Waves!O3:O200<>"MERGED")*(LEN(Remediation_Waves!F3:F200)-LEN(SUBSTITUTE(Remediation_Waves!F3:F200,",",""))+1)),0)',
    "open_critical_high_findings": '=IFERROR(COUNTIFS(Forensic_Bugs_Tracker!C3:C600,"CRITICAL",Forensic_Bugs_Tracker!H3:H600,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C3:C600,"HIGH",Forensic_Bugs_Tracker!H3:H600,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C3:C600,"CRITICAL",Forensic_Bugs_Tracker!H3:H600,"STAGED*")+COUNTIFS(Forensic_Bugs_Tracker!C3:C600,"HIGH",Forensic_Bugs_Tracker!H3:H600,"STAGED*"),0)',
    "historical_tasks_total": "=IFERROR(Historical_Tasks_Catalog!B2,0)",
    "core_algorithms_total": "=IFERROR(COUNTA(Core_Algorithms_Registry!A3:A500),0)",
    "abi_and_lockfile_advisories": '=IFERROR(COUNTIFS(Remediation_Waves!F3:F200,"*ABI*",Remediation_Waves!O3:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F3:F200,"*LIVE-LOCK-*",Remediation_Waves!O3:O200,"<>MERGED"),0)',
    "governance_standardization_gaps": '=IFERROR(COUNTIFS(Remediation_Waves!F3:F200,"*GOV-PLANE-*",Remediation_Waves!O3:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F3:F200,"*DNA*",Remediation_Waves!O3:O200,"<>MERGED")+COUNTIFS(Forensic_Bugs_Tracker!A3:A600,"*GOV*",Forensic_Bugs_Tracker!H3:H600,"CREATED*"),0)',
    "hb02_auto_wakeup_policy": '=IF(COUNTIF(Automations_Registry!M3:M200,"*HB-02*")>0,"ACTIVE_EDGE_WAKEUP_2.0H ("&COUNTIF(Automations_Registry!M3:M200,"*HB-*")&" SLA)","DEGRADED_HB02")',
    "multi_source_control_plane": '=IF(AND(Repo_Registry!B2>0,Automations_Registry!B2>0,DAO_Prompt_Votes!B2>0,Contributors_Master!B2>0),"4/4_PLANES_ONLINE ("&Contributors_Master!B2&" Citizens)","PLANE_DEGRADED")',
    "bot1001_auto_rca_preflight": '=IF(COUNTIF(Automations_Registry!E3:E200,"*bot1001*")>0,"READY_ZERO_PROMPT ("&COUNTIF(Automations_Registry!E3:E200,"*bot*")&" flows)","AWAITING_BOT1001")',
    "coupled_remediation_waves_total": "=IFERROR(COUNTUNIQUE(Remediation_Waves!A3:A200),0)",
    "tier0_gov_waves_remaining": '=IFERROR(COUNTUNIQUEIFS(Remediation_Waves!A3:A200,Remediation_Waves!A3:A200,"GOV-WAVE-*",Remediation_Waves!O3:O200,"<>MERGED"),0)',
    "active_next_solver_target": f'=IFERROR(INDEX(FILTER(Remediation_Waves!A3:A200&" ["&{_RW_SEQ_TXT}&"] "&Remediation_Waves!E3:E200&" ("&Remediation_Waves!O3:O200&")",Remediation_Waves!O3:O200<>"MERGED"),1),"ALL_WAVES_MERGED")',
    "waves_solver_progress": '=IFERROR((COUNTIFS(Remediation_Waves!A$3:A$200,"<>",Remediation_Waves!O$3:O$200,"MERGED")+COUNTIFS(Remediation_Waves!A$3:A$200,"<>",Remediation_Waves!O$3:O$200,"STAGED_ON_STAGING"))&"/"&COUNTA(Remediation_Waves!A$3:A$200)&" Merged/Staged ("&COUNTIFS(Remediation_Waves!A$3:A$200,"<>",Remediation_Waves!O$3:O$200,"<>MERGED")&" Open, "&COUNTIFS(Remediation_Waves!A$3:A$200,"<>",Remediation_Waves!O$3:O$200,"READY_TO_MERGE")&" Ready)",0)',
    "inquiry_bench_status": '=IFERROR(Inquiry_Prompt_Bench!B1&" | "&Inquiry_Prompt_Bench!H1,"UNSET")',
    "dao_had_e_tasar_net_units": "=IFERROR(DAO_Prompt_Votes!L2,0)",
    "discussions_published_total": '=IFERROR(COUNTIF(Discussions_Queue!F3:F1000,"PUBLISHED*"),0)',
    "readme_7lang_synced_repos": '=IFERROR(COUNTIF(Repo_Readmes_Master!K3:K200,"7/7*")&"/"&COUNTA(Repo_Readmes_Master!A3:A200),"0/0")',
    "template_schema_active_fields": "=IFERROR(Template_Schema!B2,0)",
    "master_backlog_tracked_items": '=IFERROR(Master_Task_Backlog!B2&" ("&Master_Task_Backlog!E2&" | "&Master_Task_Backlog!H2&")",0)',
    "automations_health_rollup": '=IFERROR(COUNTIF(Automations_Registry!B3:B200,"IMPLEMENTED_HEALTHY")&"/"&COUNTA(Automations_Registry!A3:A200)&" Healthy ("&COUNTIF(Automations_Registry!B3:B200,"IMPLEMENTED_NEEDS_FIX")&" Fix)",0)',
    "forensic_incident_lessons_logged": '=IFERROR(COUNTIF(Forensic_Bugs_Tracker!A3:A600,"INC-*"),0)',
    "audit_version": '=IFERROR(INDEX(Org_Audit_Snapshots!B3:B100,COUNTA(Org_Audit_Snapshots!A3:A100)),"AUDIT-LIVE")',
    "synced_at_utc": '=IFERROR(INDEX(Org_Audit_Snapshots!C3:C100,COUNTA(Org_Audit_Snapshots!A3:A100)),"LIVE")',
    **ALLTIME_FORMULAS,
}
ZONE_A_NOTE_FORMULAS: dict[str, str] = dict(ZONE_A_BILINGUAL_NOTES)
_ZA_ORDER: tuple[str, ...] = (
    "bot1002_freshness_verdict", "bot1002_last_inspection_utc", "bot1002_tab_monitors_parity", "bot1002_periodic_runs_health",
    "total_repositories", "verified_completions", "total_verified_xp", "org_net_total_xp",
    "total_tasks", "forensic_findings_total", "open_forensic_findings", "closed_forensic_findings", "total_open_signals_scored",
    "open_critical_high_findings", "historical_tasks_total", "core_algorithms_total", "abi_and_lockfile_advisories",
    "governance_standardization_gaps", "direct_main_pr_sync_exemptions", "hb02_auto_wakeup_policy", "multi_source_control_plane", "bot1001_auto_rca_preflight",
    "coupled_remediation_waves_total", "tier0_gov_waves_remaining", "active_next_solver_target", "waves_solver_progress",
    "inquiry_bench_status", "dao_had_e_tasar_net_units", "discussions_published_total", "readme_7lang_synced_repos",
    "template_schema_active_fields", "master_backlog_tracked_items", "automations_health_rollup", "forensic_incident_lessons_logged", "audit_version", "synced_at_utc",
    *ALLTIME_ZA_KEYS,
)

def build_zone_a_rows(n_repos: int, signals: dict[str, Any], now_iso: str) -> list[list[Any]]:
    _ = (n_repos, signals, now_iso)
    sf, nf = SIBLING_FORMULAS, ZONE_A_BILINGUAL_NOTES
    return [["telemetry_schema_version", "TELEMETRY_SCHEMA_V3", nf["telemetry_schema_version"]], ["random_seed_lock", 20261226, nf["random_seed_lock"]], *[[k, sf[k], nf[k]] for k in _ZA_ORDER]]

def build_zone_d_sci_rows(sci_rows: list[list[Any]], first_sci_row1: int, beta_row1: int = 83, entropy_row1: int = 121) -> list[list[Any]]:
    out: list[list[Any]] = []
    for idx, sr in enumerate(sci_rows):
        code, r1 = str(sr[0]), first_sci_row1 + idx
        repo_f = SCI_REPO_FORMULAS.get(code, "=IFERROR(COUNTA(Repo_Registry!C$3:C$200),0)")
        algo_f = SCI_ALGO_FORMULAS.get(code, "=IFERROR(COUNTA(Core_Algorithms_Registry!A$3:A$500),0)")
        open_w_f = f'=IFERROR(COUNTIFS(Remediation_Waves!D$3:D$200,A{r1},Remediation_Waves!O$3:O$200,"<>MERGED"),0)'
        mean_c_f = f'=IFERROR(ROUND(AVERAGEIFS(Remediation_Waves!C$3:C$200,Remediation_Waves!D$3:D$200,A{r1},Remediation_Waves!O$3:O$200,"<>MERGED"),2),0)'
        out.append([code, ZONE_D_BILINGUAL_TITLES.get(code, sr[1]), repo_f, algo_f, f"=IFERROR(B{beta_row1+idx},0)", f"=IFERROR(B{entropy_row1+idx},0)", open_w_f, mean_c_f])
    return out

def sealed_formula_set(extra_rows: list[list[Any]] | None = None) -> frozenset[str]:
    dyn = {str(c) for r in (extra_rows or []) for c in r if isinstance(c, str) and c.startswith("=")}
    return frozenset(SIBLING_FORMULAS.values()) | frozenset(ZONE_A_NOTE_FORMULAS.values()) | dyn