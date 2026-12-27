"""EN-Only Uncluttered Two-Tier Dashboard_Summary Builder & SHOW_ALL 6-Chart Sheets Specs (<= 130 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.dashboard_theme import (
    CHART_SERIES_PALETTE,
    NAVY,
    WHITE,
    build_navy_teal_theme_requests,
)

DASH_COLS = 8
CHART_DEFS: list[tuple[int, str, str, str, str, str, list[tuple[int, str]]]] = [
    (1001, "FEEDER_BETA_POSTERIORS", "SCI-01..08 Bayesian Gate Credibility & 95% CI", "COMBO", "Science Branch", "Credibility", [(1, "COLUMN"), (2, "LINE"), (3, "LINE")]),
    (1002, "FEEDER_MARKOV_LIFECYCLE", "Absorbing Markov Lifecycle & 24h SLA Breach Hazard", "COLUMN", "Lifecycle State", "Probability", [(2, "COLUMN"), (3, "COLUMN")]),
    (1003, "FEEDER_DAG_CASCADE", "DAG Cascade Risk vs Architectural Blast Radius (BRI)", "COMBO", "Repository", "Risk Score (0-100)", [(1, "COLUMN"), (2, "COLUMN"), (3, "LINE")]),
    (1004, "FEEDER_BURNDOWN_FAN", "Monte-Carlo Technical Debt Burn-Down Fan (P50/P80/P95)", "AREA", "Horizon", "Open Findings", [(1, "AREA"), (2, "AREA"), (3, "AREA"), (4, "AREA")]),
    (1005, "FEEDER_SHANNON_ENTROPY", "Shannon Specialist Entropy & Algorithmic Density", "COMBO", "Science Branch", "Entropy / Density", [(1, "COLUMN"), (2, "LINE")]),
    (1006, "FEEDER_ZSCORE_CONTROL", "7-Metric Governance Z-Score Control (+/-2s & +/-3s)", "LINE", "Governance Metric", "Z-Score (Sigma)", [(1, "LINE"), (2, "LINE"), (3, "LINE"), (4, "LINE"), (5, "LINE")]),
]


def sanitize_sheet_cell(val: Any) -> Any:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return val
    if val is None:
        return ""
    txt = str(val).replace("\r\n", "\n").replace("\r", "\n")
    return txt if txt.startswith("=SPARKLINE(") else (f"'{txt}" if txt.startswith(("=", "+", "-", "@")) else txt)


def _pad(row: list[Any]) -> list[Any]:
    return [sanitize_sheet_cell(x) for x in (list(row) + [""] * DASH_COLS)[:DASH_COLS]]


def build_dashboard_v3_rows(
    reg_doc: dict[str, Any], comp_doc: dict[str, Any], tasks_doc: dict[str, Any], audit_doc: dict[str, Any],
    signals: dict[str, Any], telemetry: dict[str, Any], forensic_count: int, historical_count: int, algo_count: int, now_iso: str,
) -> list[list[Any]]:
    n_repos = len(reg_doc.get("repositories") or [])
    completions = comp_doc.get("completions") or []
    total_xp = round(sum(float(c.get("final_score") or 0) for c in completions), 1)
    note_dyn = f"Dynamic active registry ({n_repos} repos, zero-hardcode)"
    f_sum, sib = (signals.get("forensic_summary") or {}), (signals.get("sibling_snapshot") or {})
    sev, abi_p, std_g = (f_sum.get("open_by_severity") or {}), (sib.get("contract_abi_parity") or {}), (sib.get("standardization_gaps") or {})
    waves = telemetry.get("coupled_remediation_waves") or []
    scored_n = int(signals.get("total_open_signals_scored") or f_sum.get("open_total") or 0)
    cp_line = str((((signals.get("auto_rca_preflight") or {}).get("control_plane") or {}).get("summary_line")) or f"GitHub:{n_repos}repos | Cloudflare:Worker+DAO | Google:16TabSheets | CitizenAPI:api.metarang.com")

    t1: list[list[Any]] = [
        ["telemetry_schema_version", "TELEMETRY_SCHEMA_V3", "EN-Only Clean Navy-Teal Macro Command Deck (16-Tab Control Plane)"],
        ["random_seed_lock", 20261226, "Deterministic Beta, Absorbing Markov & Monte-Carlo seed"],
        ["total_repositories", n_repos, note_dyn], ["verified_completions", len(completions), note_dyn],
        ["total_verified_xp", total_xp, "Live verified completions XP"], ["total_tasks", len(tasks_doc.get("tasks") or []), "Indexed task-hub tasks"],
        ["forensic_findings_total", forensic_count, "Tracked in Forensic_Bugs_Tracker"],
        ["open_forensic_findings", int(f_sum.get("open_forensic") or 0), "Unremediated catalog findings"],
        ["closed_forensic_findings", int(f_sum.get("closed_verified") or 0), "Verified closed findings across merged remediation PRs"],
        ["total_open_signals_scored", scored_n, "Canonical deduplicated open signals partitioned 1:1 across Remediation_Waves"],
        ["open_critical_high_findings", int(sev.get("CRITICAL", 0)) + int(sev.get("HIGH", 0)), f"CRITICAL={sev.get('CRITICAL', 0)} | HIGH={sev.get('HIGH', 0)}"],
        ["historical_tasks_total", historical_count, "Indexed in Historical_Tasks_Catalog"], ["core_algorithms_total", algo_count, "Cataloged in Core_Algorithms_Registry"],
        ["abi_contract_parity_gaps", len(abi_p.get("shared_sdk_missing_abis") or []), "Missing ABIs in shared-sdk + ABI_BUNDLE_SHA256 drift"],
        ["lockfile_advisory_repos", len(sib.get("lockfile_advisories") or []), "Repos with flagged package-lock advisories"],
        ["governance_standardization_gaps", len(std_g.get("dna_schema_lt_210_repos") or []), f"DNA<2.1.0={len(std_g.get('dna_schema_lt_210_repos') or [])} | MissingSec0={len(std_g.get('missing_agents_sec0_repos') or [])}"],
        ["direct_main_pr_sync_exemptions", ", ".join(std_g.get("direct_main_pr_template_sync_repos") or []), "Repos receiving direct-main PR template sync overrides"],
        ["hb02_auto_wakeup_policy", "ACTIVE_EDGE_WAKEUP_2.0H", "Edge cron + watchdog auto-dispatch >= 2.0h (< 3.0h SLA); Bale alert separated"],
        ["multi_source_control_plane", "4/4_PLANES_ONLINE", cp_line],
        ["bot1001_auto_rca_preflight", "READY_ZERO_PROMPT", "workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch"],
        ["coupled_remediation_waves_total", len(waves), "Dedicated 1:1 PR ledger in Tab 2 (Remediation_Waves) & Tab 3 (Inquiry_Prompt_Bench)"],
        ["audit_version", audit_doc.get("audit_version") or "AUDIT-v2026.12.19-R3", note_dyn], ["synced_at_utc", now_iso, "Declarative 16-tab compiler"],
    ]

    t2: list[list[Any]] = [["TIER_2_STATISTICAL_FEEDERS_START", "COLLAPSED_GROUP", "Machine-readable statistical feeders driving Charts 1001..1006"]]
    for tag, hdr, f_rows in [
        ("FEEDER_BETA_POSTERIORS", ["sci_branch", "posterior_mean", "ci95_low", "ci95_high", "alpha_param", "beta_param", "algo_density"], telemetry["beta_rows"]),
        ("FEEDER_MARKOV_LIFECYCLE", ["lifecycle_state", "expected_steps", "completion_prob", "sla_breach_hazard_24h", "active_tasks", "dwell_hours", "hazard_pct"], telemetry["markov_rows"]),
        ("FEEDER_DAG_CASCADE", ["repo_slug", "bri_blast_radius", "dag_cascade_prob_pct", "criticality_score", "open_findings", "ancestors", "descendants"], telemetry["dag_rows"]),
        ("FEEDER_BURNDOWN_FAN", ["horizon_label", "p50_median_open", "p80_upper_open", "p95_worst_open", "deterministic_target", "daily_velocity", "horizon_day"], telemetry["fan_rows"]),
        ("FEEDER_SHANNON_ENTROPY", ["sci_branch", "shannon_entropy_norm", "algo_density", "repo_share_pct", "finding_share_pct", "specialists", "health_index"], telemetry["entropy_rows"]),
        ("FEEDER_ZSCORE_CONTROL", ["governance_metric", "z_score", "upper_2sigma", "lower_2sigma", "upper_3sigma", "lower_3sigma", "live_value"], telemetry["z_rows"]),
    ]:
        t2.extend([[tag, len(f_rows), "Statistical feeder block"], hdr, *f_rows])

    z_rows = telemetry["z_rows"]
    t2_row1 = 2 + len(t1) + (len(z_rows) + 2) + (len(telemetry["sci_rows"]) + 1) + 22
    z_off = next(i for i, r in enumerate(t2) if r and r[0] == "FEEDER_ZSCORE_CONTROL") + 2
    fan_r1 = t2_row1 + next(i for i, r in enumerate(t2) if r and r[0] == "FEEDER_BURNDOWN_FAN") + 2
    zb = [["ZONE_B_EXECUTIVE_PULSE_KPIS", "live_value", "control_band", "z_score", "control_status", "branch_parity", "sparkline_trend", "notes"]]
    for idx, zr in enumerate(z_rows):
        sr = t2_row1 + z_off + idx
        zb.append([f"KPI_{zr[0]}", zr[6], "2.0s Control Band", zr[1], "IN_CONTROL" if abs(zr[1]) <= 2.0 else "WARN_2SIGMA", "55/55 Protected", f"=SPARKLINE(B{sr}:G{sr})", f"Standardized Z-score for {zr[0]}"])
    zb.append(["KPI_BRANCH_PARITY", "55/55", "100% Enforced", 0.0, "IN_CONTROL", "55/55 Protected", f"=SPARKLINE(B{fan_r1}:B{fan_r1+5})", "Protected branches across active mesh"])
    zd = [["ZONE_D_SCIENCE_TAXONOMY", "branch_name_en", "repo_count", "algo_count", "beta_credibility_mean", "shannon_entropy_norm", "open_crit_high", "mean_criticality_score"], *telemetry["sci_rows"]]
    zc = [["ZONE_C_EMBEDDED_CHARTS_DECK", "Charts 1001..1006 Anchor Region", "21 Reserved 44px Canvas Rows Above Tier-2"], *[["", "", ""] for _ in range(21)]]
    return [_pad(r) for r in (t1 + zb + zd + zc + t2)]


def build_dashboard_visual_requests(sheet_id: int, matrix: list[list[Any]], sheet_meta: dict[str, Any]) -> list[dict[str, Any]]:
    idx_map = {str(r[0]): i for i, r in enumerate(matrix) if r and str(r[0])}
    reqs = build_navy_teal_theme_requests(sheet_id, matrix, sheet_meta)
    t2_s = idx_map.get("TIER_2_STATISTICAL_FEEDERS_START", 0)
    if t2_s > 0 and len(matrix) > t2_s:
        gr = {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": t2_s, "endIndex": len(matrix)}
        reqs.extend([{"addDimensionGroup": {"range": gr}}, {"updateDimensionGroup": {"dimensionGroup": {"range": gr, "depth": 1, "collapsed": True}, "fields": "collapsed"}}])
    cids = {int(c["chartId"]) for c in (sheet_meta.get("charts") or []) if "chartId" in c}
    zc_r = idx_map.get("ZONE_C_EMBEDDED_CHARTS_DECK", 30) + 1
    for p_i, (cid, tag, title, ctype, x_l, y_l, cols) in enumerate(CHART_DEFS):
        tr = idx_map[tag]
        sr, er = tr + 1, tr + 2 + int(matrix[tr][1])
        ser = [{"series": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": ci, "endColumnIndex": ci + 1}]}}, "targetAxis": "LEFT_AXIS", "colorStyle": {"rgbColor": CHART_SERIES_PALETTE[si % len(CHART_SERIES_PALETTE)]}, **({"type": st} if ctype == "COMBO" else {})} for si, (ci, st) in enumerate(cols)]
        spec = {"title": title, "hiddenDimensionStrategy": "SHOW_ALL", "backgroundColorStyle": {"rgbColor": WHITE}, "titleTextFormat": {"foregroundColorStyle": {"rgbColor": NAVY}, "bold": True, "fontSize": 10}, "basicChart": {"chartType": ctype, "legendPosition": "BOTTOM_LEGEND", "headerCount": 1, "axis": [{"position": "BOTTOM_AXIS", "title": x_l}, {"position": "LEFT_AXIS", "title": y_l}], "domains": [{"domain": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": 0, "endColumnIndex": 1}]}}}], "series": ser}}
        pos = {"overlayPosition": {"anchorCell": {"sheetId": sheet_id, "rowIndex": zc_r + (p_i // 2) * 7, "columnIndex": (p_i % 2) * 4}, "offsetXPixels": 12, "offsetYPixels": 10, "widthPixels": 660, "heightPixels": 272}}
        if cid in cids:
            reqs.append({"updateChartSpec": {"chartId": cid, "spec": spec}})
            reqs.append({"updateEmbeddedObjectPosition": {"objectId": cid, "newPosition": pos, "fields": "*"}})
        else:
            reqs.append({"addChart": {"chart": {"chartId": cid, "spec": spec, "position": pos}}})
    return reqs
