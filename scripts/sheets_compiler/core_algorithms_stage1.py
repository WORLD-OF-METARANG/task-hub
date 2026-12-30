"""Stage-1 18-Col Tab 13 Core_Algorithms_Registry, Tabs 2/4/6 Cellular Builders & Parity Helpers (<= 122 LOC, zero regex)."""
from __future__ import annotations
from sheets_compiler.alltime_history_formulas import rr_hist_tasks_term
import json
from pathlib import Path
from typing import Any
from sheets_compiler.tabs7_to_17_formulas import TABS7_TO_17_FORMULATEXT_REFS

KNOWN_FORMULATEXT_REFS: tuple[str, ...] = (
    "Dashboard_Summary!B4", "Dashboard_Summary!C4", "Dashboard_Summary!E46", "Dashboard_Summary!B136", "Dashboard_Summary!B40", "Dashboard_Summary!B41",
    "Dashboard_Summary!B88", "Dashboard_Summary!B126", "Dashboard_Summary!C98", "Dashboard_Summary!B104", "Dashboard_Summary!B42", "Dashboard_Summary!B43",
    "Dashboard_Summary!B119", "Dashboard_Summary!B24", "Dashboard_Summary!B29", "Dashboard_Summary!B44", "Dashboard_Summary!H88", "Contributors_Master!J3",
    "Remediation_Waves!B3", "Remediation_Waves!C3", "Remediation_Waves!L3",
    "Inquiry_Prompt_Bench!H1", "Inquiry_Prompt_Bench!B4", "Inquiry_Prompt_Bench!F4",
    "DAO_Prompt_Votes!L3", "DAO_Prompt_Votes!K2", "Discussions_Queue!J3", "Discussions_Queue!D2",
    "Repo_Registry!H3", "Repo_Registry!I3", "Repo_Registry!J3",
    "Issues_Queue!Q3", "Repo_Readmes_Master!G3", "Contributors_Master!Q3", "Forensic_Bugs_Tracker!I3",
    "Master_Task_Backlog!N3", "Execution_Failures_Ledger!O3", "Core_Algorithms_Registry!N3", *TABS7_TO_17_FORMULATEXT_REFS,
)
_DAO_URL_PFX = "https://github.com/WORLD-OF-METARANG/"
_DAO_URL_DEF = "https://github.com/WORLD-OF-METARANG/dao-governance/discussions"
def known_dao_urls() -> set[str]:
    p = Path(__file__).resolve().parents[2] / "ledger/dao_prompt_votes.json"
    pr = (json.loads(p.read_text(encoding="utf-8")).get("prompts") or {}) if p.is_file() else {}
    return {_DAO_URL_DEF, *(f"{_DAO_URL_DEF}/{d}" for d in range(1, 120)), *(str(v.get("discussion_url") or "") for x in pr.values() if isinstance(x, dict) for v in [x, *(x.get("votes") or [])] if isinstance(v, dict) and str(v.get("discussion_url") or "").startswith(_DAO_URL_PFX))}
def dao_disc_url_formula(r: int, raw_url: Any) -> str:
    s = str(raw_url or "").strip()
    fb = s.rsplit('"', 2)[1] if (s.startswith("=IFERROR(") and s.endswith('")') and s.count('"') >= 2) else s
    safe = fb if (fb.startswith(_DAO_URL_PFX) and '"' not in fb) else _DAO_URL_DEF
    return f'=IFERROR(INDEX(FILTER(Discussions_Queue!G$3:G$1000,ISNUMBER(SEARCH(B{r},Discussions_Queue!A$3:A$1000)),LEN(Discussions_Queue!G$3:G$1000)>0),1),"{safe}")'
def rr_ci_hoisted_formula(r: int) -> str:
    return f'=IF(C{r}="","",$H$2)'
def rr_issue_guard_formula(r: int, raw_guard: Any) -> str:
    s = str(raw_guard or "").strip()
    bg = s.rsplit('"', 2)[1] if (s.startswith("=IF(") and s.endswith('"))') and s.count('"') >= 2) else s
    g = bg if bg in ("bug-only-locked", "open-structured-templates") else "bug-only-locked"
    return (
        f'=IF(C{r}="","",IFERROR(LET(iq_err,COUNTIFS(Issues_Queue!H$3:H$1000,C{r},Issues_Queue!AF$3:AF$1000,"<>")+COUNTIFS(Issues_Queue!H$3:H$1000,D{r},Issues_Queue!AF$3:AF$1000,"<>"),'
        f'ef_open,COUNTIFS(Execution_Failures_Ledger!F$3:F$2000,C{r},Execution_Failures_Ledger!P$3:P$2000,"OPEN_ACTIVE"),'
        f'IF(iq_err+ef_open>0,"{g} [⚠️ IQ_Err="&iq_err&" | EF_Open="&ef_open&"]","{g} [CLEAN 0/0]")),"{g}"))'
    )
