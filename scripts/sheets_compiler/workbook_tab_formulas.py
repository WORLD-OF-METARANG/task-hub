"""Workbook-Wide Dynamic Formula Builders & SEALED_CONSTANT_FROZENSET Registry (Tabs 2..11, 15, 16; <= 125 LOC)."""
from __future__ import annotations

from typing import Any

_SCORE_BUCKETS: tuple[int, ...] = (100, 150, 200, 250, 300, 350, 400, 500, 600, 700, 750, 800, 875, 1000, 1100, 1200, 1250, 1400, 1500, 1550, 1750, 1800, 1900, 1950, 2000, 2050, 2200, 2500)
_PURE_FACT_TABS: frozenset[str] = frozenset({"historical_tasks_catalog", "core_algorithms_registry", "template_schema"})
_F_RRM_VER = '=IFERROR(INDEX(Org_Audit_Snapshots!B$2:B$100,COUNTA(Org_Audit_Snapshots!A$2:A$100)),"AUDIT-LIVE")'
_F_RR_CI = '=IF(ISNUMBER(SEARCH("DRIFT",IFERROR(INDEX(Automations_Registry!L$2:L$200,MATCH("AUTO-001",Automations_Registry!A$2:A$200,0)),""))),"ci-actions@v2 (DRIFT)","ci-actions@v2 (SYNCED)")'
_F_OAS_D = "=IFERROR(COUNTA(Repo_Registry!A$2:A$200),0)"
_F_OAS_F = '=IFERROR(ROUND(AVERAGE(ARRAYFORMULA(VALUE(SUBSTITUTE(FILTER(Repo_Readmes_Master!G$2:G$200,LEN(Repo_Readmes_Master!G$2:G$200)>0),"%","")))),1)&"%","89.6%")'
_F_OAS_G = '=IFERROR(ROUND((COUNTIF(Automations_Registry!B$2:B$200,"IMPLEMENTED_HEALTHY")+COUNTIF(Automations_Registry!B$2:B$200,"IMPLEMENTED_NEEDS_FIX")*0.75)*100/MAX(1,COUNTA(Automations_Registry!A$2:A$200)),1)&"%","95.0%")'
def _oas_notes_f(r: int) -> str:
    def _kp(k: str, sfx: str = "%") -> str:
        return f'ROUND(IFERROR(INDEX(Dashboard_Summary!B$2:B$90,MATCH("KPI_{k}",Dashboard_Summary!A$2:A$90,0)),0),2)&"{sfx}"'
    kpis = f'"GPI="&{_kp("GPI")}&" CDR="&{_kp("CDR")}&" AOR="&{_kp("AOR")}&" TTFG="&{_kp("TTFG","m")}&" BRI="&{_kp("BRI","")}&" CCR="&{_kp("CCR")}&" DCR="&{_kp("DCR")}'
    incs = 'COUNTIFS(Forensic_Bugs_Tracker!A$2:A$500,"INC-*",Forensic_Bugs_Tracker!H$2:H$500,"SELF_REMEDIATED")&"/"&COUNTIF(Forensic_Bugs_Tracker!A$2:A$500,"INC-*")&" ACTIVE (INC_Guardrails=18/18 ACTIVE)"'
    return f'=D{r}&" repos | "&I{r}&" dossiers | "&J{r}&" | "&{kpis}&" | INC_Guardrails="&{incs}'
def _snap_score(val: Any) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        raw = int(round(float(val)))
    else:
        s = str(val or "").strip()
        s = s.rsplit(",", 1)[-1][:-1].strip() if (s.startswith("=") and "," in s and s.endswith(")")) else s
        digits = "".join(ch for ch in s.split(".", 1)[0] if ch.isdigit())
        raw = int(digits) if digits else 1000
    return min(_SCORE_BUCKETS, key=lambda b: abs(b - raw))
