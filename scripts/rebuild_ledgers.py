#!/usr/bin/env python3
"""Rebuilds all Markdown views (sciences/*.md, contributors/LEADERBOARD.md,"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from urllib.parse import quote, urlencode
from ledger_rebuilder.slice_01 import APPEAL_PENDING_STATUS_FA, GITHUB_ORG, HISTORICAL_TIER_BASE_XP, HUB_REPO, README_END_MARKER, README_START_MARKER, SEVERITY_BASE_PENALTIES, VALID_CITIZEN_ID_RE, build_net_xp_badge, format_xp_mathjax, is_valid_citizen_id, load_json, normalize_appeals_records, normalize_github_login, write_json, write_md
from ledger_rebuilder.slice_02 import FINDING_ID_FROM_UID_RE, _normalize_repo_slug_lower, build_claim_status_badge, compute_effective_incident_penalties, compute_historical_award, compute_repeat_escalation_multiplier, extract_finding_id_from_task_uid
from ledger_rebuilder.slice_03 import build_profile_rel_path, build_resume_url, resolve_level_progress, resolve_tier_badge
from ledger_rebuilder.slice_04 import build_profile_url, build_xp_delivery_id
from ledger_rebuilder.slice_05 import auto_claim_unclaimed_contributors
from ledger_rebuilder.slice_06 import compute_contributor_kpi, load_citizen_roster_map, resolve_unclaimed_identity_label
from ledger_rebuilder.slice_07 import recalibrate_multi_repo_completions
from ledger_rebuilder.slice_08 import METARANG_USER_AGENT, _extract_pr_key, build_xp_award_payload_for_completion, sign_xp_award_payload
from ledger_rebuilder.slice_09 import CANONICAL_BRANCH_TITLES
from ledger_rebuilder.slice_10 import README_I18N_LABELS, post_signed_xp_award_callback, rank_medal
from ledger_rebuilder.slice_11 import DOC_REV_LINE_RE, build_readme_developer_component
from ledger_rebuilder.slice_12 import CORRUPTED_TABLE_CELL_RE, STANDALONE_RANKING_RE, resolve_appeal_status_summary, sync_developer_ranking_into_readme
from ledger_rebuilder.slice_13 import CONTRIBUTORS_MASTER_SHEET_COLUMNS, build_contributors_xp_doc
from ledger_rebuilder.slice_14 import build_contributors_master_sheet_doc
from ledger_rebuilder.profile_header_renderer import _render_profile_sections_1_to_2
from ledger_rebuilder.profile_sup_renderer import _append_profile_section_3_supervisor
def build_appeal_defense_url(github_login, citizen_id, incident_ids, is_unclaimed=False):
    clean_login = normalize_github_login(github_login)
    clean_cid = (
        "PENDING_CITIZEN_BINDING"
        if is_unclaimed or not is_valid_citizen_id(citizen_id)
        else str(citizen_id).strip().upper()
    )
    unique_ids = []
    seen = set()
    for raw_id in incident_ids or []:
        inc = str(raw_id or "").strip().upper()
        if inc and inc not in seen:
            seen.add(inc)
            unique_ids.append(inc)
    params = urlencode(
        {
            "template": "08-accountability-defense-appeal.yml",
            "title": f"[APPEAL-DEFENSE] ثبت دفاعیه و اعتراض مستند به کسورات کارنامه پاسخگویی (@{clean_login})",
            "target_profile_login": clean_login,
            "citizen_id": clean_cid,
            "contested_incident_ids": ", ".join(unique_ids),
        }
    )
    return f"https://github.com/{GITHUB_ORG}/{HUB_REPO}/issues/new?{params}"

def filter_verified_appeals_for_owner(appeals_doc, owner_login, owned_incident_ids):
    clean_owner = normalize_github_login(owner_login).lower()
    if not clean_owner:
        return []
    owned_set = {str(i).strip().upper() for i in (owned_incident_ids or []) if str(i).strip()}
    matched = []
    for rec in normalize_appeals_records(appeals_doc):
        rec_owner = normalize_github_login(rec.get("profile_owner_login")).lower()
        if rec_owner != clean_owner:
            continue
        submitter = normalize_github_login(rec.get("submitted_by_github_login")).lower()
        if submitter and submitter != clean_owner:
            continue
        rec_inc_ids = [
            str(x).strip().upper()
            for x in (rec.get("incident_ids") or ([rec.get("incident_id")] if rec.get("incident_id") else []))
            if str(x).strip()
        ]
        if owned_set and rec_inc_ids and not (set(rec_inc_ids) & owned_set):
            continue
        matched.append(rec)
    matched.sort(key=lambda r: (str(r.get("submitted_at_utc") or ""), str(r.get("appeal_id") or "")), reverse=True)
    return matched

def reconcile_accountability_remediations(completions_doc, accountability_doc, dispatch_state_doc=None):
    """
    Deterministic 75% Self-Remediation & Peer-Remediation Reconciliation (`GOV-PROTO-2026-001`):
    Inspects verified completions with `has_regression_test: true` (and `ci_passed != False`)
    against `ledger/accountability-log.json` and `ledger/forensic-bug-dispatch-state.json`:
      - Same author (`merged_pr_author.lower() == attributed_author.lower()`) with regression test & passing CI:
          -> `remediation_status = "SELF_REMEDIATED"`, `self_remediated = True`,
             `effective_penalty_xp = round(base_escalated_penalty_xp * 0.25, 1)`, `forgiven_xp` recorded.
      - Different contributor:
          -> `remediation_status = "REMEDIATED_BY_PEER"`, `self_remediated = False`,
             original author's full historical penalty preserved (`forgiven_xp = 0.0`).
    """
    records = (accountability_doc or {}).get("records") or []
    completions = (completions_doc or {}).get("completions") or []
    dispatched = (dispatch_state_doc or {}).get("dispatched") or {}
    if not records or not completions:
        return {"changed": False, "self_remediated": 0, "peer_remediated": 0, "transitions": []}

    changed = False
    self_count = 0
    peer_count = 0
    transitions = []

    for comp in completions:
        if not isinstance(comp, dict):
            continue
        pr_author = normalize_github_login(comp.get("github"))
        task_uid = str(comp.get("task_uid") or "").strip().upper()
        if not pr_author or not task_uid:
            continue

        has_reg_test = bool(comp.get("has_regression_test"))
        ci_passed = comp.get("ci_passed", True) is not False
        comp_repo = _normalize_repo_slug_lower(comp.get("target_repo"))
        d_entry = dispatched.get(task_uid) if isinstance(dispatched, dict) else None
        finding_id = str(
            comp.get("finding_id")
            or (d_entry.get("finding_id") if isinstance(d_entry, dict) else "")
            or extract_finding_id_from_task_uid(task_uid)
        ).strip().upper()
        d_repo = _normalize_repo_slug_lower(
            (d_entry.get("target_repo") if isinstance(d_entry, dict) else "") or comp_repo
        )
        explicit_inc_ids = {
            str(x).strip().upper()
            for x in (
                (comp.get("incident_ids") or [])
                + (d_entry.get("incident_ids") if isinstance(d_entry, dict) and isinstance(d_entry.get("incident_ids"), list) else [])
            )
            if str(x).strip()
        }

        for rec in records:
            rec_inc_id = str(rec.get("incident_id") or "").strip().upper()
            rec_uid = str(rec.get("task_uid") or "").strip().upper()
            rec_finding = str(rec.get("finding_id") or "").strip().upper()
            rec_repo = _normalize_repo_slug_lower(rec.get("pilot_repo") or rec.get("repository"))

            matched = False
            if rec_inc_id and rec_inc_id in explicit_inc_ids:
                matched = True
            elif rec_uid and rec_uid == task_uid:
                matched = True
            elif finding_id and rec_finding == finding_id and d_repo and rec_repo == d_repo:
                matched = True

            if not matched:
                continue

            attributed = normalize_github_login((rec.get("responsible_author") or {}).get("github_login"))
            if not attributed:
                continue

            pen = compute_effective_incident_penalties(rec)
            base_escalated = pen["base_escalated_penalty_xp"]
            forgiveness_pct = float(rec.get("self_remediation_forgiveness_pct", 75) or 75)
            prev_status = str(rec.get("remediation_status") or "").strip().upper()
            same_author = pr_author.lower() == attributed.lower()

            if same_author:
                if not has_reg_test or not ci_passed:
                    continue
                eff_pen = round(base_escalated * (1.0 - forgiveness_pct / 100.0), 1)
                forgiven = round(abs(base_escalated - eff_pen), 1)
                already = (
                    prev_status == "SELF_REMEDIATED"
                    and bool(rec.get("self_remediated"))
                    and round(float(rec.get("effective_penalty_xp", 0.0)), 1) == eff_pen
                    and round(float(rec.get("forgiven_xp", 0.0)), 1) == forgiven
                )
                rec["remediation_status"] = "SELF_REMEDIATED"
                rec["self_remediated"] = True
                rec["base_escalated_penalty_xp"] = base_escalated
                rec["effective_penalty_xp"] = eff_pen
                rec["forgiven_xp"] = forgiven
                rec["remediated_by"] = f"@{pr_author}"
                rec["remediated_task_uid"] = task_uid
                if comp.get("pr_url"):
                    rec["remediated_pr_url"] = comp["pr_url"]
                if comp.get("merged_at"):
                    rec["remediated_at"] = comp["merged_at"]
                rec["regression_test_verified"] = True
                rec["ci_passed_verified"] = True
                if not already:
                    changed = True
                    self_count += 1
                    transitions.append({
                        "incident_id": rec.get("incident_id"),
                        "remediation_status": "SELF_REMEDIATED",
                        "forgiven_xp": forgiven,
                        "effective_penalty_xp": eff_pen,
                    })
            else:
                if prev_status == "SELF_REMEDIATED" or bool(rec.get("self_remediated")):
                    continue
                if not has_reg_test and not comp.get("pr_url"):
                    continue
                already = (
                    prev_status == "REMEDIATED_BY_PEER"
                    and not bool(rec.get("self_remediated"))
                    and round(float(rec.get("effective_penalty_xp", 0.0)), 1) == base_escalated
                )
                rec["remediation_status"] = "REMEDIATED_BY_PEER"
                rec["self_remediated"] = False
                rec["base_escalated_penalty_xp"] = base_escalated
                rec["effective_penalty_xp"] = base_escalated
                rec["forgiven_xp"] = 0.0
                rec["remediated_by"] = f"@{pr_author}"
                rec["remediated_task_uid"] = task_uid
                if comp.get("pr_url"):
                    rec["remediated_pr_url"] = comp["pr_url"]
                if comp.get("merged_at"):
                    rec["remediated_at"] = comp["merged_at"]
                rec["regression_test_verified"] = has_reg_test
                rec["ci_passed_verified"] = ci_passed
                if not already:
                    changed = True
                    peer_count += 1
                    transitions.append({
                        "incident_id": rec.get("incident_id"),
                        "remediation_status": "REMEDIATED_BY_PEER",
                        "forgiven_xp": 0.0,
                        "effective_penalty_xp": base_escalated,
                    })

    return {
        "changed": changed,
        "self_remediated": self_count,
        "peer_remediated": peer_count,
        "transitions": transitions,
    }

def compute_dual_ledger_stats(
    completions_doc,
    historical_doc=None,
    accountability_doc=None,
    registry=None,
    appeals_doc=None,
    supervisor_doc=None,
):
    """
    Aggregates:
      Net XP = Live Task-Hub XP
             + Historical-Verified Task XP (deduplicated against live PRs, multi-author share_pct)
             + Supervisor/Arbiter Review XP (20% defect-free PR credit; 0 XP if faulty)
             - Active Accountability Penalties (author incidents + 33% Preview Miss)
    Strictly NO zero floor: negative net balances are preserved and sorted verbatim.
    """
    repo_branch_map = {}
    for r in (registry or {}).get("repositories", []):
        r_slug = str(r.get("name") or r.get("repo_slug") or "").strip().lower()
        r_br = str(r.get("science_branch") or "").strip()
        if r_slug and r_br:
            repo_branch_map[r_slug] = r_br

    # Resolve known github_login -> HM-XXXXXXX map from verified completions
    login_to_cid = {}
    live_pr_keys = set()
    for c in (completions_doc or {}).get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = normalize_github_login(c.get("github"))
        if gh and is_valid_citizen_id(cid):
            login_to_cid[gh.lower()] = cid
        pk = _extract_pr_key(c.get("target_repo"), c.get("pr_url"))
        if pk:
            live_pr_keys.add(pk)

    def resolve_profile_identity(citizen_id, github_login):
        gh = normalize_github_login(github_login)
        cid = str(citizen_id or "").strip().upper()
        if not is_valid_citizen_id(cid) and gh and gh.lower() in login_to_cid:
            cid = login_to_cid[gh.lower()]
        if is_valid_citizen_id(cid):
            return cid, cid, gh, False
        key = f"unclaimed:{(gh or 'unknown').lower()}"
        return key, "PENDING_CITIZEN_ID", gh or "unknown", True

    contrib_stats = {}

    def get_bucket(profile_key, cid, gh, is_unclaimed):
        if profile_key not in contrib_stats:
            contrib_stats[profile_key] = {
                "profile_key": profile_key,
                "citizen_id": cid,
                "github": gh,
                "is_unclaimed": is_unclaimed,
                "live_xp": 0.0,
                "historical_xp": 0.0,
                "supervisor_xp": 0.0,
                "penalty_xp": 0.0,
                "author_penalty_xp": 0.0,
                "preview_miss_xp": 0.0,
                "total_xp": 0.0,
                "kpi_scores": [],
                "branches": defaultdict(float),
                "completed": [],
                "unique_live_task_uids": set(),
                "historical_deliveries": [],
                "historical_task_uids": set(),
                "supervisor_reviews": [],
                "accountability_incidents": [],
                "preview_miss_records": [],
                "accountability_appeals": [],
                "repos_touched": set(),
            }
        st = contrib_stats[profile_key]
        if gh and (not st["github"] or st["github"] == "unknown"):
            st["github"] = gh
        return st

    branch_top = defaultdict(lambda: defaultdict(float))

    # 1. Live Task-Hub Verified Completions
    for c in (completions_doc or {}).get("completions", []):
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(c.get("citizen_id"), c.get("github"))
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        xp = round(float(c.get("final_score", 0.0)), 1)
        st["live_xp"] = round(st["live_xp"] + xp, 1)
        st["kpi_scores"].append(float(c.get("reliability_100", 85)))
        c_uid = str(c.get("task_uid") or "").strip().upper()
        if c_uid:
            st["unique_live_task_uids"].add(c_uid)
        c_repo = str(c.get("target_repo", "")).strip().lower()
        if c_repo:
            st["repos_touched"].add(c_repo)
        br = repo_branch_map.get(c_repo) or c.get("science_branch") or "backend-distributed"
        st["branches"][br] = round(st["branches"][br] + xp, 1)
        st["completed"].append(c)
        branch_top[br][pkey] = round(branch_top[br][pkey] + xp, 1)

    # 2. Historical-Verified Deliveries (strictly deduplicated against live PRs)
    deduplicated_historical_count = 0
    for d in (historical_doc or {}).get("deliveries", []):
        pk = _extract_pr_key(d.get("target_repo"), d.get("pr_url"), d.get("pr_number"))
        if pk and pk in live_pr_keys:
            deduplicated_historical_count += 1
            continue
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(d.get("citizen_id"), d.get("github"))
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        mode = str(d.get("delivery_mode") or "merged_pr").lower()
        if "awarded_xp" in d and "base_xp" in d:
            base_xp = round(float(d["base_xp"]), 1)
            mult = float(d.get("delivery_multiplier", 0.5 if mode == "direct_push" else 1.0))
            awarded_xp = round(float(d["awarded_xp"]), 1)
        else:
            base_xp, mult, awarded_xp = compute_historical_award(d.get("tier", "L1"), mode)
        enriched = dict(d)
        enriched["citizen_id"] = cid
        enriched["base_xp"] = base_xp
        enriched["delivery_multiplier"] = mult
        enriched["awarded_xp"] = awarded_xp

        st["historical_xp"] = round(st["historical_xp"] + awarded_xp, 1)
        d_repo = str(d.get("target_repo", "")).strip().lower()
        if d_repo:
            st["repos_touched"].add(d_repo)
        ht_uid = str(d.get("historical_task_uid") or d.get("delivery_uid") or "").strip()
        if ht_uid:
            st["historical_task_uids"].add(ht_uid)
        br = repo_branch_map.get(d_repo) or d.get("science_branch") or "frontend-engineering"
        st["branches"][br] = round(st["branches"][br] + awarded_xp, 1)
        st["historical_deliveries"].append(enriched)
        branch_top[br][pkey] = round(branch_top[br][pkey] + awarded_xp, 1)

    # 2b. Supervisor & Human Final Code Arbiter Review Credit (+20%)
    for sr in (supervisor_doc or {}).get("reviews", []):
        rgh = normalize_github_login(sr.get("reviewer_login"))
        if not rgh:
            continue
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(sr.get("citizen_id"), rgh)
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        awarded_sup = round(float(sr.get("awarded_xp", 0.0)), 1)
        if str(sr.get("status") or "").upper() != "AWARDED_DEFECT_FREE":
            awarded_sup = 0.0
        enriched_sr = dict(sr)
        enriched_sr["citizen_id"] = cid
        enriched_sr["awarded_xp"] = awarded_sup
        st["supervisor_reviews"].append(enriched_sr)
        if awarded_sup > 0.0:
            st["supervisor_xp"] = round(st["supervisor_xp"] + awarded_sup, 1)
            s_repo = str(sr.get("target_repo", "")).strip().lower()
            if s_repo:
                st["repos_touched"].add(s_repo)
            br = repo_branch_map.get(s_repo) or sr.get("science_branch") or "devops-cybersecurity"
            st["branches"][br] = round(st["branches"][br] + awarded_sup, 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + awarded_sup, 1)

    # 3. Accountability Incidents & 33% Preview Miss Penalties
    for rec in (accountability_doc or {}).get("records", []):
        pen = compute_effective_incident_penalties(rec)
        repo_slug = re.sub(r"^WORLD-OF-METARANG/", "", str(rec.get("pilot_repo") or rec.get("repository") or ""), flags=re.IGNORECASE).strip().lower()
        br = repo_branch_map.get(repo_slug) or "devops-cybersecurity"

        author = rec.get("responsible_author") or {}
        if author.get("github_login") or is_valid_citizen_id(author.get("citizen_id")):
            pkey, cid, gh, is_unclaimed = resolve_profile_identity(author.get("citizen_id"), author.get("github_login"))
            st = get_bucket(pkey, cid, gh, is_unclaimed)
            st["author_penalty_xp"] = round(st["author_penalty_xp"] + pen["active_author_xp"], 1)
            st["penalty_xp"] = round(st["penalty_xp"] + pen["active_author_xp"], 1)
            if repo_slug:
                st["repos_touched"].add(repo_slug)
            st["branches"][br] = round(st["branches"][br] + pen["active_author_xp"], 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + pen["active_author_xp"], 1)
            inc_copy = dict(rec)
            inc_copy["active_xp_penalty"] = pen["active_author_xp"]
            st["accountability_incidents"].append(inc_copy)

        if pen["preview_miss_applicable"]:
            pm = rec.get("preview_miss_reviewer") or {}
            pkey, cid, gh, is_unclaimed = resolve_profile_identity(pm.get("citizen_id"), pm.get("github_login"))
            st = get_bucket(pkey, cid, gh, is_unclaimed)
            st["preview_miss_xp"] = round(st["preview_miss_xp"] + pen["preview_miss_xp"], 1)
            st["penalty_xp"] = round(st["penalty_xp"] + pen["preview_miss_xp"], 1)
            if repo_slug:
                st["repos_touched"].add(repo_slug)
            st["branches"][br] = round(st["branches"][br] + pen["preview_miss_xp"], 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + pen["preview_miss_xp"], 1)
            pm_copy = dict(rec)
            pm_copy["preview_miss_xp"] = pen["preview_miss_xp"]
            st["preview_miss_records"].append(pm_copy)

    # 4. Attach owner-verified Specialist Defense & Penalty Appeals
    if appeals_doc:
        for st in contrib_stats.values():
            owned_ids = [
                r.get("incident_id")
                for r in (st["accountability_incidents"] + st["preview_miss_records"])
                if r.get("incident_id")
            ]
            if owned_ids:
                st["accountability_appeals"] = filter_verified_appeals_for_owner(
                    appeals_doc, st["github"], owned_ids
                )

    # 5. Final Net XP (NO zero floor!)
    for st in contrib_stats.values():
        st["total_xp"] = round(
            st["live_xp"] + st["historical_xp"] + st["supervisor_xp"] + st["penalty_xp"],
            1,
        )

    ranked = sorted(
        contrib_stats.values(),
        key=lambda x: (-float(x["total_xp"]), x["github"].lower(), x["profile_key"]),
    )
    return {
        "contrib_stats": contrib_stats,
        "ranked": ranked,
        "branch_top": branch_top,
        "repo_branch_map": repo_branch_map,
        "deduplicated_historical_count": deduplicated_historical_count,
    }

def render_contributor_profile_markdown(st, roster_map=None):
    """Generates full multi-ledger profile Markdown with GitHub-native green/red MathJax XP & Shields badges."""
    pl, gh, cid, is_unclaimed, penalty_xp, author_pen_xp, pm_pen_xp, sup_reviews, sup_awarded_cnt, sup_xp = _render_profile_sections_1_to_2(st, roster_map=roster_map)
    _append_profile_section_3_supervisor(pl, sup_reviews, sup_awarded_cnt, sup_xp)
    # Section 4: Engineering Accountability & Preview Miss Log
    pl.append("## ۴. کارنامه پاسخگویی مهندسی و مسئولیت بازبینی (`GOV-PROTO-2026-001`) | Engineering Accountability & Preview Miss\n")
    if st["accountability_incidents"] or st["preview_miss_records"]:
        owned_incident_ids = [
            str(r.get("incident_id")).strip()
            for r in (st["accountability_incidents"] + st["preview_miss_records"])
            if r.get("incident_id")
        ]
        profile_appeals = list(st.get("accountability_appeals") or [])
        contested_inc_set = set()
        for apl in profile_appeals:
            for inc_id in apl.get("incident_ids") or ([apl.get("incident_id")] if apl.get("incident_id") else []):
                if inc_id:
                    contested_inc_set.add(str(inc_id).strip().upper())

        pl.extend([
            "| شناسه حادثه | یافته | مخزن | نقش | شدت | ضریب تکرار | وضعیت خوداصلاحی / اعتراض | کسر امتیاز | موقعیت کد |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])
        for inc in st["accountability_incidents"]:
            repo_s = re.sub(r"^WORLD-OF-METARANG/", "", str(inc.get("pilot_repo") or inc.get("repository") or ""), flags=re.IGNORECASE)
            inc_id_u = str(inc.get("incident_id") or "").strip().upper()
            remed_status = str(inc.get("remediation_status") or "").strip().upper()
            if remed_status == "SELF_REMEDIATED" or inc.get("self_remediated"):
                remed = "🛡️ Self-Remediated (75% Forgiven)"
            elif remed_status == "REMEDIATED_BY_PEER":
                peer_by = inc.get("remediated_by") or "peer"
                remed = f"🤝 Remediated by Peer ({peer_by})"
            else:
                remed = "⏳ Open (75% forgiveness eligible)"
            if inc_id_u in contested_inc_set or inc.get("appeal_status") == "APPEAL_FILED_PENDING_AI_ARBITRATION":
                remed = f"{remed} · {APPEAL_PENDING_STATUS_FA}"
            mult = inc.get("repeat_escalation_multiplier", 1.0)
            occ = inc.get("occurrence_in_category", 1)
            loc = inc.get("location") or inc.get("category") or "-"
            pl.append(
                f"| `{inc.get('incident_id')}` | `{inc.get('finding_id', inc.get('task_uid', '-'))}` | `{repo_s}` | Author | **{inc.get('severity')}** | `{mult}x` (Occ #{occ}) | {remed} | {format_xp_mathjax(inc.get('active_xp_penalty', 0.0))} | `{loc}` |"
            )
        for pm in st["preview_miss_records"]:
            repo_s = re.sub(r"^WORLD-OF-METARANG/", "", str(pm.get("pilot_repo") or pm.get("repository") or ""), flags=re.IGNORECASE)
            inc_id_u = str(pm.get("incident_id") or "").strip().upper()
            loc = pm.get("location") or pm.get("category") or "-"
            pr_n = (pm.get("preview_miss_reviewer") or {}).get("pr_number")
            pm_status = "Shared Merger/Reviewer Liability"
            if inc_id_u in contested_inc_set or pm.get("appeal_status") == "APPEAL_FILED_PENDING_AI_ARBITRATION":
                pm_status = f"{pm_status} · {APPEAL_PENDING_STATUS_FA}"
            pl.append(
                f"| `{pm.get('incident_id')}` | `{pm.get('finding_id', pm.get('task_uid', '-'))}` | `{repo_s}` | Preview Miss (33% · PR #{pr_n}) | **{pm.get('severity')}** | `0.33x` | {pm_status} | {format_xp_mathjax(pm.get('preview_miss_xp', 0.0))} | `{loc}` |"
            )
        pl.append("")

        appeal_url = build_appeal_defense_url(gh, cid, owned_incident_ids, is_unclaimed=is_unclaimed)
        pl.extend([
            "### 🛡️ جایگاه ثبت دفاعیه، اعتراض رسمی و مستندات متخصص (Specialist Defense & Evidence Record)",
            "",
            f"- **ورود مستقیم به فرم ثبت دفاعیه و مستندات:** [⚖️ ثبت دفاعیه و مستندات برای این کارنامه (مخصوص حساب @{gh})]({appeal_url})",
            f"- **قانون احراز هویت قطعی مالکیت (`GOV-PROTO-2026-001`):** ثبت دفاعیه، پیوست شواهد و اعتراض به کسورات این کارنامه **صرفاً** با حساب گیت‌هاب رسمی صاحب کارنامه (`@{gh}`) مجاز است. ارسال از هر حساب دیگر به‌صورت خودکار رد و بسته می‌شود (`appeal:unauthorized-actor`).",
            "",
        ])

        if profile_appeals:
            for apl in profile_appeals:
                aid = apl.get("appeal_id") or "APL-UNKNOWN"
                inc_list = apl.get("incident_ids") or ([apl.get("incident_id")] if apl.get("incident_id") else [])
                inc_badges = ", ".join(f"`{x}`" for x in inc_list) if inc_list else "-"
                submitted_at = apl.get("submitted_at_utc") or "-"
                remedy = apl.get("requested_remedy") or "ANNUL_PENALTY"
                contested_xp = float(apl.get("contested_xp", 0.0))
                issue_ref = f" · [مشاهده پرونده اعتراض]({apl['issue_url']})" if apl.get("issue_url") else ""
                stmt = str(apl.get("defense_statement") or "").strip()
                quoted_stmt = "\n".join(f"> {line}" if line.strip() else ">" for line in stmt.splitlines())
                ev_links = apl.get("evidence_links") or []
                verdict = apl.get("smart_arbitration_verdict") or {}
                ruling = verdict.get("final_ruling") or "Pending Smart Arbitration Council & Had-e-Tasar Quorum"

                pl.extend([
                    f"#### 📄 دفاعیه ثبت‌شده `{aid}` — {APPEAL_PENDING_STATUS_FA}",
                    f"- **حوادث مورد اعتراض (Contested Incidents):** {inc_badges} · **مجموع امتیاز مورد اعتراض:** {format_xp_mathjax(contested_xp)}",
                    f"- **درخواست اصلاحی (Requested Remedy):** `{remedy}` · **زمان ثبت (UTC):** `{submitted_at}` · **ثبت‌کننده احرازشده:** `@{gh}` (GitHub ID: `{apl.get('submitted_by_github_id', '-')}`){issue_ref}",
                    f"- **وضعیت داوری هوشمند (Smart Arbitration Verdict):** `{ruling}`",
                    "",
                    quoted_stmt,
                    "",
                ])
                if ev_links:
                    pl.append("- **مستندات و شواهد پیوست (Supporting Evidence):**")
                    for ev in ev_links:
                        ev_s = str(ev).strip()
                        if ev_s.startswith(("http://", "https://")):
                            pl.append(f"  - [{ev_s}]({ev_s})")
                        else:
                            pl.append(f"  - `{ev_s}`")
                    pl.append("")
        else:
            pl.append(
                f"> ℹ️ تاکنون دفاعیه یا اعتراض مستندی برای کسورات این کارنامه ثبت نشده است. صاحب حساب `@{gh}` می‌تواند از طریق لینک مستقیم بالا دفاعیه و شواهد خود را ثبت کند تا مستقیماً در همین گزارش نمایش داده شود.\n"
            )
    else:
        pl.append("> ✅ بدون حادثه امنیتی یا Preview Miss ثبت‌شده در کارنامه پاسخگویی.\n")

    return "\n".join(pl) + "\n"

def main():
    from datetime import datetime, timezone

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    registry = load_json("schema/repo-registry.json")
    taxonomy = load_json("schema/taxonomy-sciences.json")
    tasks_data = load_json("ledger/tasks-index.json")
    applicants = load_json("ledger/applicants-log.json")
    completions = load_json("ledger/verified-completions.json")

    historical_path = "ledger/historical-deliveries.json"
    historical_doc = load_json(historical_path) if os.path.exists(historical_path) else {"deliveries": []}
    supervisor_path = "ledger/supervisor-reviews.json"
    supervisor_doc = load_json(supervisor_path) if os.path.exists(supervisor_path) else {"reviews": []}
    catalog_path = "ledger/historical-tasks-catalog.json"
    catalog_doc = load_json(catalog_path) if os.path.exists(catalog_path) else None
    accountability_path = "ledger/accountability-log.json"
    accountability_doc = load_json(accountability_path) if os.path.exists(accountability_path) else {"records": []}
    appeals_path = "ledger/accountability-appeals.json"
    appeals_doc = load_json(appeals_path) if os.path.exists(appeals_path) else {"appeals": {}}
    dispatch_state_path = "ledger/forensic-bug-dispatch-state.json"
    dispatch_state_doc = load_json(dispatch_state_path) if os.path.exists(dispatch_state_path) else None

    roster_map = load_citizen_roster_map("schema/citizen-roster.json")

    # Option A (MR-PATH1-STEP4B): Retroactively & deterministically cap MULTI_REPO Task-UID XP
    recal_res = recalibrate_multi_repo_completions(completions, tasks_data)
    if recal_res["changed"]:
        completions["updated_at"] = now_iso
        write_json("ledger/verified-completions.json", completions)

    # Auto-claim hook: bind any unclaimed records whose GitHub login now has a verified HM-ID
    claim_res = auto_claim_unclaimed_contributors(
        completions,
        historical_doc,
        accountability_doc,
        profiles_dir="contributors/profiles",
        supervisor_doc=supervisor_doc,
        catalog_doc=catalog_doc,
    )

    # Automated 75% Self-Remediated forgiveness & peer-remediation reconciliation
    remed_res = reconcile_accountability_remediations(
        completions,
        accountability_doc,
        dispatch_state_doc=dispatch_state_doc,
    )
    if remed_res["changed"]:
        accountability_doc["updated_at"] = now_iso

    if claim_res["hist_changed"] and os.path.exists(historical_path):
        write_json(historical_path, historical_doc)
    if (claim_res["acc_changed"] or remed_res["changed"]) and os.path.exists(accountability_path):
        write_json(accountability_path, accountability_doc)
    if claim_res["sup_changed"] and os.path.exists(supervisor_path):
        write_json(supervisor_path, supervisor_doc)
    if claim_res["cat_changed"] and catalog_doc is not None and os.path.exists(catalog_path):
        write_json(catalog_path, catalog_doc)

    total_repos = registry.get("total_repositories") or len(registry.get("repositories", []))

    branch_titles = dict(CANONICAL_BRANCH_TITLES)
    for br in taxonomy.get("branches", []):
        branch_titles[br["id"]] = {"fa": br["title_fa"], "en": br["title_en"]}

    repos_by_branch = defaultdict(list)
    for r in registry.get("repositories", []):
        r_br = str(r.get("science_branch") or "").strip()
        if r_br:
            repos_by_branch[r_br].append(r)

    tasks_by_branch = defaultdict(list)
    for t in tasks_data.get("tasks", []):
        tasks_by_branch[t.get("science_branch", "backend-distributed")].append(t)

    dual = compute_dual_ledger_stats(
        completions,
        historical_doc=historical_doc,
        accountability_doc=accountability_doc,
        registry=registry,
        appeals_doc=appeals_doc,
        supervisor_doc=supervisor_doc,
    )
    contrib_stats = dual["contrib_stats"]
    ranked = dual["ranked"]
    branch_top = dual["branch_top"]

    # Emit unified all-contributor JSON ledgers (contributors-xp.json + Contributors_Master sheet payload)
    contributors_xp_doc = build_contributors_xp_doc(ranked, now_iso, roster_map=roster_map)
    write_json("ledger/contributors-xp.json", contributors_xp_doc)
    contributors_sheet_doc = build_contributors_master_sheet_doc(ranked, now_iso, roster_map=roster_map)
    write_json("ledger/contributors-master-sheet.json", contributors_sheet_doc)

    sci_index = [
        "# 🏛️ نقشه طبقه‌بندی علوم، مخازن استاندارد و متخصصان WORLD-OF-METARANG\n",
        f"تمامی **{total_repos} مخزن عمومی** ارگانیزیشن [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG) و امتیازات معتبر مجریان در ۷ شاخه علمی زیر دسته‌بندی می‌شوند.\n",
        "| شاخه علمی | تعداد مخازن | تسک‌های صف | فایل مرجع |",
        "| :--- | :---: | :---: | :--- |"
    ]

    for br in taxonomy["branches"]:
        bid = br["id"]
        brepos = repos_by_branch.get(bid, [])
        btasks = tasks_by_branch.get(bid, [])
        fname = os.path.basename(br["file"])
        sci_index.append(f"| **{br['title_fa']}** (`{br['title_en']}`) | {len(brepos)} | {len(btasks)} | [{fname}](./{fname}) |")

        lines = [
            f"# {br['title_fa']}",
            f"**{br['title_en']}**\n",
            f"**پشته فناوری مرجع:** `{'` · `'.join(br['core_stack'])}`\n",
            "## مخازن رسمی این شاخه در WORLD-OF-METARANG\n",
            "| مخزن | نام سابق (`iranpsc`) | پشته فناوری واقعی | موج | لایسنس هدف | تیم‌های مالک |",
            "| :--- | :--- | :--- | :---: | :---: | :--- |"
        ]
        for r in brepos:
            stack_txt = ", ".join(r.get("detected_stack", [])[:5]) if r.get("detected_stack") else r.get("raw_tech_summary", "-")
            teams_txt = ", ".join(f"`{t}`" for t in r.get("owning_teams", []))
            lines.append(f"| [{r['name']}]({r['url']}) | `{r.get('legacy_name', '-')}` | {stack_txt} | {r.get('wave', 1)} | `{r.get('target_license', 'AGPL-3.0')}` | {teams_txt} |")

        lines.append("\n## تسک‌های ثبت‌شده در صف این شاخه\n")
        if btasks:
            lines.append("| شناسه تسک | اپیک | مخزن مقصد | سطح | امتیاز پایه | نسخه تمپلیت | وضعیت |")
            lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
            for t in btasks:
                st_val = t.get("status") or t.get("stage", "scheduled")
                lines.append(f"| `{t['task_uid']}` | `{t.get('epic_uid', '-')}` | `{t['target_repo']}` | `{t['tier']}` | **{t['base_score']}** | `{t.get('template_version', 'v2.2.0')}` | `{st_val}` |")
        else:
            lines.append("> هنوز تسکی در صف این شاخه ثبت نشده است.\n")

        lines.append("\n## برترین مجریان تأییدشده این شاخه\n")
        leaders = sorted(branch_top[bid].items(), key=lambda x: x[1], reverse=True)
        if leaders:
            lines.append("| رتبه | شناسه شهروندی | گیت‌هاب | تراز خالص شاخه | رزومه |")
            lines.append("| :---: | :--- | :--- | :---: | :--- |")
            for rank, (pkey, xp) in enumerate(leaders, start=1):
                st = contrib_stats[pkey]
                gh = st["github"]
                cid_disp = (
                    resolve_unclaimed_identity_label(gh, roster_map)
                    if st["is_unclaimed"]
                    else f"`{st['citizen_id']}`"
                )
                prof_rel = build_profile_rel_path(st["citizen_id"], gh, is_unclaimed=st["is_unclaimed"], prefix="../contributors/profiles")
                lines.append(f"| {rank} | {cid_disp} | @{gh} | {format_xp_mathjax(xp)} | [مشاهده رزومه]({prof_rel}) |")
        else:
            lines.append("> پس از مرج اولین Pull Request تأییدشده توسط Gemini Spec Gate، امتیاز مجریان به‌صورت خودکار اینجا ثبت می‌شود.\n")

        write_md(br["file"], "\n".join(lines) + "\n")

    write_md("sciences/README.md", "\n".join(sci_index) + "\n")

    lb = [
        f"# 🏆 جدول رتبه‌بندی جامع {total_repos} مخزن، داوری سرپرست و کارنامه پاسخگویی WORLD-OF-METARANG | Verified Master Leaderboard\n",
        "تراز خالص هر مشارکت‌کننده برابر است با `Net XP = Live Task-Hub XP (Option A Multi-Repo Cap) + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون کف صفر). امتیازات مثبت با رنگ سبز و جرائم/ترازهای منفی با رنگ قرمز نمایش داده می‌شوند.\n",
        "| رتبه | توسعه‌دهنده | وضعیت شناسه (Identity Status) | سطح تخصصی | شاخص کیفیت (KPI) | تسک زنده / تاریخی | زنده (Live) | تاریخی (Hist) | داوری سرپرست (۲۰٪) | پاسخگویی (Penalties) | تراز خالص (Net XP) | رزومه و کارنامه AI |",
        "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |"
    ]
    if ranked:
        for i, st in enumerate(ranked, start=1):
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            gh = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st["is_unclaimed"])
            status_lbl = resolve_unclaimed_identity_label(gh, roster_map) if is_unclaimed else f"🟢 `Claimed {cid}`"
            prof_rel = build_profile_rel_path(cid, gh, is_unclaimed=is_unclaimed, prefix="./profiles")
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            unique_live_tasks = len(
                st.get("unique_live_task_uids")
                or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
            )
            total_live_prs = len(st.get("completed") or [])
            kpi_type, kpi_score = compute_contributor_kpi(st)
            links = (
                f"[رزومه]({prof_rel})"
                if is_unclaimed
                else f"[رزومه]({prof_rel}) · [کارنامه‌های AI](./evaluations/{cid}/)"
            )
            lb.append(
                f"| {rank_medal(i)} | @{gh} | {status_lbl} | {tier_label} | `{kpi_type}: {kpi_score:.1f}/100` | `✅ {unique_live_tasks} Tasks ({total_live_prs} PRs) · 📜 {ht_cnt} HT-* · 🏛 All-Time {unique_live_tasks + ht_cnt} Tasks / {total_live_prs + ht_cnt} Deliveries` | {format_xp_mathjax(st['live_xp'])} | {format_xp_mathjax(st['historical_xp'])} | {format_xp_mathjax(st.get('supervisor_xp', 0.0))} | {format_xp_mathjax(st['penalty_xp'])} | {format_xp_mathjax(st['total_xp'])} | {links} |"
            )
    else:
        lb.append("| - | آماده ثبت اولین مجری تأییدشده در WORLD-OF-METARANG | - | - | - | - | - | - | - | - | 0 | - |")
    write_md("contributors/LEADERBOARD.md", "\n".join(lb) + "\n")

    ar = [
        "# 🧑‍💻 فهرست زنده متقاضیان و مجریان فعال | Live Active Roster & SLA Tracker\n",
        "به‌روزرسانی خودکار از طریق Webhook سازمان (`WORLD-OF-METARANG Governance App`) برای دستورات `/apply` و `/assign` و پایش خودکار مهلت زمانی (SLA).\n",
        "| شناسه تسک | مخزن | شناسه شهروندی | گیت‌هاب | تاریخ تخصیص | مهلت SLA |",
        "| :--- | :--- | :--- | :--- | :---: | :---: |"
    ]
    active = applicants.get("active_assignments", [])
    if active:
        for a in active:
            ar.append(f"| `{a['task_uid']}` | `{a['target_repo']}` | `{a['citizen_id']}` | @{a['github']} | {a.get('assigned_at', '-')} | {a.get('sla_due', '-')} |")
    else:
        ar.append("| - | آماده تخصیص تسک‌های تاییدشده (`status:approved`) با دستور `/apply` | - | - | - | - |")
    write_md("contributors/ACTIVE_ROSTER.md", "\n".join(ar) + "\n")

    # Write flat profiles: `contributors/profiles/HM-*.md` & `contributors/profiles/<login>.md`
    expected_profile_files = {"TEMPLATE-HM-xxxxxxx.md"}
    if os.path.isdir("schema/bots"):
        expected_profile_files.update(
            f"{os.path.splitext(b)[0]}.md" for b in os.listdir("schema/bots") if b.endswith(".json")
        )
    for st in ranked:
        rel_path = build_profile_rel_path(st["citizen_id"], st["github"], is_unclaimed=st["is_unclaimed"])
        write_md(rel_path, render_contributor_profile_markdown(st, roster_map=roster_map))
        expected_profile_files.add(os.path.basename(rel_path))

    # Prune any stale profile markdown files no longer in ranked set
    if os.path.isdir("contributors/profiles"):
        for fname in sorted(os.listdir("contributors/profiles")):
            full_p = os.path.join("contributors/profiles", fname)
            if os.path.isfile(full_p) and fname.endswith(".md") and fname not in expected_profile_files:
                os.remove(full_p)

    # Sync unified all-contributor leaderboard across root README.md AND all 6 docs/i18n translations
    readme_targets = [
        ("README.md", "en", "."),
        ("docs/i18n/README.fa.md", "fa", "../.."),
        ("docs/i18n/README.ar.md", "ar", "../.."),
        ("docs/i18n/README.ru.md", "ru", "../.."),
        ("docs/i18n/README.zh.md", "zh", "../.."),
        ("docs/i18n/README.tr.md", "tr", "../.."),
        ("docs/i18n/README.ja.md", "ja", "../.."),
    ]
    updated_readmes = 0
    for rpath, rlang, rprefix in readme_targets:
        if os.path.exists(rpath):
            comp_md = build_readme_developer_component(
                ranked,
                branch_titles,
                lang=rlang,
                rel_prefix=rprefix,
                roster_map=roster_map,
            )
            if sync_developer_ranking_into_readme(
                rpath,
                comp_md,
                doc_rev_iso=now_iso,
                doc_rev_tag="MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION",
            ):
                updated_readmes += 1

    print(
        f"Rebuilt all WORLD-OF-METARANG science pages ({total_repos} repos), unified leaderboard ({len(ranked)} contributors), flat profiles, contributors-xp.json, contributors-master-sheet.json, and {updated_readmes}/7 localized READMEs."
    )
    return {
        "completions": completions.get("completions", []),
        "contrib_stats": contrib_stats,
        "ranked": ranked,
        "branch_titles": branch_titles,
        "claim_result": claim_res,
        "recalibration_result": recal_res,
        "contributors_xp": contributors_xp_doc,
        "contributors_master_sheet": contributors_sheet_doc,
        "tasks_by_uid": {
            str(t.get("task_uid", "")).upper(): t
            for t in tasks_data.get("tasks", [])
            if t.get("task_uid")
        },
    }

def notify_latest_completion_from_ledger():
    webhook_url = os.environ.get("BALE_ROUTER_XP_WEBHOOK_URL", "").strip()
    hmac_secret = (
        os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
        or os.environ.get("XP_NOTIFY_HMAC_SECRET", "").strip()
    )
    if not webhook_url or not hmac_secret:
        print("Skipping optional post-resume XP Bale callback (BALE_ROUTER_XP_WEBHOOK_URL or XP_AWARD_HMAC_SECRET not set).")
        return {"ok": False, "skipped": True}

    taxonomy = load_json("schema/taxonomy-sciences.json")
    registry = load_json("schema/repo-registry.json")
    tasks_data = load_json("ledger/tasks-index.json")
    completions_data = load_json("ledger/verified-completions.json")
    completions_list = completions_data.get("completions", [])
    if not completions_list:
        print("No verified completions found; skipping XP Bale callback.")
        return {"ok": False, "skipped": True, "reason": "empty_completions"}

    historical_doc = load_json("ledger/historical-deliveries.json") if os.path.exists("ledger/historical-deliveries.json") else {"deliveries": []}
    supervisor_doc = load_json("ledger/supervisor-reviews.json") if os.path.exists("ledger/supervisor-reviews.json") else {"reviews": []}
    accountability_doc = load_json("ledger/accountability-log.json") if os.path.exists("ledger/accountability-log.json") else {"records": []}
    dual = compute_dual_ledger_stats(
        completions_data,
        historical_doc,
        accountability_doc,
        registry=registry,
        supervisor_doc=supervisor_doc,
    )
    repo_branch_map = dual["repo_branch_map"]
    contrib_stats = dual["contrib_stats"]
    ranked = dual["ranked"]

    branch_titles = dict(CANONICAL_BRANCH_TITLES)
    for br in taxonomy.get("branches", []):
        branch_titles[br["id"]] = {"fa": br["title_fa"], "en": br["title_en"]}

    tasks_by_uid = {
        str(t.get("task_uid", "")).upper(): t
        for t in tasks_data.get("tasks", [])
        if t.get("task_uid")
    }
    latest = dict(completions_list[-1])
    latest_repo = str(latest.get("target_repo", "")).strip().lower()
    if latest_repo in repo_branch_map:
        latest["science_branch"] = repo_branch_map[latest_repo]
    payload = build_xp_award_payload_for_completion(latest, contrib_stats, ranked, branch_titles, tasks_by_uid)
    res = post_signed_xp_award_callback(payload, webhook_url, hmac_secret)
    print(f"Post-resume signed XP callback result for {payload['delivery_id']}: {json.dumps(res, ensure_ascii=False)}")
    return res

def cli():
    parser = argparse.ArgumentParser(description="Rebuild WORLD-OF-METARANG science pages, unified leaderboard, flat profiles, and 7-language READMEs.")
    parser.add_argument("--notify-latest", action="store_true", help="Also send optional signed HMAC XP callback for latest completion after rebuild.")
    parser.add_argument("--notify-only", action="store_true", help="Only send optional signed HMAC XP callback for latest completion without rewriting files.")
    args = parser.parse_args()

    if args.notify_only:
        notify_latest_completion_from_ledger()
        return

    main()
    if args.notify_latest or os.environ.get("ENABLE_RESUME_BALE_CALLBACK") == "1":
        notify_latest_completion_from_ledger()

if __name__ == "__main__":
    cli()