def rr_status_formula(r: int, st_pfx: str) -> str:
    return (
        f'=IF(C{r}="","",LET(wv,IF(COUNTIFS(Remediation_Waves!E$3:E$200,C{r},Remediation_Waves!O$3:O$200,"<>MERGED")>0,"WAVE_OPEN","CLEAN"),'
        f'rd,IFERROR(INDEX(Repo_Readmes_Master!G$3:G$200,MATCH(C{r},Repo_Readmes_Master!B$3:B$200,0)),"95%"),'
        f'bugs,COUNTIFS(Forensic_Bugs_Tracker!E$3:E$600,C{r},Forensic_Bugs_Tracker!H$3:H$600,"<>COMPLETED",Forensic_Bugs_Tracker!H$3:H$600,"<>SELF_REMEDIATED",Forensic_Bugs_Tracker!H$3:H$600,"<>REMEDIATED_BY_PEER",Forensic_Bugs_Tracker!H$3:H$600,"<>SKIPPED_ALREADY_CLOSED",Forensic_Bugs_Tracker!H$3:H$600,"<>CLOSED_ON_GITHUB"),'
        f'{rr_hist_tasks_term(r)}"{st_pfx}"&wv&" | Ready="&rd&" | OpenBugs="&bugs&" | HistTasks="&ht))'
    )
def rw_merge_seq_formula(r: int) -> str:
    return f'=IF(A{r}="","",COUNTIF($A$3:A{r},A{r})&"/"&COUNTIF($A$3:$A$200,A{r}))'
def rw_priority_score_formula(r: int) -> str:
    return (
        f'=IF(E{r}="","",LET(is_gov,LEFT(A{r},9)="GOV-WAVE-",is_merged,OR(H{r}="MERGED",O{r}="MERGED"),'
        f'f_tot,COUNTIFS(Forensic_Bugs_Tracker!$E$3:$E$1000,E{r},Forensic_Bugs_Tracker!$H$3:$H$1000,"<>COMPLETED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SELF_REMEDIATED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>REMEDIATED_BY_PEER",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SKIPPED_ALREADY_CLOSED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>CLOSED_ON_GITHUB"),'
        f'f_crit,COUNTIFS(Forensic_Bugs_Tracker!$E$3:$E$1000,E{r},Forensic_Bugs_Tracker!$C$3:$C$1000,"CRITICAL",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>COMPLETED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SELF_REMEDIATED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>REMEDIATED_BY_PEER",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SKIPPED_ALREADY_CLOSED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>CLOSED_ON_GITHUB"),'
        f'f_high,COUNTIFS(Forensic_Bugs_Tracker!$E$3:$E$1000,E{r},Forensic_Bugs_Tracker!$C$3:$C$1000,"HIGH",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>COMPLETED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SELF_REMEDIATED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>REMEDIATED_BY_PEER",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>SKIPPED_ALREADY_CLOSED",Forensic_Bugs_Tracker!$H$3:$H$1000,"<>CLOSED_ON_GITHUB"),'
        f'f_oth,MAX(0,f_tot-f_crit-f_high),w_tok,IF(LEN(TRIM(F{r}))=0,0,LEN(F{r})-LEN(SUBSTITUTE(F{r},",",""))+1),'
        f'iq_sc,IFERROR(SUMIFS(Issues_Queue!$Q$3:$Q$1000,Issues_Queue!$E$3:$E$1000,"IN_HUB",Issues_Queue!$H$3:$H$1000,E{r})+SUMIFS(Issues_Queue!$Q$3:$Q$1000,Issues_Queue!$E$3:$E$1000,"IN_HUB",Issues_Queue!$H$3:$H$1000,"WORLD-OF-METARANG/"&E{r}),0),'
        f'unl,IFERROR(SUMIF(Master_Task_Backlog!$O$3:$O$500,E{r},Master_Task_Backlog!$N$3:$N$500)+SUMIF(Master_Task_Backlog!$O$3:$O$500,"WORLD-OF-METARANG/"&E{r},Master_Task_Backlog!$N$3:$N$500),0),'
        f'ef_open,COUNTIFS(Execution_Failures_Ledger!$F$3:$F$2000,E{r},Execution_Failures_Ledger!$P$3:$P$2000,"OPEN_ACTIVE"),'
        f'stab,IFERROR(VALUE(SUBSTITUTE(INDEX(Repo_Readmes_Master!$G$3:$G$100,MATCH(E{r},Repo_Readmes_Master!$B$3:$B$100,0)),"%","")),95),'
        f'raw,f_crit*24+f_high*15+f_oth*8+w_tok*9+MIN(20,iq_sc/250)+MIN(12,unl*2.5)+ef_open*14+MAX(0,100-stab)*0.45,'
        f'has_sig,OR(f_tot>0,w_tok>0,iq_sc>0,ef_open>0),'
        f'IF(is_gov,IF(OR(is_merged,NOT(has_sig)),88,ROUND(MIN(99.5,MAX(88.01,88+raw*0.14)),2)),IF(OR(is_merged,NOT(has_sig)),0.01,ROUND(MIN(85,MAX(0.01,raw)),2)))))'
    )