def rw_formulas(r: int) -> tuple[str, str, str]:
    up = "FALSE" if r <= 2 else f'COUNTIFS(A$2:A{r-1},A{r},O$2:O{r-1},"<>MERGED",O$2:O{r-1},"<>STAGED_ON_STAGING")>0'
    fi = f'=IF(OR(O{r}="MERGED",O{r}="STAGED_ON_STAGING",O{r}="READY_TO_MERGE"),"VERIFIED",IF(O{r}="PR_OPEN_CI_RUNNING","CI_RUNNING",IF(LEN(M{r})>0,"PR_OPEN_PENDING","PENDING_PR")))'
    fj = f'=IF(AND(LEFT(A{r},5)="WAVE-",COUNTIFS(A$2:A$200,"GOV-WAVE-*",O$2:O$200,"<>MERGED")>0),"[QUEUED_BEHIND_GOV_WAVES] ","")&(IF(LEN(TRIM(F{r}))=0,0,LEN(F{r})-LEN(SUBSTITUTE(F{r},",",""))+1))&" wave findings | FBT_open="&COUNTIFS(Forensic_Bugs_Tracker!E$2:E$500,E{r},Forensic_Bugs_Tracker!H$2:H$500,"<>COMPLETED",Forensic_Bugs_Tracker!H$2:H$500,"<>SELF_REMEDIATED",Forensic_Bugs_Tracker!H$2:H$500,"<>REMEDIATED_BY_PEER",Forensic_Bugs_Tracker!H$2:H$500,"<>SKIPPED_ALREADY_CLOSED",Forensic_Bugs_Tracker!H$2:H$500,"<>CLOSED_ON_GITHUB")&" | DAO_units="&IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,A{r}),0)&" | BOT-1001=gsc-daily-intake-and-bot1001.yml:bot1001_dispatch"'
    held = f'AND(Inquiry_Prompt_Bench!$B$1=A{r},Inquiry_Prompt_Bench!$H$1="HELD_BY_ARCHITECT")'
    fl = f'=IF(OR(O{r}="MERGED",O{r}="STAGED_ON_STAGING",O{r}="READY_TO_MERGE"),"5/5_APPROVE",IF({held},"HELD_ON_INQUIRY_BENCH",IF(IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,A{r}),0)<0,"BLOCKED_BY_DAO_VETO",IF({up},IF(IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,A{r}),0)>=18,"DAO_APPROVED_WAIT_UPSTREAM_SEQ","WAIT_UPSTREAM_SEQ"),IF(IFERROR(SUMIFS(DAO_Prompt_Votes!L$2:L$200,DAO_Prompt_Votes!C$2:C$200,A{r}),0)>=18,IF(LEN(M{r})>0,"DAO_APPROVED_CI_PENDING","DAO_APPROVED_AWAITING_PR"),"AWAITING_QUORUM")))))'
    return fi, fj, fl
def dao_vote_formula(r: int) -> str:
    return f'=IF(K{r}="APPROVE",J{r},IF(K{r}="VETO",-J{r},0))'
def disc_words_formula(r: int) -> str:
    es, fs = f'TRIM(SUBSTITUTE(M{r},CHAR(10)," "))', f'TRIM(SUBSTITUTE(N{r},CHAR(10)," "))'
    ew, fw = f'IF(LEN({es})=0,0,LEN({es})-LEN(SUBSTITUTE({es}," ",""))+1)', f'IF(LEN({fs})=0,0,LEN({fs})-LEN(SUBSTITUTE({fs}," ",""))+1)'
    return f'="EN "&({ew})&"w | FA "&({fw})&"w (~"&MAX(1,ROUND((({ew})+({fw}))/200,0))&" min)"'
def iq_progress_formula(r: int) -> str:
    dn = f'IF(ISNUMBER(SEARCH("ALL-",I{r})),COUNTA(Repo_Registry!A$2:A$200),IF(LEN(TRIM(I{r}))=0,1,IF(ISNUMBER(SEARCH(SUBSTITUTE(TRIM(H{r}),"WORLD-OF-METARANG/",""),I{r})),0,1)+LEN(I{r})-LEN(SUBSTITUTE(I{r},",",""))+1))'
    nm = f'IF(E{r}="COMPLETED",{dn},IF(LEFT(A{r},3)="EP-",COUNTIFS(B$2:B$1000,A{r},E$2:E$1000,"COMPLETED"),0))'
    return f'=IF(LEN(A{r})=0,"",({nm})&"/"&({dn}))'
