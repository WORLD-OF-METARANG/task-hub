"""Reactive 15-Tab Google Sheets Formula Registry for Page 1 Dashboard_Summary (<= 122 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.dashboard_feeder_formulas import SCI_ALGO_FORMULAS, SCI_REPO_FORMULAS

_FBT_CLOSED_SUM = (
    'COUNTIF(Forensic_Bugs_Tracker!H2:H500,"COMPLETED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"SELF_REMEDIATED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"REMEDIATED_BY_PEER")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"SKIPPED_ALREADY_CLOSED")'
    '+COUNTIF(Forensic_Bugs_Tracker!H2:H500,"CLOSED_ON_GITHUB")'
)

SIBLING_FORMULAS: dict[str, str] = {
    "repositories": "=IFERROR(COUNTA(Repo_Registry!C2:C200),0)",
    "total_repositories": "=IFERROR(COUNTA(Repo_Registry!A2:A200),0)",
    "verified_completions": (
        '=IFERROR(COUNTIF(INDEX(Issues_Queue!A2:AI1000,0,MATCH("hub_status",Issues_Queue!A1:AI1,0)),"COMPLETED"),'
        'IFERROR(COUNTIF(INDEX(Issues_Queue!A2:Q1000,0,MATCH("hub_status",Issues_Queue!A1:Q1,0)),"COMPLETED"),0))'
    ),
    "total_verified_xp": "=IFERROR(ROUND(SUM(Contributors_Master!L2:L200),1),0)",
    "org_net_total_xp": "=IFERROR(ROUND(SUM(Contributors_Master!Q2:Q200),1),0)",
    "total_tasks": "=IFERROR(COUNTA(Issues_Queue!A2:A1000),0)",
    "forensic_findings_total": "=IFERROR(COUNTA(Forensic_Bugs_Tracker!A2:A500),0)",
    "open_forensic_findings": f"=IFERROR(COUNTA(Forensic_Bugs_Tracker!A2:A500)-({_FBT_CLOSED_SUM}),0)",
    "closed_forensic_findings": f"=IFERROR({_FBT_CLOSED_SUM},0)",
    "total_open_signals_scored": '=IFERROR(SUMPRODUCT((LEN(TRIM(Remediation_Waves!F2:F200))>0)*(Remediation_Waves!O2:O200<>"MERGED")*(LEN(Remediation_Waves!F2:F200)-LEN(SUBSTITUTE(Remediation_Waves!F2:F200,",",""))+1)),0)',
    "open_critical_high_findings": (
        '=IFERROR(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"CREATED*")'
        '+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"CREATED*")'
        '+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"STAGED*")'
        '+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"STAGED*"),0)'
    ),
    "historical_tasks_total": "=IFERROR(COUNTA(Historical_Tasks_Catalog!A2:A3000),0)",
    "core_algorithms_total": "=IFERROR(COUNTA(Core_Algorithms_Registry!A2:A200),0)",
    "abi_and_lockfile_advisories": '=IFERROR(COUNTIFS(Remediation_Waves!F2:F200,"*ABI*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F2:F200,"*LIVE-LOCK-*",Remediation_Waves!O2:O200,"<>MERGED"),0)',
    "governance_standardization_gaps": '=IFERROR(COUNTIFS(Remediation_Waves!F2:F200,"*GOV-PLANE-*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Remediation_Waves!F2:F200,"*DNA*",Remediation_Waves!O2:O200,"<>MERGED")+COUNTIFS(Forensic_Bugs_Tracker!A2:A500,"*GOV*",Forensic_Bugs_Tracker!H2:H500,"CREATED*"),0)',
    "coupled_remediation_waves_total": "=IFERROR(COUNTUNIQUE(Remediation_Waves!A2:A200),0)",
    "tier0_gov_waves_remaining": '=IFERROR(COUNTUNIQUEIFS(Remediation_Waves!A2:A200,Remediation_Waves!A2:A200,"GOV-WAVE-*",Remediation_Waves!O2:O200,"<>MERGED"),0)',
    "active_next_solver_target": '=IFERROR(INDEX(FILTER(Remediation_Waves!A2:A200&" ["&Remediation_Waves!B2:B200&"] "&Remediation_Waves!E2:E200&" ("&Remediation_Waves!O2:O200&")",Remediation_Waves!O2:O200<>"MERGED"),1),"ALL_WAVES_MERGED")',
    "waves_solver_progress": '=IFERROR((COUNTIF(Remediation_Waves!O2:O200,"MERGED")+COUNTIF(Remediation_Waves!O2:O200,"STAGED_ON_STAGING"))&"/"&COUNTA(Remediation_Waves!A2:A200)&" Merged/Staged ("&COUNTIF(Remediation_Waves!O2:O200,"READY_TO_MERGE")&" Ready)",0)',
    "inquiry_bench_status": '=IFERROR(Inquiry_Prompt_Bench!B1&" | "&Inquiry_Prompt_Bench!H1,"UNSET")',
    "dao_had_e_tasar_net_units": "=IFERROR(SUM(DAO_Prompt_Votes!L2:L200),0)",
    "discussions_published_total": '=IFERROR(COUNTIF(Discussions_Queue!F2:F1000,"PUBLISHED*"),0)',
    "readme_7lang_synced_repos": '=IFERROR(COUNTIF(Repo_Readmes_Master!K2:K200,"7/7*")&"/"&COUNTA(Repo_Readmes_Master!A2:A200),"0/0")',
    "template_schema_active_fields": "=IFERROR(COUNTA(Template_Schema!E2:E200),0)",
    "master_backlog_tracked_items": "=IFERROR(COUNTA(Master_Task_Backlog!B2:B500),0)",
    "automations_health_rollup": '=IFERROR(COUNTIF(Automations_Registry!B2:B200,"IMPLEMENTED_HEALTHY")&"/"&COUNTA(Automations_Registry!A2:A200)&" Healthy ("&COUNTIF(Automations_Registry!B2:B200,"IMPLEMENTED_NEEDS_FIX")&" Fix)",0)',
    "audit_version": '=IFERROR(INDEX(Org_Audit_Snapshots!B2:B100,COUNTA(Org_Audit_Snapshots!A2:A100)),"AUDIT-LIVE")',
    "synced_at_utc": '=IFERROR(INDEX(Org_Audit_Snapshots!C2:C100,COUNTA(Org_Audit_Snapshots!A2:A100)),"LIVE")',
}

ZONE_A_NOTE_FORMULAS: dict[str, str] = {
    "total_repositories": '="Dynamic active registry ("&COUNTA(Repo_Registry!A2:A200)&" repos, zero-hardcode)"',
    "open_critical_high_findings": '="CRITICAL="&(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"CRITICAL",Forensic_Bugs_Tracker!H2:H500,"STAGED*"))&" | HIGH="&(COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"CREATED*")+COUNTIFS(Forensic_Bugs_Tracker!C2:C500,"HIGH",Forensic_Bugs_Tracker!H2:H500,"STAGED*"))',
    "abi_and_lockfile_advisories": '="ABIGaps="&COUNTIFS(Remediation_Waves!F2:F200,"*ABI*",Remediation_Waves!O2:O200,"<>MERGED")&" | LockfileRepos="&COUNTIFS(Remediation_Waves!F2:F200,"*LIVE-LOCK-*",Remediation_Waves!O2:O200,"<>MERGED")',
    "governance_standardization_gaps": '="GovPlaneSlices="&COUNTIFS(Remediation_Waves!F2:F200,"*GOV-PLANE-*",Remediation_Waves!O2:O200,"<>MERGED")&" | DNAGaps="&COUNTIFS(Remediation_Waves!F2:F200,"*DNA*",Remediation_Waves!O2:O200,"<>MERGED")',
    "multi_source_control_plane": '="GitHub:"&COUNTA(Repo_Registry!A2:A200)&"repos | Automations:"&COUNTA(Automations_Registry!A2:A200)&" | DAO:"&COUNTA(DAO_Prompt_Votes!A2:A200)&"votes | Google:16TabSheets | CitizenAPI:api.metarang.com"',
}


def build_zone_a_rows(n_repos: int, signals: dict[str, Any], now_iso: str) -> list[list[Any]]:
    _ = (signals, now_iso)
    sf, nf = SIBLING_FORMULAS, ZONE_A_NOTE_FORMULAS
    return [
        ["telemetry_schema_version", "TELEMETRY_SCHEMA_V3", "EN-Only Clean Navy-Teal Macro Command Deck (16-Tab Reactive Control Plane)"],
        ["random_seed_lock", 20261226, "Deterministic Beta, Absorbing Markov & Monte-Carlo seed"],
        ["repositories", n_repos, "Compiled repo-registry.json baseline lock"],
        ["total_repositories", sf["total_repositories"], nf["total_repositories"]],
        ["verified_completions", sf["verified_completions"], "Live COMPLETED tasks from Issues_Queue (header-matched)"],
        ["total_verified_xp", sf["total_verified_xp"], "Live verified XP sum from Contributors_Master!L2:L200"],
        ["org_net_total_xp", sf["org_net_total_xp"], "Live net total XP sum from Contributors_Master!Q2:Q200"],
        ["total_tasks", sf["total_tasks"], "Live indexed tasks from Issues_Queue!A2:A1000"],
        ["forensic_findings_total", sf["forensic_findings_total"], "Live count from Forensic_Bugs_Tracker!A2:A500"],
        ["open_forensic_findings", sf["open_forensic_findings"], "Live open findings in Forensic_Bugs_Tracker"],
        ["closed_forensic_findings", sf["closed_forensic_findings"], "Live closed/remediated findings in Forensic_Bugs_Tracker"],
        ["total_open_signals_scored", sf["total_open_signals_scored"], "Live unmerged comma-token count across Remediation_Waves!F2:F200"],
        ["open_critical_high_findings", sf["open_critical_high_findings"], nf["open_critical_high_findings"]],
        ["historical_tasks_total", sf["historical_tasks_total"], "Live count from Historical_Tasks_Catalog!A2:A3000"],
        ["core_algorithms_total", sf["core_algorithms_total"], "Live count from Core_Algorithms_Registry!A2:A200"],
        ["abi_and_lockfile_advisories", sf["abi_and_lockfile_advisories"], nf["abi_and_lockfile_advisories"]],
        ["governance_standardization_gaps", sf["governance_standardization_gaps"], nf["governance_standardization_gaps"]],
        ["hb02_auto_wakeup_policy", "ACTIVE_EDGE_WAKEUP_2.0H", "Edge cron + watchdog auto-dispatch >= 2.0h (< 3.0h SLA); Bale alert separated"],
        ["multi_source_control_plane", "4/4_PLANES_ONLINE", nf["multi_source_control_plane"]],
        ["bot1001_auto_rca_preflight", "READY_ZERO_PROMPT", "workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch"],
        ["coupled_remediation_waves_total", sf["coupled_remediation_waves_total"], "Live distinct waves via COUNTUNIQUE(Remediation_Waves!A2:A200)"],
        ["tier0_gov_waves_remaining", sf["tier0_gov_waves_remaining"], "Live unmerged Tier-0 GOV-WAVE-* via COUNTUNIQUEIFS"],
        ["active_next_solver_target", sf["active_next_solver_target"], "Live head unmerged solver target in Remediation_Waves"],
        ["waves_solver_progress", sf["waves_solver_progress"], "Live Merged/Staged & Ready rollup from Remediation_Waves!O2:O200"],
        ["inquiry_bench_status", sf["inquiry_bench_status"], "Live active wave & readiness from Inquiry_Prompt_Bench!B1 & H1"],
        ["dao_had_e_tasar_net_units", sf["dao_had_e_tasar_net_units"], "Live Had-e-Tasar net effective units from DAO_Prompt_Votes!L2:L200"],
        ["discussions_published_total", sf["discussions_published_total"], "Live PUBLISHED* count from Discussions_Queue!F2:F1000"],
        ["readme_7lang_synced_repos", sf["readme_7lang_synced_repos"], "Live 7/7 locale sync ratio from Repo_Readmes_Master!K2:K200"],
        ["template_schema_active_fields", sf["template_schema_active_fields"], "Live active schema fields from Template_Schema!E2:E200"],
        ["master_backlog_tracked_items", sf["master_backlog_tracked_items"], "Live tracked backlog tasks from Master_Task_Backlog!B2:B500"],
        ["automations_health_rollup", sf["automations_health_rollup"], "Live automation health rollup from Automations_Registry!B2:B200"],
        ["audit_version", sf["audit_version"], "Latest audit release from Org_Audit_Snapshots!B2:B100"],
        ["synced_at_utc", sf["synced_at_utc"], "Latest snapshot timestamp from Org_Audit_Snapshots!C2:C100"],
    ]


def build_zone_d_sci_rows(sci_rows: list[list[Any]], first_sci_row1: int, beta_row1: int = 78, entropy_row1: int = 116) -> list[list[Any]]:
    out: list[list[Any]] = []
    for idx, sr in enumerate(sci_rows):
        code, r1 = str(sr[0]), first_sci_row1 + idx
        repo_f = SCI_REPO_FORMULAS.get(code, "=IFERROR(COUNTA(Repo_Registry!A$2:A$200),0)")
        algo_f = SCI_ALGO_FORMULAS.get(code, "=IFERROR(COUNTA(Core_Algorithms_Registry!A$2:A$200),0)")
        open_w_f = f'=IFERROR(COUNTIFS(Remediation_Waves!D$2:D$200,A{r1},Remediation_Waves!O$2:O$200,"<>MERGED"),0)'
        mean_c_f = f'=IFERROR(ROUND(AVERAGEIFS(Remediation_Waves!C$2:C$200,Remediation_Waves!D$2:D$200,A{r1},Remediation_Waves!O$2:O$200,"<>MERGED"),2),0)'
        out.append([code, sr[1], repo_f, algo_f, f"=IFERROR(B{beta_row1+idx},0)", f"=IFERROR(B{entropy_row1+idx},0)", open_w_f, mean_c_f])
    return out


def sealed_formula_set(extra_rows: list[list[Any]] | None = None) -> frozenset[str]:
    dyn = {str(c) for r in (extra_rows or []) for c in r if isinstance(c, str) and c.startswith("=")}
    return frozenset(SIBLING_FORMULAS.values()) | frozenset(ZONE_A_NOTE_FORMULAS.values()) | dyn
