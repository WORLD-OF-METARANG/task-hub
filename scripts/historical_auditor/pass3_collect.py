"""Companion module pass3_collect for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from historical_auditor.slice_03 import is_automated_commit_message
from historical_auditor.slice_04 import is_ignored_path
from historical_auditor.slice_12 import resolve_commit_human_actors
from historical_auditor.slice_14 import _iso_to_ts
def _collect_direct_push_groups(all_commits, credited_commit_shas, commit_stats, unambiguous_email_map, known_logins_by_low, revert_commit_shas, reverted_commit_shas):
    dp_commits: list[dict[str, Any]] = []
    non_first_parent_direct_commits_recovered = 0
    for c in all_commits:
        sha = c["sha"]
        if sha in credited_commit_shas:
            continue
        # Skip merge commits (their authored work lives in their non-merge parent commits, already in all_commits)
        if len(c["parents"]) >= 2:
            continue
        if is_automated_commit_message(c["subject"]):
            continue
        st = commit_stats.get(sha) or {}
        actors = resolve_commit_human_actors(
            st.get("login"),
            c["author_name"],
            c["author_email"],
            c["body"],
            unambiguous_email_map,
            known_logins_by_low,
            committer_login=st.get("committer_login"),
            committer_name=c.get("committer_name"),
            committer_email=c.get("committer_email"),
        )
        if not actors:
            continue
        if not c.get("is_first_parent", True):
            non_first_parent_direct_commits_recovered += 1

        files = c["files"]
        eff_files = [f for f in files if not is_ignored_path(f)]
        raw_add = int(st.get("additions") or 0)
        raw_del = int(st.get("deletions") or 0)
        ratio = (len(eff_files) / max(len(files), 1)) if files else 1.0
        eff_add = int(round(raw_add * ratio))
        eff_del = int(round(raw_del * ratio))

        is_rev = (sha in revert_commit_shas) or (sha[:7] in reverted_commit_shas)
        rev_by = "SELF_REVERT_COMMIT" if sha in revert_commit_shas else reverted_commit_shas.get(sha[:7])
        actors_key = tuple(sorted(a.lower() for a in actors))
        dp_commits.append({
            "sha": sha,
            "actors": actors,
            "actors_key": actors_key,
            "committed_at": c["committed_at"] or c["authored_at"],
            "day": (c["committed_at"] or c["authored_at"])[:10],
            "ts": _iso_to_ts(c["committed_at"] or c["authored_at"]),
            "subject": c["subject"],
            "files": files,
            "eff_files": eff_files,
            "eff_add": eff_add,
            "eff_del": eff_del,
            "is_reverted": is_rev,
            "reverted_by": rev_by,
        })

    # Group consecutive direct pushes by same actor(s) on same UTC calendar day (within 6h, reverts isolated)
    dp_groups: list[list[dict[str, Any]]] = []
    for item in dp_commits:
        if (
            dp_groups
            and not item["is_reverted"]
            and not dp_groups[-1][0]["is_reverted"]
            and dp_groups[-1][0]["actors_key"] == item["actors_key"]
            and dp_groups[-1][0]["day"] == item["day"]
            and abs(item["ts"] - dp_groups[-1][-1]["ts"]) <= 6 * 3600
        ):
            dp_groups[-1].append(item)
        else:
            dp_groups.append([item])

    return dp_groups, non_first_parent_direct_commits_recovered