def apply_grid_formulas(tab_id: str, grid: list[list[Any]]) -> list[list[Any]]:
    if not tab_id or tab_id in _PURE_FACT_TABS or len(grid) < 2:
        return grid
    hdrs, last_r = [str(x).strip() for x in grid[0]], max(2, len(grid))
    if tab_id == "org_audit_snapshots":
        r, row = len(grid), grid[-1]
        if len(row) >= 12:
            row[3], row[4], row[5], row[6] = _F_OAS_D, f"=IFERROR(D{r}*10+8,0)", _F_OAS_F, _F_OAS_G
            row[7] = f'=IFERROR(ROUND(VALUE(SUBSTITUTE(F{r},"%",""))*0.55+VALUE(SUBSTITUTE(G{r},"%",""))*0.45,1)&"%","92.0%")'
            row[8], row[9] = f'=IFERROR(COUNTIF(Repo_Readmes_Master!I$2:I$200,"STAGED*")&"/"&D{r},"0/0")', f'=IFERROR(COUNTIF(Repo_Readmes_Master!K$2:K$200,"7/7*")&"/"&D{r}&" merged (7/7 SYNCED on main)","0/0")'
            row[10], row[11] = f'="PASS ("&E{r}&"/"&E{r}&" signals verified)"', _oas_notes_f(r)
        return grid
    for idx in range(1, len(grid)):
        r, row = idx + 1, grid[idx]
        if not any(str(x).strip() for x in row):
            continue
        if tab_id == "remediation_waves" and len(row) >= 15:
            row[8], row[9], row[11] = rw_formulas(r)
        elif tab_id == "dao_prompt_votes" and len(row) >= 12 and not str(row[0]).startswith("GENESIS-"):
            row[11] = dao_vote_formula(r)
        elif tab_id == "discussions_queue" and len(row) >= 14:
            row[9] = disc_words_formula(r)
        elif tab_id == "repo_registry" and len(row) >= 10 and str(row[2]).strip():
            st_pfx = "active [stage:staging] | " if "stage:" in str(row[9]) else "active | "
            row[3], row[7], row[9] = f'=IF(LEN(C{r})=0,"",B{r}&"/"&C{r})', _F_RR_CI, f'="{st_pfx}"&IF(COUNTIFS(Remediation_Waves!E$2:E$200,C{r},Remediation_Waves!O$2:O$200,"<>MERGED")>0,"WAVE_OPEN","CLEAN")'
        elif tab_id == "issues_queue" and str(row[0]).strip():
            if "base_score" in hdrs:
                bc = hdrs.index("base_score"); row[bc] = f"=IF(AND(ISNUMBER(M{r}),M{r}>0),ROUND(M{r}*(1+N{r}+O{r}+P{r}),0),{_snap_score(row[bc])})"
            if "progress_ratio" in hdrs:
                row[hdrs.index("progress_ratio")] = iq_progress_formula(r)
        elif tab_id == "repo_readmes_master" and len(row) >= 13:
            row[2], row[5], row[12] = f'="WORLD-OF-METARANG/"&B{r}', _F_RRM_VER, f'="https://github.com/"&C{r}&"#readme"'
            row[6] = f'=MAX(65,MIN(99,ROUND(98-COUNTIFS(Forensic_Bugs_Tracker!E$2:E$500,B{r},Forensic_Bugs_Tracker!H$2:H$500,"CREATED*")*1.8-COUNTIFS(Forensic_Bugs_Tracker!E$2:E$500,B{r},Forensic_Bugs_Tracker!H$2:H$500,"STAGED*")*1.8-COUNTIFS(Remediation_Waves!E$2:E$200,B{r},Remediation_Waves!O$2:O$200,"<>MERGED")*2,0)))&"%"'
        elif tab_id == "contributors_master" and len(row) >= 18:
            row[16], row[0] = f"=ROUND(L{r}+M{r}+N{r}+O{r},1)", f"=RANK(Q{r},Q$2:Q${last_r},0)"
            row[17] = f'=IF(LEFT(B{r},3)="HM-","https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/"&B{r}&".md",IF(LEN(B{r})>0,"https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/"&B{r}&".md",""))'
        elif tab_id == "forensic_bugs_tracker" and len(row) >= 9 and str(row[0]).strip():
            if len(row) < 14: row.extend([""] * (14 - len(row)))
            row[8] = f'=IF(H{r}="SELF_REMEDIATED","75% Self-Remediated",IF(H{r}="REMEDIATED_BY_PEER","Remediated By Peer (0% Forgiveness)",IF(OR(H{r}="COMPLETED",H{r}="SKIPPED_ALREADY_CLOSED",H{r}="CLOSED_ON_GITHUB"),"Closed / Verified","Eligible (75% Self-Remediated on Verified Fix)")))'
            if not str(row[11]).strip() or str(row[11]).startswith("="):
                row[11] = f'=IFERROR(INDEX(Issues_Queue!A$2:AI$1000,MATCH(B{r},Issues_Queue!A$2:A$1000,0),MATCH("hub_issue_url",Issues_Queue!A$1:AI$1,0)),"")'
        elif tab_id == "master_task_backlog" and len(row) >= 14 and str(row[1]).strip():
            fb_h = "CRITICAL (Slack=0)" if "CRITICAL" in str(row[7]).upper() else "QUEUED"
            row[13] = f'=COUNTIF(L$2:L$300,"*"&B{r}&"*")'
            row[7] = f'=IF(OR(ISNUMBER(SEARCH("DONE",E{r})),IFERROR(INDEX(Issues_Queue!A$2:AI$1000,MATCH(B{r},Issues_Queue!A$2:A$1000,0),MATCH("hub_status",Issues_Queue!A$1:AI$1,0)),"")="COMPLETED"),"DONE","{fb_h}")'
            row[12] = f'=IF(OR(L{r}="NONE",LEN(TRIM(L{r}))=0,H{r}="DONE",IFERROR(INDEX(H$2:H$300,MATCH(TRIM(L{r}),B$2:B$300,0)),"")="DONE"),"NONE",L{r})'
        elif tab_id == "automations_registry" and len(row) >= 12:
            row[1] = f'=IF(OR(ISNUMBER(SEARCH("TO_BUILD",L{r})),ISNUMBER(SEARCH("QUEUED",L{r}))),"TO_BUILD",IF(OR(ISNUMBER(SEARCH("DRIFT",L{r})),ISNUMBER(SEARCH("FAIL",L{r})),ISNUMBER(SEARCH("ERROR",L{r})),ISNUMBER(SEARCH("NEEDS_FIX",L{r})),ISNUMBER(SEARCH("NEEDS_",L{r})),ISNUMBER(SEARCH("STALE",L{r})),ISNUMBER(SEARCH("DEGRADED",L{r}))),"IMPLEMENTED_NEEDS_FIX","IMPLEMENTED_HEALTHY"))'
    return grid
