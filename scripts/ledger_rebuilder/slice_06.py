"""Companion module slice_06 for rebuild_ledgers.py."""
from __future__ import annotations

import os
from ledger_rebuilder.slice_01 import load_json, normalize_github_login
def load_citizen_roster_map(path="schema/citizen-roster.json"):
    """Loads privacy-safe citizen-roster.json keyed by lowercase github_login (zero PII)."""
    if not path or not os.path.exists(path):
        return {}
    try:
        doc = load_json(path)
    except Exception:
        return {}
    out = {}
    for entry in doc.get("citizens") or []:
        if not isinstance(entry, dict):
            continue
        gh = normalize_github_login(entry.get("github_login")).lower()
        if gh:
            out[gh] = entry
    return out

def resolve_unclaimed_identity_label(github_login, roster_map=None):
    """Returns clean unclaimed identity label without repeating @handle (never renames profile files)."""
    gh_lower = normalize_github_login(github_login).lower()
    if roster_map and gh_lower in roster_map:
        entry = roster_map[gh_lower] or {}
        status = str(entry.get("status") or entry.get("claim_status") or "").strip().upper()
        if status == "VERIFIED_INTERNAL_PENDING_HM" or not entry.get("citizen_id"):
            return "🆔 Internal Team · Pending HM"
        return "🆔 Roster Verified · Pending Claim"
    return "🆔 Open-Source Contributor"

def compute_contributor_kpi(st):
    """
    Option B (`MR-PATH1-STEP4B`) — Eliminates misleading `KPI: 0.0/100`:
      - When live AI-evaluated completions exist (`kpi_scores` non-empty):
          returns ("AI-KPI", round(mean(kpi_scores), 1))
      - When live_tasks == 0:
          computes a deterministic, evidence-backed ("Hist-KPI", XX.X) in [35.0, 98.0]
          from verified HT-* PR review discipline, architectural tier depth (L3/L4),
          defect-free supervisor reviews, and code-health incident record.
    """
    live_scores = [float(x) for x in (st.get("kpi_scores") or []) if x is not None]
    if st.get("completed") and live_scores:
        return ("AI-KPI", round(sum(live_scores) / len(live_scores), 1))

    hist = list(st.get("historical_deliveries") or [])
    total_h = len(hist)
    ht_uids = st.get("historical_task_uids") or set()
    ht_denom = max(len(ht_uids) or total_h, 5)

    pr_count = sum(1 for d in hist if str(d.get("delivery_mode") or "merged_pr").lower() != "direct_push")
    pr_ratio = (pr_count / total_h) if total_h > 0 else 0.5
    high_tier_count = sum(1 for d in hist if str(d.get("tier") or "").upper() in ("L3", "L4"))
    high_tier_ratio = (high_tier_count / total_h) if total_h > 0 else 0.0

    sup_reviews = list(st.get("supervisor_reviews") or [])
    sup_awarded = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() == "AWARDED_DEFECT_FREE")

    sev_weights = {"CRITICAL": 3.0, "HIGH": 1.5, "MEDIUM": 0.75}
    weighted_faults = 0.0
    for inc in st.get("accountability_incidents") or []:
        if str(inc.get("calibration_reason") or "").strip().upper() == "EXCLUDED_MIGRATION_BOOTSTRAP_OR_MERGE_COMMIT":
            continue
        sev = str(inc.get("severity") or "MEDIUM").upper()
        w = sev_weights.get(sev, 0.75)
        remed_u = str(inc.get("remediation_status") or "").strip().upper()
        if remed_u == "SELF_REMEDIATED" or inc.get("self_remediated"):
            w *= 0.25
        weighted_faults += w

    incident_penalty = min(45.0, (weighted_faults / ht_denom) * 100.0)
    base = (72.0 + 16.0 * pr_ratio) if total_h > 0 else 70.0
    tier_bonus = min(6.0, 8.0 * high_tier_ratio)
    sup_bonus = min(4.0, 0.5 * sup_awarded)
    hist_score = round(max(35.0, min(98.0, base + tier_bonus + sup_bonus - incident_penalty)), 1)
    return ("Hist-KPI", hist_score)
