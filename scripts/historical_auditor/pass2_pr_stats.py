"""Companion module pass2_pr_stats for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_01 import ORG
from historical_auditor.slice_04 import is_ignored_path
def _extract_pr_metadata_and_file_stats(pr, default_branch, repo_slug, landing_mode, commits_cache, commit_stats, files_by_sha, cache_dir):
    num = int(pr["number"])
    base_ref = str(pr.get("baseRefName") or default_branch).strip()
    pr_author_login = ((pr.get("author") or {}).get("login") or "").strip()
    merged_by_login = ((pr.get("mergedBy") or {}).get("login") or "").strip()
    merge_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
    pr_title = str(pr.get("title") or f"PR #{num}").strip()
    pr_url = str(pr.get("url") or f"https://github.com/{ORG}/{repo_slug}/pull/{num}").strip()
    merged_at = str(pr.get("mergedAt") or "").strip()
    l_mode = landing_mode.get(num, "DIRECT_ANCESTRY")

    # Hydrate all PR commits (including >50 commits hydrated from GraphQL commit_stats)
    if num in commits_cache:
        commit_objs = commits_cache[num]
    else:
        commit_objs = hydrate_pr_commits(pr, repo_slug, commit_stats, files_by_sha, cache_dir=cache_dir)
        commits_cache[num] = commit_objs

    # Collect PR files (effective vs ignored)
    pr_file_nodes = ((pr.get("files") or {}).get("nodes") or [])
    all_files = [str(fn.get("path") or "").strip() for fn in pr_file_nodes if isinstance(fn, dict) and fn.get("path")]
    if not all_files and merge_oid in files_by_sha:
        all_files = list(files_by_sha[merge_oid])
    eff_files_nodes = [fn for fn in pr_file_nodes if isinstance(fn, dict) and fn.get("path") and not is_ignored_path(fn["path"])]
    eff_files = [f for f in all_files if not is_ignored_path(f)]

    if eff_files_nodes:
        eff_add = sum(int(fn.get("additions") or 0) for fn in eff_files_nodes)
        eff_del = sum(int(fn.get("deletions") or 0) for fn in eff_files_nodes)
        eff_file_cnt = len(eff_files_nodes)
    else:
        raw_add = int(pr.get("additions") or 0)
        raw_del = int(pr.get("deletions") or 0)
        ratio = (len(eff_files) / max(len(all_files), 1)) if all_files else 1.0
        eff_add = int(round(raw_add * ratio))
        eff_del = int(round(raw_del * ratio))
        eff_file_cnt = len(eff_files) if all_files else int(pr.get("changedFiles") or 0)

    return num, base_ref, pr_author_login, merged_by_login, merge_oid, pr_title, pr_url, merged_at, l_mode, commit_objs, all_files, eff_files, eff_add, eff_del, eff_file_cnt
