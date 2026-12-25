"""Builders for Master Sheet Tabs 7..10 (Contributors, Forensic Bugs, Historical Tasks, Core Algorithms)."""
from __future__ import annotations

from typing import Any
from .core_tabs import strip_org

_CLOSED_DISPATCH_STATES = frozenset({
    "SKIPPED_ALREADY_CLOSED",
    "COMPLETED",
    "CLOSED_ON_GITHUB",
    "SELF_REMEDIATED",
    "REMEDIATED_BY_PEER",
})


def build_contributors_rows(contrib_doc: dict[str, Any], now_iso: str) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for r in contrib_doc.get("rows") or []:
        rows.append([
            int(r.get("rank") or 0),
            str(r.get("profile_id_or_login") or ""),
            str(r.get("citizen_id_status") or ""),
            str(r.get("github_login") or ""),
            str(r.get("career_tier") or ""),
            int(r.get("repos_contributed_count") or 0),
            int(r.get("live_tasks_count") or 0),
            int(r.get("live_prs_count") or 0),
            int(r.get("historical_tasks_count") or 0),
            str(r.get("kpi_type") or "Hist-KPI"),
            round(float(r.get("kpi_score_100") or 0.0), 1),
            float(r.get("live_xp") or 0),
            float(r.get("historical_verified_xp") or 0),
            float(r.get("supervisor_arbiter_xp") or 0),
            float(r.get("active_penalties_xp") or 0),
            str(r.get("appeal_status") or "CLEAN_RECORD"),
            float(r.get("net_total_xp") or 0),
            str(r.get("profile_github_url") or ""),
            str(r.get("updated_at_utc") or now_iso),
        ])
    return rows


def _collect_completed_uids(
    comp_doc: dict[str, Any] | None,
    tasks_doc: dict[str, Any] | None,
) -> set[str]:
    done: set[str] = set()
    for c in (comp_doc or {}).get("completions") or []:
        u = str(c.get("task_uid") or "").strip().upper()
        if u:
            done.add(u)
    for t in (tasks_doc or {}).get("tasks") or []:
        u = str(t.get("task_uid") or "").strip().upper()
        if u and (
            str(t.get("stage") or "").lower() == "completed"
            or str(t.get("hub_status") or "").upper() == "COMPLETED"
        ):
            done.add(u)
    return done