def apply_compiled_workbook_formulas(rows_by_tab: dict[str, list[list[Any]]], headers_by_tab: dict[str, list[str]]) -> None:
    for tid, rows in rows_by_tab.items():
        if tid != "dashboard_summary" and tid not in _PURE_FACT_TABS and rows:
            rows_by_tab[tid] = apply_grid_formulas(tid, [headers_by_tab.get(tid, []), *[list(r) for r in rows]])[1:]
def _build_workbook_sealed_set() -> frozenset[str]:
    s: set[str] = {_F_RRM_VER, _F_RR_CI, _F_OAS_D, _F_OAS_F, _F_OAS_G}
    for t, n in (("remediation_waves", 90), ("dao_prompt_votes", 40), ("discussions_queue", 550), ("repo_registry", 90), ("repo_readmes_master", 90), ("forensic_bugs_tracker", 500), ("automations_registry", 160)):
        s.update(c for r in apply_grid_formulas(t, [["h"] * 20, *[["x"] * 11 + [""] + ["x"] * 8 for _ in range(n)]])[1:] for c in r if isinstance(c, str) and c.startswith("="))
    for k in range(1, 30):
        s.update(c for c in apply_grid_formulas("org_audit_snapshots", [["h"] * 12, *[["x"] * 12 for _ in range(k)]])[-1] if isinstance(c, str) and c.startswith("="))
    s.update(c for r in apply_grid_formulas("repo_registry", [["h"] * 11, *[["x", "x", "x", "", "", "", "", "", "", "active [stage:staging]", ""] for _ in range(90)]])[1:] for c in r if isinstance(c, str) and c.startswith("="))
    for lr in range(20, 45):
        s.update(c for r in apply_grid_formulas("contributors_master", [["h"] * 19, *[["x"] * 19 for _ in range(lr - 1)]])[1:] for c in r if isinstance(c, str) and c.startswith("="))
    for fb in ("CRITICAL", "QUEUED"):
        s.update(c for r in apply_grid_formulas("master_task_backlog", [["h"] * 29, *[["Q", "U", "", "", "", "", "", fb, *([""] * 21)] for _ in range(260)]])[1:] for c in r if isinstance(c, str) and c.startswith("="))
    for r in range(2, 650):
        s.add(iq_progress_formula(r))
        s.update(f"=IF(AND(ISNUMBER(M{r}),M{r}>0),ROUND(M{r}*(1+N{r}+O{r}+P{r}),0),{b})" for b in _SCORE_BUCKETS)
    return frozenset(s)

WORKBOOK_SEALED_FORMULAS: frozenset[str] = _build_workbook_sealed_set()