def algo_formulatext_cell(live_ref: str) -> str:
    ref = str(live_ref or "").strip()
    return "CODE_AST_ONLY" if (not ref or ref == "CODE_AST_ONLY" or "!" not in ref) else f'=IFERROR(FORMULATEXT({ref}),"CODE_AST_ONLY")'
def algo_usage_share_formula(r: int) -> str:
    return f'=IF(OR(A{r}="",SUM($L$3:$L$500)=0),0,L{r}/SUM($L$3:$L$500))'
def algo_optimization_focus_formula(r: int) -> str:
    return (
        f'=IF(A{r}="","",LET(inst,VALUE(K{r}),daily,VALUE(L{r}),'
        f'comp_w,IF(OR(ISNUMBER(SEARCH("O(N^2)",J{r})),ISNUMBER(SEARCH("V + E",J{r})),ISNUMBER(SEARCH("R * L",J{r})),ISNUMBER(SEARCH("W *",J{r})),ISNUMBER(SEARCH("F * C",J{r})),ISNUMBER(SEARCH("SUMPRODUCT",G{r}))),6,'
        f'IF(OR(ISNUMBER(SEARCH("F + I",J{r})),ISNUMBER(SEARCH("F + W",J{r})),ISNUMBER(SEARCH("W + V",J{r})),ISNUMBER(SEARCH("W + E",J{r})),ISNUMBER(SEARCH("B + A",J{r})),ISNUMBER(SEARCH("D + R",J{r})),ISNUMBER(SEARCH("K * L",J{r})),AND(ISNUMBER(SEARCH("COUNTIFS",G{r})),ISNUMBER(SEARCH("!",G{r})))),5,'
        f'IF(ISNUMBER(SEARCH("T=O(1)",J{r})),1,2))),w_load,daily*comp_w,'
        f'IF(OR(inst<=0,daily<=0),"⚪ P3_DORMANT",IF(OR(AND(comp_w>=5,daily>=1200),w_load>=50000),"🔥 P0_HOTSPOT",IF(OR(daily>=750,inst>=15,comp_w>=5),"⚡ P1_HIGH_USAGE","🟢 P2_OPTIMAL")))))'
    )
