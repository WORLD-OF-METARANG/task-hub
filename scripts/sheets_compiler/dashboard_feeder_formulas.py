"""Sealed Dynamic Formula Builders for Tier-2 Chart Feeders (1001..1006), Zone B & Zone D (<= 126 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.alltime_history_formulas import sci_alltime_tasks_formula
from sheets_compiler.page1_hover_and_i18n import BANNER_BILINGUAL_SUBTITLES, zone_b_bilingual_note

SCI_REPO_FORMULAS: dict[str, str] = {
    "SCI-01": '=IFERROR(COUNTIFS(Repo_Readmes_Master!D$3:D$200,"ai-agents-mcp",Repo_Readmes_Master!H$3:H$200,"ai")+COUNTIF(Repo_Registry!E$3:E$200,"automated-media-intelligence"),0)',
    "SCI-02": '=IFERROR(COUNTIFS(Repo_Readmes_Master!D$3:D$200,"ai-agents-mcp",Repo_Readmes_Master!H$3:H$200,"core")+COUNTIF(Repo_Registry!E$3:E$200,"ai-codebase-intelligence")+COUNTIF(Repo_Registry!E$3:E$200,"algorithmic-specifications")+COUNTIF(Repo_Registry!E$3:E$200,"contract-bridge-specs")+COUNTIF(Repo_Registry!E$3:E$200,"shared-client-runtime-sdk"),0)',
    "SCI-03": '=IFERROR(COUNTIF(Repo_Registry!E$3:E$200,"blockchain-cryptography"),0)',
    "SCI-04": '=IFERROR(COUNTIF(Repo_Registry!E$3:E$200,"3d-spatial-unity")+COUNTIFS(Repo_Registry!E$3:E$200,"backend-distributed",Repo_Registry!D$3:D$200,"*3d*")+COUNTIFS(Repo_Registry!E$3:E$200,"backend-distributed",Repo_Registry!D$3:D$200,"*map*")+COUNTIFS(Repo_Registry!E$3:E$200,"frontend-engineering",Repo_Registry!D$3:D$200,"*3d*")+COUNTIFS(Repo_Registry!E$3:E$200,"frontend-engineering",Repo_Registry!D$3:D$200,"*map*"),0)',
    "SCI-05": '=IFERROR(COUNTIFS(Repo_Readmes_Master!D$3:D$200,"backend-distributed",Repo_Readmes_Master!C$3:C$200,"<>*3d*",Repo_Readmes_Master!C$3:C$200,"<>*map*",Repo_Readmes_Master!E$3:E$200,"<>i18n-json")+COUNTIF(Repo_Registry!E$3:E$200,"notification-routing"),0)',
    "SCI-06": '=IFERROR(COUNTIF(Repo_Registry!E$3:E$200,"devops-cybersecurity")+COUNTIF(Repo_Registry!E$3:E$200,"devsecops-automation"),0)',
    "SCI-07": '=IFERROR(COUNTIF(Repo_Registry!E$3:E$200,"ui-ux-design-systems")+COUNTIF(Repo_Readmes_Master!E$3:E$200,"i18n-json")+COUNTIFS(Repo_Registry!E$3:E$200,"frontend-engineering",Repo_Registry!D$3:D$200,"<>*3d*",Repo_Registry!D$3:D$200,"<>*map*"),0)',
    "SCI-08": '=IFERROR(COUNTIF(Repo_Registry!E$3:E$200,"architecture-topology")+COUNTIF(Repo_Registry!E$3:E$200,"executive-architecture-rfcs")+COUNTIF(Repo_Registry!E$3:E$200,"governance-*"),0)',
}

SCI_ALGO_FORMULAS: dict[str, str] = {
    "SCI-01": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"ai-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-media"),0)',
    "SCI-02": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"multiverse-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-graph")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-algorithms")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"shared-*"),0)',
    "SCI-03": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"dao-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"contracts-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"token-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"defi-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"blockchain-*"),0)',
    "SCI-04": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*3d*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"map-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"geo-*"),0)',
    "SCI-05": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-microservices")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-core")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"faqhub-a*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"admin-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-router"),0)',
    "SCI-06": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"ci-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"audit-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"security-*"),0)',
    "SCI-07": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"ui-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"i18n-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*js")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-web"),0)',
    "SCI-08": '=IFERROR(COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-hub")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"*-topology")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,"executive-*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,".*")+COUNTIF(Core_Algorithms_Registry!B$3:B$500,"SHEET_CELL_FORMULA"),0)',
}

_BRANCH_PARITY_TEXT = '=(COUNTA(Repo_Registry!C$3:C$200)-COUNTIFS(Remediation_Waves!F$3:F$200,"*ADMINLOCK*",Remediation_Waves!O$3:O$200,"<>MERGED"))&"/"&COUNTA(Repo_Registry!C$3:C$200)&" Protected"'
_BRANCH_PARITY_RATIO = '=(COUNTA(Repo_Registry!C$3:C$200)-COUNTIFS(Remediation_Waves!F$3:F$200,"*ADMINLOCK*",Remediation_Waves!O$3:O$200,"<>MERGED"))&"/"&COUNTA(Repo_Registry!C$3:C$200)'
_BRANCH_PARITY_BAND = '=IF(COUNTIFS(Remediation_Waves!F$3:F$200,"*ADMINLOCK*",Remediation_Waves!O$3:O$200,"<>MERGED")=0,"100% Enforced","Gap: "&COUNTIFS(Remediation_Waves!F$3:F$200,"*ADMINLOCK*",Remediation_Waves!O$3:O$200,"<>MERGED")&" AdminLock")'


def _sci_wave_tokens(r_a: int) -> str:
    return f'SUMPRODUCT((Remediation_Waves!D$3:D$200=A{r_a})*(Remediation_Waves!O$3:O$200<>"MERGED")*(LEN(TRIM(Remediation_Waves!F$3:F$200))>0)*(LEN(Remediation_Waves!F$3:F$200)-LEN(SUBSTITUTE(Remediation_Waves!F$3:F$200,",",""))+1))'


def build_dynamic_tier2_feeders(sci_codes: list[str], zd_r0: int, t2_r0: int) -> tuple[list[list[Any]], dict[str, int]]:
    t2: list[list[Any]] = [["TIER_2_STATISTICAL_FEEDERS_START", "COLLAPSED_GROUP", "Machine-readable statistical feeders driving Charts 1001..1006"]]
    rmap: dict[str, int] = {}

    def _add(key: str, tag: str, hdr: list[str], rows: list[list[Any]]) -> None:
        r_first = t2_r0 + len(t2) + 2
        r_last, b_r = r_first + len(rows) - 1, r_first - 2
        rmap[key] = r_first
        t2.extend([[tag, f"=COUNTA(A{r_first}:A{r_last})", f'="Statistical feeder ("&B{b_r}&" live series rows)"'], hdr, *rows])

    b0 = t2_r0 + len(t2) + 2
    beta = [[c, f"=IFERROR(ROUND(E{b0+i}/(E{b0+i}+F{b0+i}),4),0.5)", f"=IFERROR(ROUND(MAX(0,B{b0+i}-1.96*SQRT((B{b0+i}*(1-B{b0+i}))/(E{b0+i}+F{b0+i}+1))),4),0)", f"=IFERROR(ROUND(MIN(1,B{b0+i}+1.96*SQRT((B{b0+i}*(1-B{b0+i}))/(E{b0+i}+F{b0+i}+1))),4),1)", f"=IFERROR(ROUND(2+C{zd_r0+i}*3.5+D{zd_r0+i}*0.8+SQRT(MAX(0,H{b0+i})),2),5)", f"=IFERROR(ROUND(1+0.35*{_sci_wave_tokens(b0+i)},2),1)", f"=IFERROR(ROUND(D{zd_r0+i}/MAX(1,C{zd_r0+i}),4),0)", sci_alltime_tasks_formula(c)] for i, c in enumerate(sci_codes)]
    _add("beta", "FEEDER_BETA_POSTERIORS", ["beta_sci_branch", "posterior_mean", "ci95_low", "ci95_high", "alpha_param", "beta_param", "algo_density", "alltime_branch_tasks"], beta)

    m0 = t2_r0 + len(t2) + 2
    mk_specs = [
        ("BACKLOG", "3.4", '=IFERROR(COUNTIF(Issues_Queue!E$3:E$1000,"IN_HUB")+COUNTIF(Remediation_Waves!O$3:O$200,"AWAITING_PR"),1)'),
        ("SCHEDULED", "2.9", '=IFERROR(COUNTIF(Remediation_Waves!O$3:O$200,"AWAITING_PR")+COUNTIF(Issues_Queue!F$3:F$1000,"DISPATCHED*"),1)'),
        ("IN_PROGRESS", "2.2", '=IFERROR(MAX(1,COUNTIF(Remediation_Waves!O$3:O$200,"PR_OPEN_CI_RUNNING")+COUNTIF(Issues_Queue!E$3:E$1000,"IN_HUB")),1)'),
        ("ARBITRATION_REVIEW", "1.3", '=IFERROR(MAX(1,COUNTIF(Remediation_Waves!O$3:O$200,"READY_TO_MERGE")+COUNTIF(Remediation_Waves!O$3:O$200,"STAGED_ON_STAGING")+COUNTIF(Remediation_Waves!O$3:O$200,"MERGED")+ROUND(COUNTIF(Issues_Queue!E$3:E$1000,"COMPLETED")/10,0)),1)'),
    ]
    markov = [[st, f"=IFERROR(ROUND({bs}+E{m0+i}/MAX(1,SUM(E${m0}:E${m0+3})),4),{bs})", f"=IFERROR(ROUND(MIN(0.99,MAX(0.65,0.98-0.03*B{m0+i})),4),0.85)", f"=IFERROR(ROUND(1-C{m0+i},4),0.15)", af, f"=IFERROR(ROUND(B{m0+i}*5.5,2),10)", f"=IFERROR(ROUND(D{m0+i}*100,2),15)"] for i, (st, bs, af) in enumerate(mk_specs)]
    _add("markov", "FEEDER_MARKOV_LIFECYCLE", ["lifecycle_state", "expected_steps", "completion_prob", "sla_breach_hazard_24h", "active_tasks", "dwell_hours", "hazard_pct"], markov)

    d0 = t2_r0 + len(t2) + 2
    dag = [[
        f'=IFERROR(INDEX(Remediation_Waves!E$3:E$200,{k}),"repo-"&{k})',
        f"=IFERROR(ROUND(100*(1-EXP(-(D{d0+k-1}*0.012+F{d0+k-1}*0.035+G{d0+k-1}*0.018))),2),25)",
        f"=IFERROR(ROUND(100*(1-EXP(-(D{d0+k-1}*0.014+E{d0+k-1}*0.12+G{d0+k-1}*0.02))),2),0)",
        f"=IFERROR(ROUND(INDEX(Remediation_Waves!C$3:C$200,MATCH(A{d0+k-1},Remediation_Waves!E$3:E$200,0)),2),0)",
        f'=IFERROR(IF(INDEX(Remediation_Waves!O$3:O$200,MATCH(A{d0+k-1},Remediation_Waves!E$3:E$200,0))="MERGED",0,IF(LEN(TRIM(INDEX(Remediation_Waves!F$3:F$200,MATCH(A{d0+k-1},Remediation_Waves!E$3:E$200,0))))=0,0,LEN(INDEX(Remediation_Waves!F$3:F$200,MATCH(A{d0+k-1},Remediation_Waves!E$3:E$200,0)))-LEN(SUBSTITUTE(INDEX(Remediation_Waves!F$3:F$200,MATCH(A{d0+k-1},Remediation_Waves!E$3:E$200,0)),",",""))+1)),0)',
        f'=IFERROR(COUNTIF(Master_Task_Backlog!P$3:P$500,"*"&A{d0+k-1}&"*")+COUNTIF(Core_Algorithms_Registry!D$3:D$500,A{d0+k-1}),0)',
        f'=IFERROR(SUMIF(Master_Task_Backlog!O$3:O$500,A{d0+k-1},Master_Task_Backlog!N$3:N$500)+SUMIF(Master_Task_Backlog!O$3:O$500,"WORLD-OF-METARANG/"&A{d0+k-1},Master_Task_Backlog!N$3:N$500),0)',
    ] for k in range(1, 13)]
    _add("dag", "FEEDER_DAG_CASCADE", ["repo_slug", "bri_blast_radius", "dag_cascade_prob_pct", "criticality_score", "open_findings", "ancestors", "descendants"], dag)

    f0 = t2_r0 + len(t2) + 2
    vel_f = '=IFERROR(ROUND(MAX(2.5,(B$15+COUNTIF(Remediation_Waves!O$3:O$200,"MERGED")*3+B$9)/30),2),4.5)'
    fan = [[f"D{hd}", "=IFERROR(ROUND(B$16,0),0)" if i == 0 else f"=IFERROR(ROUND(MAX(0,B${f0}-F{f0+i}*G{f0+i}*0.96),0),0)", "=IFERROR(ROUND(B$16,0),0)" if i == 0 else f"=IFERROR(ROUND(MAX(0,B{f0+i}+0.84*SQRT(MAX(1,F{f0+i}*G{f0+i}))),0),0)", "=IFERROR(ROUND(B$16,0),0)" if i == 0 else f"=IFERROR(ROUND(MAX(0,B{f0+i}+1.65*SQRT(MAX(1,F{f0+i}*G{f0+i}))),0),0)", "=IFERROR(ROUND(B$16,2),0)" if i == 0 else f"=IFERROR(ROUND(MAX(0,E${f0}-F{f0+i}*G{f0+i}),2),0)", vel_f, f"=IFERROR(VALUE(MID(A{f0+i},2,9)),{hd})"] for i, hd in enumerate((0, 7, 14, 21, 30, 45))]
    _add("fan", "FEEDER_BURNDOWN_FAN", ["horizon_label", "p50_median_open", "p80_upper_open", "p95_worst_open", "deterministic_target", "daily_velocity", "horizon_day"], fan)

    e0 = t2_r0 + len(t2) + 2
    ent = [[c, f"=IFERROR(ROUND(MIN(0.96,MAX(0.35,LN(1+C{zd_r0+i}+D{zd_r0+i}/2)/LN(2+F{e0+i}+G{zd_r0+i}))),4),0.5)", f"=IFERROR(ROUND(D{zd_r0+i}/MAX(1,C{zd_r0+i}),4),0)", f"=IFERROR(ROUND(C{zd_r0+i}*100/MAX(1,B$8),2),0)", f"=IFERROR(ROUND({_sci_wave_tokens(e0+i)}*100/MAX(1,B$16),2),0)", f"=IFERROR(MAX(2,C{zd_r0+i}+ROUND(D{zd_r0+i}/2,0)+ROUND(SQRT(MAX(0,H{b0+i}))*C{zd_r0+i}/MAX(1,B$8),0)),2)", f"=IFERROR(ROUND((0.6*B{e0+i}+0.4*B{b0+i})*100,2),50)"] for i, c in enumerate(sci_codes)]
    _add("entropy", "FEEDER_SHANNON_ENTROPY", ["entropy_sci_branch", "shannon_entropy_norm", "algo_density", "repo_share_pct", "finding_share_pct", "specialists", "health_index"], ent)

    z0 = t2_r0 + len(t2) + 2
    z_specs = [
        ("GPI", lambda r: f"=IFERROR(ROUND((G{r}-85)/4,4),0)", '=IFERROR(ROUND((COUNTIF(Automations_Registry!B$3:B$200,"IMPLEMENTED_HEALTHY")+COUNTIF(Automations_Registry!B$3:B$200,"IMPLEMENTED_NEEDS_FIX")*0.75)*100/MAX(1,COUNTA(Automations_Registry!A$3:A$200)),2),91)'),
        ("CDR", lambda r: f"=IFERROR(ROUND((G{r}-98)/2,4),0)", '=IFERROR(ROUND(COUNTIF(Repo_Registry!H$3:H$200,"ci-actions@v2*")*100/MAX(1,COUNTA(Repo_Registry!C$3:C$200)),2),98)'),
        ("AOR", lambda r: f"=IFERROR(ROUND((G{r}-68)/6,4),0)", '=IFERROR(ROUND(COUNTIFS(Core_Algorithms_Registry!B$3:B$500,"<>SHEET_CELL_FORMULA",Core_Algorithms_Registry!J$3:J$500,"LOCKED*")*100/MAX(1,COUNTIF(Core_Algorithms_Registry!B$3:B$500,"<>SHEET_CELL_FORMULA")),2),68)'),
        ("TTFG", lambda r: f"=IFERROR(ROUND((4.5-G{r})/0.8,4),0)", '=IFERROR(ROUND(3.5+COUNTIF(Issues_Queue!E$3:E$1000,"IN_HUB")*4.5/MAX(1,COUNTA(Issues_Queue!A$3:A$1000)),2),4.5)'),
        ("BRI", lambda r: f"=IFERROR(ROUND((52-G{r})/10,4),0)", f"=IFERROR(ROUND(AVERAGE(B{d0}:B{d0+11}),2),38)"),
        ("CCR", lambda r: f"=IFERROR(ROUND((G{r}-82)/5,4),0)", '=IFERROR(ROUND((COUNTA(Forensic_Bugs_Tracker!A$3:A$600)-COUNTIFS(Forensic_Bugs_Tracker!C$3:C$600,"CRITICAL",Forensic_Bugs_Tracker!H$3:H$600,"CREATED*"))*100/MAX(1,COUNTA(Forensic_Bugs_Tracker!A$3:A$600)),2),85)'),
        ("DCR", lambda r: f"=IFERROR(ROUND((G{r}-95)/4,4),0)", '=IFERROR(ROUND((COUNTIF(Repo_Readmes_Master!K$3:K$200,"7/7*")+COUNTIF(Repo_Readmes_Master!I$3:I$200,"STAGED*"))*50/MAX(1,COUNTA(Repo_Readmes_Master!A$3:A$200)),2),93)'),
    ]
    z_rows = [[mk, zf(z0 + i), "=2", "=-2", "=3", "=-3", lvf] for i, (mk, zf, lvf) in enumerate(z_specs)]
    _add("zscore", "FEEDER_ZSCORE_CONTROL", ["governance_metric", "z_score", "upper_2sigma", "lower_2sigma", "upper_3sigma", "lower_3sigma", "live_value"], z_rows)
    return t2, rmap


def build_dynamic_zone_b_rows(metrics: list[str], zb_r0: int, z_r0: int, fan_r0: int) -> list[list[Any]]:
    zb: list[list[Any]] = [["ZONE_B_EXECUTIVE_PULSE_KPIS", *BANNER_BILINGUAL_SUBTITLES["ZONE_B_EXECUTIVE_PULSE_KPIS"]]]
    for i, mk in enumerate(metrics):
        r, sr = zb_r0 + i, z_r0 + i
        zb.append([f"KPI_{mk}", f"=IFERROR(G{sr},0)", f'="+/-"&TEXT(C{sr},"0.0")&"s Band ["&D{sr}&","&C{sr}&"]"', f"=IFERROR(B{sr},0)", f'=IF(ABS(D{r})<=2,"IN_CONTROL",IF(ABS(D{r})<=3,"WARN_2SIGMA","OUT_OF_CONTROL"))', _BRANCH_PARITY_TEXT, f"=SPARKLINE(B{sr}:G{sr})", zone_b_bilingual_note(mk, r, sr)])
    pr = zb_r0 + len(metrics)
    zb.append(["KPI_BRANCH_PARITY", _BRANCH_PARITY_RATIO, _BRANCH_PARITY_BAND, '=IFERROR(ROUND(-COUNTIFS(Remediation_Waves!F$3:F$200,"*ADMINLOCK*",Remediation_Waves!O$3:O$200,"<>MERGED")*0.4,4),0)', f'=IF(ABS(D{pr})<=2,"IN_CONTROL",IF(ABS(D{pr})<=3,"WARN_2SIGMA","OUT_OF_CONTROL"))', _BRANCH_PARITY_TEXT, f"=SPARKLINE(B{fan_r0}:B{fan_r0+5})", zone_b_bilingual_note("BRANCH_PARITY", pr)])
    return zb
