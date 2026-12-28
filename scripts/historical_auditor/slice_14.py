"""Companion module slice_14 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
from collections import defaultdict
import re
from historical_auditor.slice_02 import MERGE_PR_SUBJECT_RE, PR_NUM_IN_SUBJECT_RE, REVERSE_SYNC_TITLE_RE, UMBRELLA_HEAD_BRANCH_RE
def extract_faulty_prs_from_accountability(accountability_doc: dict[str, Any]) -> tuple[dict[tuple[str, int], list[str]], dict[tuple[str, str], list[str]]]:
    faulty_prs: dict[tuple[str, int], list[str]] = defaultdict(list)
    faulty_shas: dict[tuple[str, str], list[str]] = defaultdict(list)
    for rec in (accountability_doc or {}).get("records", []):
        inc_id = str(rec.get("incident_id") or "").strip()
        if not inc_id:
            continue
        repo = re.sub(
            r"^WORLD-OF-METARANG/",
            "",
            str(rec.get("pilot_repo") or rec.get("repository") or ""),
            flags=re.I,
        ).strip().lower()
        if not repo:
            continue
        for ic in rec.get("introducing_commits") or []:
            prn = ic.get("pr_number")
            if prn is not None:
                try:
                    faulty_prs[(repo, int(prn))].append(inc_id)
                except ValueError:
                    pass
            sha = str(ic.get("sha") or "").strip().lower()
            if sha:
                faulty_shas[(repo, sha)].append(inc_id)
        pm = rec.get("preview_miss_reviewer") or {}
        if pm.get("pr_number") is not None:
            try:
                faulty_prs[(repo, int(pm["pr_number"]))].append(inc_id)
            except ValueError:
                pass
    return faulty_prs, faulty_shas

def _iso_to_ts(iso_str: str) -> float:
    s = str(iso_str or "").strip()
    if not s:
        return 0.0
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0

def is_reverse_sync_pr(pr: dict[str, Any], default_branch: str) -> bool:
    """
    Returns True for reverse merge-back PRs (`main -> dev/develop/staging/feature`)
    that sync `main` down into a development branch rather than delivering new code to `main`.
    """
    base_ref = str(pr.get("baseRefName") or "").strip()
    head_ref = str(pr.get("headRefName") or "").strip()
    title = str(pr.get("title") or "").strip()
    if base_ref and base_ref != default_branch:
        if head_ref == default_branch:
            return True
        if REVERSE_SYNC_TITLE_RE.search(title):
            return True
    return False

def is_umbrella_head_branch(head_ref: str) -> bool:
    return bool(UMBRELLA_HEAD_BRANCH_RE.match(str(head_ref or "").strip()))

def deduplicate_umbrella_pr_commits(
    pr_number: int,
    commit_objs: list[dict[str, Any]],
    credited_commit_shas: set[str],
    credited_pr_numbers: set[int],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Separates commits in a PR into `(net_new_commits, already_credited_commits)` so umbrella
    promotion PRs (`Develop to main`, `Dev`, etc.) NEVER double-count commits already credited
    to underlying `feature -> dev` PRs or earlier landed PRs.
    """
    net_new: list[dict[str, Any]] = []
    already_credited: list[dict[str, Any]] = []

    for c in commit_objs:
        oid = str(c.get("oid") or "").strip()
        headline = str(c.get("messageHeadline") or "").strip()
        m_mpr = MERGE_PR_SUBJECT_RE.search(headline)
        m_sq = PR_NUM_IN_SUBJECT_RE.search(headline)
        ref_num = int(m_mpr.group(1)) if m_mpr else (int(m_sq.group(1)) if m_sq else None)

        if (oid and oid in credited_commit_shas) or (
            ref_num is not None and ref_num != pr_number and ref_num in credited_pr_numbers
        ):
            already_credited.append(c)
        else:
            net_new.append(c)

    return net_new, already_credited
