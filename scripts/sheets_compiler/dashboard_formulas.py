"""Reactive 16-Tab Google Sheets Formula Registry for Page 1 Dashboard_Summary (<= 128 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.dashboard_feeder_formulas import SCI_ALGO_FORMULAS, SCI_REPO_FORMULAS
from sheets_compiler.page1_hover_and_i18n import ZONE_A_BILINGUAL_NOTES, ZONE_D_BILINGUAL_TITLES

_FBT_CLOSED_SUM = (
    'COUNTIF(Forensic_Bugs_Tracker!H2:H500,"COMPLETED")+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"SELF_REMEDIATED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"REMEDIATED_BY_PEER")+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"SKIPPED_ALREADY_CLOSED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"CLOSED_ON_GITHUB")'
)
_RW_SEQ_TXT = 'ARRAYFORMULA(IF(ISNUMBER(Remediation_Waves!B2:B200),TEXT(Remediation_Waves!B2:B200,"m/d"),Remediation_Waves!B2:B200))'

SIBLING_FORMULAS: dict[str, str] = {
    "direct_main_pr_sync_exemptions": '=IFERROR(COUNTA(Repo_Registry!C2:C200)-COUNTIF(Repo_Registry!J2:J200,"*stage:*"),0)',
    "total_repositories": "=IFERROR(COUNTA(Repo_Registry!A2:A200),0)",
    "verified_completions": '=IFERROR(COUNTIF(INDEX(Issues_Queue!A2:AI1000,0,MATCH("hub_status",Issues_Queue!A1:AI1,0)),"COMPLETED"),IFERROR(COUNTIF(INDEX(Issues_Queue!A2:Q1000,0,MATCH("hub_status",Issues_Queue!A1:Q1,0)),"COMPLETED"),0))',
    "total_verified_xp": "=IFERROR(ROUND(SUM(Contributors_Master!L2:L200),1),0)",
    "org_net_total_xp": "=IFERROR(ROUND(SUM(Contributors_Master!Q2:Q200),1),0)",
    "total_tasks": "=IFERROR(COUNTA(Issues_Queue!A2:A1000),0)",
    "forensic_findings_total": "=IFERROR(COUNTA(Forensic_Bugs_Tracker!A2:A500),0)",
    "open_forensic_findings": f"=IFERROR(COUNTA(Forensic_Bugs_Tracker!A2:A500)-({_FBT_CLOSED_SUM}),0)",
    "closed_forensic_findings": f"=IFERROR({_FBT_CLOSED_SUM},0)",
    "total_open_signals_scored": '=IFERROR(SUMPRODUCT((LEN(TRIM(Remediation_Waves!F2:F200))>0)*(Remediation_Waves!O2:O200<>"MERGED")*(LEN(Remediation_Waves!F2:F200)-LEN(SUBSTITUTE(Remediation_Waves!F2:F200,",",""))+1)),0)',
    "open_critical_high_findings": '=IFERROR(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"STAGED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"STAGED*"),0)',
    "historical_tasks_total": "=IFERROR(COUNTA(Historical_Tasks_Catalog!A2:A3000),0)",
    "core_algorithms_total": "=IFERROR(COUNTA(Core_Algorithms_Registry!A2:A200),0)",
    "abi_and_lockfile_advisories": '=IFERROR(COUNTIFS(Remediation_Waves!F2:F200,"*ABI*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F2:F200,"*LIVE-LOCK-*",Remediation_Waves!O2:O200,"<>MERGED"),0)',
    "governance_standardization_gaps": '=IFERROR(COUNTIFS(Remediation_Waves!F2:F200,"*GOV-PLANE-*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F2:F200,"*DNA*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Forensic_Bugs_Tracker!A2:A500,"*GOV*",Forensic_Bugs_Tracker!H2:H500,"CREATED*"),0)',
    "hb02_auto_wakeup_policy": '=IF(COUNTIF(Automations_Registry!M2:M200,"*HB-02*")>0,"ACTIVE_EDGE_WAKEUP_2.0H ("&COUNTIF(Automations_Registry!M2:M200,"*HB-*")&" SLA)","DEGRADED_HB02")',
    "multi_source_control_plane": '=IF(AND(COUNTA(Repo_Registry!A2:A200)>0,COUNTA(Automations_Registry!A2:A200)>0,COUNTA(DAO_Prompt_Votes!A2:A200)>0),"4/4_PLANES_ONLINE","PLANE_DEGRADED")',
    "bot1001_auto_rca_preflight": '=IF(COUNTIF(Automations_Registry!E2:E200,"*bot1001*")>0,"READY_ZERO_PROMPT ("&COUNTIF(Automations_Registry!E2:E200,"*bot*")&" flows)","AWAITING_BOT1001")',
    "coupled_remediation_waves_total": "=IFERROR(COUNTUNIQUE(Remediation_Waves!A2:A200),0)",
    "tier0_gov_waves_remaining": '=IFERROR(COUNTUNIQUEIFS(Remediation_Waves!A2:A200,Remediation_Waves!A2:A200,"GOV-WAVE-*",Remediation_Waves!O2:O200,"<>MERGED"),0)',
    "active_next_solver_target": f'=IFERROR(INDEX(FILTER(Remediation_Waves!A2:A200&" ["&{_RW_SEQ_TXT}&"] "&Remediation_Waves!E2:E200&" ("&Remediation_Waves!O2:O200&")",Remediation_Waves!O2:O200<>"MERGED"),1),"ALL_WAVES_MERGED")',
    "waves_solver_progress": '=IFERROR((COUNTIF(Remediation_Waves!O2:O200,"MERGED")+COUNTIF(Remediation_Waves!O2:O200,"STAGED_ON_STAGING"))&"/"&COUNTA(Remediation_Waves!A2:A200)&" Merged/Staged ("&COUNTIF(Remediation_Waves!O2:O200,"READY_TO_MERGE")&" Ready)",0)',
    "inquiry_bench_status": '=IFERROR(Inquiry_Prompt_Bench!B1&" | "&Inquiry_Prompt_Bench!H1,"UNSET")',
    "dao_had_e_tasar_net_units": "=IFERROR(SUM(DAO_Prompt_Votes!L2:L200),0)",
    "discussions_published_total": '=IFERROR(COUNTIF(Discussions_Queue!F2:F1000,"PUBLISHED*"),0)',
    "readme_7lang_synced_repos": '=IFERROR(COUNTIF(Repo_Readmes_Master!K2:K200,"7/7*")&"/"&COUNTA(Repo_Readmes_Master!A2:A200),"0/0")',
    "template_schema_active_fields": "=IFERROR(COUNTA(Template_Schema!E2:E200),0)",
    "master_backlog_tracked_items": "=IFERROR(COUNTA(Master_Task_Backlog!B2:B500),0)",
    "automations_health_rollup": '=IFERROR(COUNTIF(Automations_Registry!B2:B200,"IMPLEMENTED_HEALTHY")&"/"&COUNTA(Automations_Registry!A2:A200)&" Healthy ("&COUNTIF(Automations_Registry!B2:B200,"IMPLEMENTED_NEEDS_FIX")&" Fix)",0)',
    "forensic_incident_lessons_logged": '=IFERROR(COUNTIF(Forensic_Bugs_Tracker!A2:A500,"INC-*"),0)',
    "audit_version": '=IFERROR(INDEX(Org_Audit_Snapshots!B2:B100,COUNTA(Org_Audit_Snapshots!A2:A100)),"AUDIT-LIVE")',
    "synced_at_utc": '=IFERROR(INDEX(Org_Audit_Snapshots!C2:C100,COUNTA(Org_Audit_Snapshots!A2:A100)),"LIVE")',
}

ZONE_A_NOTE_FORMULAS: dict[str, str] = {
    "telemetry_schema_version": '="EN-Only Macro Command Deck ("&COUNTA(Repo_Registry!A2:A200)&"-Repo 16-Tab Reactive Control Plane)"',
    "random_seed_lock": '="Deterministic Beta/Markov/MC seed ("&COUNTA(Core_Algorithms_Registry!A2:A200)&" Algos)"',
    "repositories": '="Baseline lock ("&COUNTA(Repo_Registry!C2:C200)&" active repos in repo-registry.json)"',
    "direct_main_pr_sync_exemptions": '="DirectMain="&B19&" | DokployStaged="&COUNTIF(Repo_Registry!J2:J200,"*stage:*")',
    "total_repositories": '="Dynamic active registry ("&COUNTA(Repo_Registry!A2:A200)&" repos, zero-hardcode)"',
    "verified_completions": '="Completed="&B6&"/"&B9&" ("&ROUND(B6*100/MAX(1,B9),1)&"%)"',
    "total_verified_xp": '="Live XP across "&COUNTA(Contributors_Master!A2:A200)&" ranked contributors"',
    "org_net_total_xp": '="Net XP (Live+Hist+Arbiter+Penalties) across "&COUNTA(Contributors_Master!A2:A200)&" accounts"',
    "total_tasks": '="InHub="&(B9-B6)&" | Completed="&B6',
    "forensic_findings_total": '="Open="&B11&" | Closed="&B12',
    "open_forensic_findings": '="Remaining="&ROUND(B11*100/MAX(1,B10),1)&"% of forensic manifest"',
    "closed_forensic_findings": '="Resolved="&ROUND(B12*100/MAX(1,B10),1)&"% of forensic manifest"',
    "total_open_signals_scored": '="Active wave slices="&COUNTA(Remediation_Waves!A2:A200)',
    "open_critical_high_findings": '="CRITICAL="&(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"STAGED*"))&" | HIGH="&(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"STAGED*"))',
    "historical_tasks_total": '="Audited deliveries across "&COUNTUNIQUE(Historical_Tasks_Catalog!B2:B3000)&" repos"',
    "core_algorithms_total": '="Locked="&COUNTIF(Core_Algorithms_Registry!F2:F200,"LOCKED")&"/"&B16',
    "abi_and_lockfile_advisories": '="ABIGaps="&COUNTIFS(Remediation_Waves!F2:F200,"*ABI*",Remediation_Waves!O2:O200,"<>MERGED")&" | LockfileRepos="&COUNTIFS(Remediation_Waves!F2:F200,"*LIVE-LOCK-*",Remediation_Waves!O2:O200,"<>MERGED")',
    "governance_standardization_gaps": '="GovPlaneSlices="&COUNTIFS(Remediation_Waves!F2:F200,"*GOV-PLANE-*",Remediation_Waves!O2:O200,"<>MERGED")&" | DNAGaps="&COUNTIFS(Remediation_Waves!F2:F200,"*DNA*",Remediation_Waves!O2:O200,"<>MERGED")',
    "hb02_auto_wakeup_policy": '="Watchdog SLA monitors="&COUNTIF(Automations_Registry!M2:M200,"*HB-*")&" (<3.0h auto-wakeup)"',
    "multi_source_control_plane": '="GitHub:"&COUNTA(Repo_Registry!A2:A200)&"repos | Automations:"&COUNTA(Automations_Registry!A2:A200)&" | DAO:"&COUNTA(DAO_Prompt_Votes!A2:A200)&"votes | Google:16TabSheets"',
    "bot1001_auto_rca_preflight": '="GSC+Bot1001 flows="&COUNTIF(Automations_Registry!E2:E200,"*bot1001*")&" active in Automations_Registry"',
    "coupled_remediation_waves_total": '="Tier0GovWaves="&B24&" | TotalSlices="&COUNTA(Remediation_Waves!A2:A200)',
    "tier0_gov_waves_remaining": '="Unmerged GOV-WAVE slices="&COUNTIFS(Remediation_Waves!A2:A200,"GOV-WAVE-*",Remediation_Waves!O2:O200,"<>MERGED")',
    "active_next_solver_target": '="Top priority score="&IFERROR(MAX(Remediation_Waves!C2:C200),0)',
    "waves_solver_progress": '="Open slices="&COUNTIFS(Remediation_Waves!O2:O200,"<>MERGED")',
    "inquiry_bench_status": '="Questions="&COUNTA(Inquiry_Prompt_Bench!A4:A15)&" | Target="&Inquiry_Prompt_Bench!B1',
    "dao_had_e_tasar_net_units": '="Tallied votes="&COUNTA(DAO_Prompt_Votes!A2:A200)&" across "&COUNTUNIQUE(DAO_Prompt_Votes!C2:C200)&" waves"',
    "discussions_published_total": '="Queued="&COUNTIF(Discussions_Queue!F2:F1000,"STAGED*")&" | Total="&COUNTA(Discussions_Queue!A2:A1000)',
    "readme_7lang_synced_repos": '="Mean stability="&IFERROR(INDEX(Org_Audit_Snapshots!F2:F100,COUNTA(Org_Audit_Snapshots!A2:A100)),"LIVE")',
    "template_schema_active_fields": '="Templates="&COUNTUNIQUE(Template_Schema!C2:C200)&" active forms"',
    "master_backlog_tracked_items": '="Done in backlog="&COUNTIF(Master_Task_Backlog!H2:H500,"DONE")&"/"&B32',
    "automations_health_rollup": '="ToBuild="&COUNTIF(Automations_Registry!B2:B200,"TO_BUILD")&" | Total="&COUNTA(Automations_Registry!A2:A200)',
    "forensic_incident_lessons_logged": '="Active Critical Locks="&COUNTIFS(Forensic_Bugs_Tracker!A2:A500,"INC-*",Forensic_Bugs_Tracker!H2:H500,"STAGED*")&" | Guardrails Active="&COUNTIFS(Forensic_Bugs_Tracker!A2:A500,"INC-*",Forensic_Bugs_Tracker!H2:H500,"SELF_REMEDIATED")',
    "audit_version": '="Snapshots logged="&COUNTA(Org_Audit_Snapshots!A2:A100)',
    "synced_at_utc": '="Composite health="&IFERROR(INDEX(Org_Audit_Snapshots!H2:H100,COUNTA(Org_Audit_Snapshots!A2:A100)),"LIVE")',
}

_ZA_ORDER: tuple[str, ...] = (
    "total_repositories", "verified_completions", "total_verified_xp", "org_net_total_xp",
    "total_tasks", "forensic_findings_total", "open_forensic_findings", "closed_forensic_findings", "total_open_signals_scored",
    "open_critical_high_findings", "historical_tasks_total", "core_algorithms_total", "abi_and_lockfile_advisories",
    "governance_standardization_gaps", "direct_main_pr_sync_exemptions", "hb02_auto_wakeup_policy", "multi_source_control_plane", "bot1001_auto_rca_preflight",
    "coupled_remediation_waves_total", "tier0_gov_waves_remaining", "active_next_solver_target", "waves_solver_progress",
    "inquiry_bench_status", "dao_had_e_tasar_net_units", "discussions_published_total", "readme_7lang_synced_repos",
    "template_schema_active_fields", "master_backlog_tracked_items", "automations_health_rollup", "forensic_incident_lessons_logged", "audit_version", "synced_at_utc",
)


def build_zone_a_rows(n_repos: int, signals: dict[str, Any], now_iso: str) -> list[list[Any]]:
    _ = (signals, now_iso)
    sf, nf = SIBLING_FORMULAS, ZONE_A_BILINGUAL_NOTES
    return [["telemetry_schema_version", "TELEMETRY_SCHEMA_V3", nf["telemetry_schema_version"]], ["random_seed_lock", 20261226, nf["random_seed_lock"]], ["repositories", n_repos, nf["repositories"]], *[[k, sf[k], nf[k]] for k in _ZA_ORDER]]


def build_zone_d_sci_rows(sci_rows: list[list[Any]], first_sci_row1: int, beta_row1: int = 78, entropy_row1: int = 116) -> list[list[Any]]:
    out: list[list[Any]] = []
    for idx, sr in enumerate(sci_rows):
        code, r1 = str(sr[0]), first_sci_row1 + idx
        repo_f = SCI_REPO_FORMULAS.get(code, "=IFERROR(COUNTA(Repo_Registry!A$2:A$200),0)")
        algo_f = SCI_ALGO_FORMULAS.get(code, "=IFERROR(COUNTA(Core_Algorithms_Registry!A$2:A$200),0)")
        open_w_f = f'=IFERROR(COUNTIFS(Remediation_Waves!D$2:D$200,A{r1},Remediation_Waves!O$2:O$200,"<>MERGED"),0)'
        mean_c_f = f'=IFERROR(ROUND(AVERAGEIFS(Remediation_Waves!C$2:C$200,Remediation_Waves!D$2:D$200,A{r1},Remediation_Waves!O$2:O$200,"<>MERGED"),2),0)'
        out.append([code, ZONE_D_BILINGUAL_TITLES.get(code, sr[1]), repo_f, algo_f, f"=IFERROR(B{beta_row1+idx},0)", f"=IFERROR(B{entropy_row1+idx},0)", open_w_f, mean_c_f])
    return out


def sealed_formula_set(extra_rows: list[list[Any]] | None = None) -> frozenset[str]:
    dyn = {str(c) for r in (extra_rows or []) for c in r if isinstance(c, str) and c.startswith("=")}
    return frozenset(SIBLING_FORMULAS.values()) | frozenset(ZONE_A_NOTE_FORMULAS.values()) | dyn