def build_forensic_bugs_rows(
    forensic_doc: dict[str, Any],
    dispatch_doc: dict[str, Any],
    accountability_doc: dict[str, Any],
    rca_doc: dict[str, Any],
    dossier_index: dict[str, Any],
    comp_doc: dict[str, Any] | None = None,
    tasks_doc: dict[str, Any] | None = None,
) -> list[list[Any]]:
    dispatched = dispatch_doc.get("dispatched") or {}
    dossier_repos = dossier_index.get("repositories") or {}
    completed_uids = _collect_completed_uids(comp_doc, tasks_doc)

    acc_by_inc: dict[str, dict[str, Any]] = {}
    acc_by_uid: dict[str, dict[str, Any]] = {}
    for rec in accountability_doc.get("records") or []:
        inc = str(rec.get("incident_id") or "").strip().upper()
        uid = str(rec.get("task_uid") or "").strip().upper()
        if inc:
            acc_by_inc[inc] = rec
        if uid:
            acc_by_uid[uid] = rec

    rca_by_repo: dict[str, str] = {}
    for rca in (rca_doc.get("records") or {}).values():
        src = strip_org(str(rca.get("source_issue") or "").split("#")[0]).lower()
        link = f"[{rca.get('task_uid', '')}] {rca.get('master_issue_url', '')}".strip()
        if src and link:
            rca_by_repo[src] = link

    rows: list[list[Any]] = []
    for it in forensic_doc.get("issues") or []:
        fid = str(it.get("finding_id") or "").strip()
        uid = str(it.get("task_uid") or "").strip()
        uid_up = uid.upper()
        repo = strip_org(it.get("sub_repo") or it.get("target_repo") or "")
        disp = dispatched.get(uid) or {}
        inc_ids = [str(x).upper() for x in (it.get("incident_ids") or [])]
        acc = acc_by_uid.get(uid_up) or next((acc_by_inc[i] for i in inc_ids if i in acc_by_inc), None)

        raw_disp_status = str(disp.get("status") or "STAGED_FOR_REMEDIATION").strip().upper()
        gh_issue_closed = str(disp.get("github_issue_state") or "").strip().upper() == "CLOSED"
        acc_rem = str((acc or {}).get("remediation_status") or "").strip().upper()

        if acc_rem == "SELF_REMEDIATED":
            self_rem = "75% Self-Remediated"
            status = "SELF_REMEDIATED"
        elif acc_rem == "REMEDIATED_BY_PEER":
            self_rem = "Remediated By Peer (0% Forgiveness)"
            status = "REMEDIATED_BY_PEER"
        elif raw_disp_status == "SKIPPED_ALREADY_CLOSED":
            self_rem = "Closed / Verified"
            status = "SKIPPED_ALREADY_CLOSED"
        elif uid_up in completed_uids or gh_issue_closed or raw_disp_status in _CLOSED_DISPATCH_STATES:
            self_rem = "Closed / Verified"
            status = "COMPLETED"
        else:
            self_rem = "Eligible (75% Self-Remediated on Verified Fix)"
            status = raw_disp_status or "STAGED_FOR_REMEDIATION"

        d_entry = dossier_repos.get(repo) or {}
        dossier_url = str(
            d_entry.get("dossier_url")
            or "https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/dossier-url-index.json"
        )
        rows.append([
            fid,
            uid,
            str(it.get("severity") or "MEDIUM"),
            str(it.get("priority") or "P2"),
            repo,
            str(it.get("domain") or "devops"),
            str(it.get("tier") or "L3-advanced"),
            status,
            self_rem,
            str(it.get("attributed_author") or "Unassigned"),
            str(it.get("author_xp_penalty_label") or "0 XP"),
            rca_by_repo.get(repo.lower(), ""),
            dossier_url,
            str(it.get("location") or "")[:200],
        ])
    return rows


def build_historical_tasks_rows(hist_doc: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for t in hist_doc.get("tasks") or []:
        ht_uid = str(t.get("historical_task_uid") or "")
        contribs = t.get("contributors") or []
        author_parts: list[str] = []
        for c in contribs[:5]:
            if isinstance(c, dict):
                who = c.get("github_login") or c.get("profile_id") or c.get("author") or "unknown"
                share = c.get("share_pct") or c.get("proportion_pct")
                xp = c.get("awarded_xp") or c.get("xp")
                if share is not None:
                    author_parts.append(f"{who} ({share}%)")
                elif xp is not None:
                    author_parts.append(f"{who} ({xp} XP)")
                else:
                    author_parts.append(str(who))
            else:
                author_parts.append(str(c))
        anchor = str(t.get("evolution_ready_anchor") or f"Evolves-From: {ht_uid}")
        rows.append([
            ht_uid,
            strip_org(t.get("repo_slug") or ""),
            str(t.get("science_branch") or ""),
            str(t.get("capability_domain") or ""),
            str(t.get("feature_module") or ""),
            str(t.get("tier") or ""),
            str(t.get("delivery_type") or ""),
            str(t.get("title_en") or "")[:180],
            str(t.get("title_fa") or "")[:180],
            "; ".join(author_parts),
            float(t.get("effective_pool_xp") or 0),
            anchor,
            str(t.get("completed_at_utc") or ""),
        ])
    return rows


def build_core_algorithms_rows(algo_doc: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for a in algo_doc.get("algorithms") or []:
        rows.append([
            str(a.get("algo_id") or ""),
            str(a.get("category") or ""),
            strip_org(a.get("source_repo") or ""),
            str(a.get("title_en") or ""),
            str(a.get("symbol_name") or ""),
            "LOCKED" if a.get("invariant_locked") else "TRACKED",
            str(a.get("time_complexity") or "O(N)"),
            str(a.get("space_complexity") or "O(N)"),
            str(a.get("test_coverage_status") or "unknown"),
            str(a.get("permalink") or ""),
            str(a.get("sha256_ast_fingerprint") or ""),
            str(a.get("verified_at_utc") or ""),
        ])
    return rows