def build_stage1_algo_row(a: dict[str, Any], row_1idx: int, perm: str, ts: str) -> list[Any]:
    plane = str(a.get("execution_plane") or "CODE_AST")
    repo = str(a.get("source_repo") or "").replace("WORLD-OF-METARANG/", "")
    src_tab, sym_rng = str(a.get("source_repo_or_tab") or repo), str(a.get("symbol_or_cell_range") or a.get("symbol_name") or "")
    invs = a.get("invariants") or []
    t_logic = str(a.get("title_and_logic_fa_en") or f"{a.get('title_en', '')} | {a.get('title_fa', '')} — {invs[0] if invs else ''}")
    c_form = str(a.get("canonical_formula") or f"AST[{a.get('language', 'Multi')}]: {a.get('symbol_name', '')}")
    disp_form = f"'{c_form}" if c_form.startswith("=") else c_form
    live_ref, dag = str(a.get("live_formulatext_ref") or "CODE_AST_ONLY"), str(a.get("composition_dag") or f"{src_tab} -> Downstream Mesh")
    tc, sc = str(a.get("time_complexity") or "O(N)"), str(a.get("space_complexity") or "O(N)")
    lock_tag = "LOCKED" if a.get("invariant_locked") else ("SEALED_FORMULA" if plane == "SHEET_CELL_FORMULA" else "TRACKED")
    inst = int(a.get("active_instances_count") if a.get("active_instances_count") is not None else 1)
    daily = int(a.get("daily_exec_estimate") if a.get("daily_exec_estimate") is not None else 24)
    p_tag = "DUAL_AST_SHEET_VERIFIED" if plane == "HYBRID_DUAL_LOCKED" else ("SHEET_FORMULA_VERIFIED" if plane == "SHEET_CELL_FORMULA" else "AST_VERIFIED")
    fp = str(a.get("sha256_fingerprint") or a.get("sha256_ast_fingerprint") or "")
    return [str(a.get("algo_id") or ""), plane, str(a.get("category") or ""), src_tab, sym_rng, t_logic, disp_form, algo_formulatext_cell(live_ref), dag, f"{lock_tag} | T={tc} | S={sc}", inst, daily, algo_usage_share_formula(row_1idx), algo_optimization_focus_formula(row_1idx), f"{a.get('test_coverage_status', 'covered')} | {p_tag}", perm, fp, ts]
def eval_wave_score_bound(wid: str, raw_score: Any, findings_csv: str, stage: str, ready_state: str) -> float:
    s_txt = str(raw_score if raw_score is not None else "").strip()
    if s_txt and not s_txt.startswith("="):
        try: return float(s_txt)
        except ValueError: pass
    merged, toks = (str(stage).upper() == "MERGED" or str(ready_state).upper() == "MERGED"), [x.strip() for x in str(findings_csv or "").split(",") if x.strip()]
    if str(wid).startswith("GOV-WAVE-"):
        return 88.0 if (merged or not toks) else round(min(99.5, max(88.01, 88.0 + len(toks) * 9.0 * 0.14 + 2.1)), 2)
    return 0.01 if (merged or not toks) else round(min(85.0, max(0.01, len(toks) * 15.0)), 2)
def row_primary_key(tid: str, kc: int, r: list[Any]) -> str:
    if tid == "master_task_backlog": return str(r[1]).strip().lower() if len(r) > 1 else ""
    if tid == "template_schema": return f"{str(r[0]).strip().lower()}::{str(r[2] if len(r)>2 else '').strip().lower()}::{str(r[4] if len(r)>4 else '').strip().lower()}".strip(":")
    if tid == "remediation_waves": return f"{str(r[0]).strip().lower()}::{str(r[4] if len(r)>4 else '').strip().lower()}".strip(":")
    if tid == "org_audit_snapshots": return f"{str(r[0]).strip().lower()}::{str(r[1] if len(r)>1 else '').strip().lower()}".strip(":")
    return str(r[kc]).strip().lower() if kc < len(r) else ""
def verify_tab13_online_parity(hub_root: Path, live_algo_rows: list[list[Any]] | None = None) -> tuple[bool, int]:
    ca_reg = hub_root.parent / "core-algorithms/catalog/algorithms-registry.json"
    rows = live_algo_rows if live_algo_rows is not None else (json.loads((hub_root / "ledger/sheets/core_algorithms_registry.json").read_text(encoding="utf-8")).get("rows") or [])
    data = [r for r in rows if r and str(r[0]).startswith("ALG-")]
    if not ca_reg.is_file(): return len(data) >= 87, 0
    expected = json.loads(ca_reg.read_text(encoding="utf-8")).get("algorithms") or []
    if len(data) != len(expected): return False, abs(len(data) - len(expected))
    exp_map, drifts = {str(e["algo_id"]): " ".join(str(e.get("canonical_formula") or "").split()) for e in expected}, 0
    for r in data:
        if len(r) < 17 or str(r[0]) not in exp_map or " ".join(str(r[6]).lstrip("'").split()) != exp_map[str(r[0])]: drifts += 1
        elif live_algo_rows is not None and str(r[1]) in ("SHEET_CELL_FORMULA", "HYBRID_DUAL_LOCKED") and (not str(r[7]).strip().startswith("=") or str(r[7]).strip() == "CODE_AST_ONLY"): drifts += 1
    return drifts == 0, drifts
