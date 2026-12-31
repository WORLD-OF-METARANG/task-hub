"""BOT-1002 17-Tab Row-2 Parity, Unique-Key Anti-Duplicate, Tab-13 Formula Parity & Wave Isolation Engine (<= 126 LOC)."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib, json
from pathlib import Path
from typing import Any
from sheets_compiler.core_algorithms_stage1 import eval_wave_score_bound, row_primary_key, verify_tab13_online_parity
from sheets_compiler.tab_top_monitors import MONITOR_TAG, is_monitor_row
from sheets_compiler.wave_layer_policy import CANONICAL_SUBLAYER_ORDER, has_open_wave_work, resolve_gov_sublayer_map
SHEET_ERROR_TOKENS: tuple[str, ...] = ("#REF!", "#NAME?", "#VALUE!", "#ERROR!", "#N/A", "#DIV/0!", "#NUM!")
COUNT_COL_BY_TAB: dict[str, int] = {"org_audit_snapshots": 2, "execution_failures_ledger": 2}
def _rj(p: Path) -> dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
def verify_wave_isolation_and_anti_stale(hub_root: Path, wave_rows: list[list[Any]]) -> dict[str, Any]:
    gov_cfg, dao_p = _rj(hub_root / "schema/governance-control-plane.json"), (_rj(hub_root / "ledger/dao_prompt_votes.json").get("prompts") or {})
    ranks, sublayers, _ = resolve_gov_sublayer_map(gov_cfg)
    sl_order, sl_by_wid = {wid: idx for idx, (wid, _) in enumerate(CANONICAL_SUBLAYER_ORDER)}, dict(CANONICAL_SUBLAYER_ORDER)
    data_rows = [r for r in wave_rows if r and not is_monitor_row(r)]
    violations, seen_prod, last_gov_idx, by_wid = [], False, -1, {}
    for r in data_rows:
        wid, repo = str(r[0]), str(r[4])
        score = eval_wave_score_bound(wid, r[2], str(r[5] if len(r) > 5 else ""), str(r[7] if len(r) > 7 else ""), str(r[14] if len(r) > 14 else ""))
        by_wid.setdefault(wid, []).append(repo)
        if wid.startswith("GOV-WAVE-"):
            if seen_prod: violations.append(f"tier0_after_tier1:{wid}")
            if not (88.0 <= score <= 99.5): violations.append(f"gov_score_bounds:{wid}:{score}")
            if sl_by_wid.get(wid) and sublayers.get(repo) != sl_by_wid.get(wid): violations.append(f"cross_layer_mix:{wid}:{repo}")
            g_i = sl_order.get(wid, 99)
            if g_i < last_gov_idx: violations.append(f"gov_order_inversion:{wid}")
            last_gov_idx = max(last_gov_idx, g_i)
        else:
            seen_prod = True
            if repo in ranks or not (0.01 <= score <= 85.0): violations.append(f"prod_layer_or_score:{wid}:{repo}:{score}")
        if has_open_wave_work(r[5] if len(r) > 5 else "", "") and (str(r[7]).upper() == "MERGED" or str(r[14]).upper() == "MERGED"):
            violations.append(f"stale_merged_on_open_work:{wid}:{repo}")
    for wid in ("GOV-WAVE-02", "GOV-WAVE-03", "WAVE-01"):
        voted = [str(x) for x in ((dao_p.get(wid) or {}).get("coupled_repos") or [])]
        if wid in by_wid and voted and by_wid[wid] != [x for x in voted if x in by_wid[wid]]: violations.append(f"dao_sequence_scrambled:{wid}")
    return {"ok": len(violations) == 0, "violations": violations, "active_waves": dict(by_wid), "first_active_wave": data_rows[0][0] if data_rows else "ALL_CLEAN"}
def evaluate_16tab_parity(hub_root: Path, live_sheet_tabs: dict[str, list[list[Any]]] | None = None, gh_counts: dict[str, int] | None = None, now_dt: datetime | None = None) -> dict[str, Any]:
    now_utc = now_dt or datetime.now(timezone.utc)
    contract, bot_spec = _rj(hub_root / "schema/master-sheet-contract.json"), _rj(hub_root / "schema/bots/BOT-1002.json")
    sla_min = int(bot_spec.get("freshness_sla_minutes") or 45)
    tab_reports, formula_errors, max_delta = [], [], 0
    for t in contract.get("tabs") or []:
        tid, title, hdrs = str(t["tab_id"]), str(t["sheet_name"]), list(t.get("headers") or [])
        comp, live = (_rj(hub_root / t["data_path"]).get("rows") or []), (live_sheet_tabs or {}).get(title)
        for r_i, row in enumerate(live or comp):
            for c_i, cell in enumerate(row):
                if any(tok in str(cell) for tok in SHEET_ERROR_TOKENS): formula_errors.append(f"{title}!R{r_i+1}C{c_i+1}:{cell}")
        if tid == "dashboard_summary":
            keys = {str(r[0]) for r in (live[1:] if live else comp) if r}
            mon_ok = {"bot1002_freshness_verdict", "bot1002_last_inspection_utc", "bot1002_tab_monitors_parity", "bot1002_periodic_runs_health"}.issubset(keys)
            exp_n, got_n = len(comp), ((len(live) - 1) if live else len(comp))
            delta, uniq_n = got_n - exp_n, got_n
        elif tid == "inquiry_prompt_bench":
            r2_txt = str((live[1][0] if (live and len(live) > 1 and live[1]) else (comp[1][0] if len(comp) > 1 else "")))
            mon_ok, exp_n, got_n = ("BOT-1002-MONITOR" in r2_txt), len(comp), (len(live) if live else len(comp))
            delta, uniq_n = got_n - exp_n, got_n
        else:
            comp_clean = [r for r in comp if not is_monitor_row(r)]
            kc = hdrs.index(t["key_column"]) if (t.get("key_column") in hdrs) else (2 if tid == "repo_registry" else 0)
            comp_keys = [k for r in comp_clean if (k := row_primary_key(tid, kc, r))]
            exp_data = len(comp_keys) if tid in ("master_task_backlog", "template_schema") else len(comp_clean)
            src_body = (live[2:] if (live and len(live) >= 2) else comp_clean)
            keys_list = [k for r in src_body if (k := row_primary_key(tid, kc, r))]
            uniq_n, live_non_empty = len(set(keys_list)), len(keys_list)
            dup_pen = live_non_empty - uniq_n
            if live and len(live) >= 2:
                mon_ok = str(live[1][0]).strip() == MONITOR_TAG
                cc = COUNT_COL_BY_TAB.get(tid, 1)
                raw_cnt = str(live[1][cc] if len(live[1]) > cc else "").strip().replace(",", "").split("|", 1)[0].replace("Total=", "").strip()
                got_data = int(float(raw_cnt)) if raw_cnt.replace(".", "", 1).isdigit() else live_non_empty
                exp_target = uniq_n if (t.get("strategy") == "APPEND_ONLY_BY_KEY" and uniq_n >= exp_data) else (max(exp_data, uniq_n) if tid in ("issues_queue", "forensic_bugs_tracker") else exp_data)
            else:
                mon_ok, got_data, exp_target = bool(comp and is_monitor_row(comp[0])), exp_data, exp_data
            exp_n, got_n = exp_target, got_data
            delta = (got_n - exp_n) if (got_n - exp_n) != 0 else dup_pen
        if tid == "core_algorithms_registry":
            p_ok, p_drift = verify_tab13_online_parity(hub_root, live)
            if not p_ok: delta = delta or max(1, p_drift)
        if gh_counts and tid == "repo_registry" and "active_repos" in gh_counts: delta = delta or (got_n - int(gh_counts["active_repos"]))
        elif gh_counts and tid == "discussions_queue" and "discussions_total" in gh_counts and got_n < int(gh_counts["discussions_total"]): delta = delta or (got_n - int(gh_counts["discussions_total"]))
        max_delta = max(max_delta, abs(delta))
        tab_reports.append({"tab_id": tid, "sheet_name": title, "row2_monitor_ok": mon_ok, "expected_rows": exp_n, "observed_rows": got_n, "unique_keys": uniq_n, "delta": delta})
    wave_rows = (live_sheet_tabs["Remediation_Waves"][1:] if (live_sheet_tabs and len(live_sheet_tabs.get("Remediation_Waves") or []) > 1) else (_rj(hub_root / "ledger/sheets/remediation_waves.json").get("rows") or []))
    wave_iso = verify_wave_isolation_and_anti_stale(hub_root, wave_rows)
    exp_tabs = len(contract.get("tabs") or []) or 17; ok_tabs = sum(1 for x in tab_reports if x["row2_monitor_ok"] and x["delta"] == 0)
    all_ok = ok_tabs == exp_tabs and max_delta == 0 and len(formula_errors) == 0 and wave_iso["ok"]
    rep = {"bot_id": "BOT-1002", "inspector_actor": str(bot_spec.get("bot_login") or "world-of-metarang-bot-1002[bot]"), "app_id": int(bot_spec.get("app_id") or 6447771), "arbiter_rule_id": str(bot_spec.get("arbiter_rule_id") or "AE-SHEET-PARITY-05"), "inspected_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "freshness_sla_minutes": sla_min, "verdict": f"VERIFIED_FRESH ({ok_tabs}/{exp_tabs})" if all_ok else f"HEAL_REQUIRED ({ok_tabs}/{exp_tabs})", "ok": all_ok, "tabs_verified": f"{ok_tabs}/{exp_tabs}", "max_abs_delta": max_delta, "formula_error_count": len(formula_errors), "formula_errors": formula_errors[:10], "wave_isolation": wave_iso, "tabs": tab_reports}
    rep["inspection_sha256"] = hashlib.sha256(json.dumps(rep, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return rep
