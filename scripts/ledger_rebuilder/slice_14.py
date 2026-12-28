"""Companion module slice_14 for rebuild_ledgers.py."""
from __future__ import annotations

from ledger_rebuilder.slice_03 import resolve_tier_badge
from ledger_rebuilder.slice_04 import build_profile_url
from ledger_rebuilder.slice_06 import compute_contributor_kpi, load_citizen_roster_map, resolve_unclaimed_identity_label
from ledger_rebuilder.slice_12 import resolve_appeal_status_summary
from ledger_rebuilder.slice_13 import CONTRIBUTORS_MASTER_SHEET_COLUMNS
def build_contributors_master_sheet_doc(ranked, updated_at_iso, roster_map=None):
    if roster_map is None:
        roster_map = load_citizen_roster_map("schema/citizen-roster.json")
    rows = []
    for idx, st in enumerate(ranked, start=1):
        gh = st["github"]
        cid = st["citizen_id"]
        is_unclaimed = bool(st["is_unclaimed"])
        tier_label, _, _ = resolve_tier_badge(st["total_xp"])
        ht_count = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
        unique_live_tasks = len(
            st.get("unique_live_task_uids")
            or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
        )
        live_prs_count = len(st.get("completed") or [])
        kpi_type, kpi_score = compute_contributor_kpi(st)
        status_txt = (
            resolve_unclaimed_identity_label(gh, roster_map).replace("🆔 ", "")
            if is_unclaimed
            else f"CLAIMED ({cid})"
        )
        rows.append({
            "rank": idx,
            "profile_id_or_login": gh if is_unclaimed else cid,
            "citizen_id_status": status_txt,
            "github_login": gh,
            "career_tier": tier_label,
            "repos_contributed_count": len(st.get("repos_touched") or set()),
            "live_tasks_count": unique_live_tasks,
            "live_prs_count": live_prs_count,
            "historical_tasks_count": ht_count,
            "kpi_type": kpi_type,
            "kpi_score_100": kpi_score,
            "live_xp": round(float(st.get("live_xp", 0.0)), 1),
            "historical_verified_xp": round(float(st.get("historical_xp", 0.0)), 1),
            "supervisor_arbiter_xp": round(float(st.get("supervisor_xp", 0.0)), 1),
            "active_penalties_xp": round(float(st.get("penalty_xp", 0.0)), 1),
            "appeal_status": resolve_appeal_status_summary(st),
            "net_total_xp": round(float(st.get("total_xp", 0.0)), 1),
            "profile_github_url": build_profile_url(cid, gh, is_unclaimed=is_unclaimed),
            "updated_at_utc": updated_at_iso,
        })
    return {
        "schema_version": "1.1.0",
        "sheet_tab_name": "Contributors_Master",
        "task_uid": "MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION",
        "updated_at_utc": updated_at_iso,
        "columns": list(CONTRIBUTORS_MASTER_SHEET_COLUMNS),
        "total_rows": len(rows),
        "rows": rows,
    }
