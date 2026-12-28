#!/usr/bin/env python3
"""MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS — Full `origin/main` Ancestry Historical Auditor."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from historical_auditor.slice_01 import BOT_EMAIL_MARKERS, BOT_LOGINS_EXACT, BOT_NAMES_EXACT, DEFAULT_CACHE_DIR, ORG, REPO_CODES, ROOT, SUPERVISOR_BONUS_RATE, TIERS_BASE_XP, _load_repo_codes
from historical_auditor.slice_02 import AUTOMATED_COMMIT_PATTERNS, CO_AUTHOR_RE, IGNORED_PATH_PREFIXES, IGNORED_SUFFIXES, LOCKFILE_BASENAMES, MASS_FORMAT_KEYWORDS_RE, MERGE_BACK_RE, MERGE_PR_SUBJECT_RE, PR_NUM_IN_SUBJECT_RE, REVERSE_SYNC_TITLE_RE, REVERT_HEADLINE_RE, REVERT_PR_RE, REVERT_SHA_RE, UMBRELLA_HEAD_BRANCH_RE
from historical_auditor.slice_03 import CAPABILITY_RULES, FORMAT_CONFIG_FILES, FUNCTIONAL_KEYWORDS_RE, PERSIAN_DIGITS, VALID_CITIZEN_ID_RE, get_repo_code, is_automated_commit_message, is_bot_actor, is_valid_citizen_id, to_persian_digits
from historical_auditor.slice_04 import detect_mass_format_sweep, detect_revert_target, is_ignored_path, normalize_git_handle
from historical_auditor.slice_05 import classify_tier, infer_capability_and_titles
from historical_auditor.slice_06 import allocate_proportional_shares
from historical_auditor.slice_07 import compute_supervisor_credits
from historical_auditor.slice_08 import _run_gh_json, ensure_bare_main_clone
from historical_auditor.slice_09 import parse_local_main_history
from historical_auditor.slice_10 import PR_GRAPHQL_QUERY, compute_patch_id_for_commit, get_merge_commit_branch_shas
from historical_auditor.slice_11 import HISTORY_GRAPHQL_QUERY, fetch_commit_files_rest, resolve_author_login
from historical_auditor.slice_12 import resolve_commit_human_actors
from historical_auditor.slice_13 import build_unambiguous_email_map, extract_live_credited_prs
from historical_auditor.slice_14 import _iso_to_ts, deduplicate_umbrella_pr_commits, extract_faulty_prs_from_accountability, is_reverse_sync_pr, is_umbrella_head_branch
from historical_auditor.slice_15 import reconcile_repo_contributors
from historical_auditor.slice_16 import validate_catalog_invariants, write_json
from historical_auditor.pass2_pr_stats import _extract_pr_metadata_and_file_stats
from historical_auditor.pass2_live_pr import _record_live_credited_pr
from historical_auditor.pass2_pr_weights import _score_pr_contributors
from historical_auditor.pass2_pr_unit import _finalize_merged_pr_unit
from historical_auditor.pass3_collect import _collect_direct_push_groups
from historical_auditor.pass3_units import _append_direct_push_work_units
from historical_auditor.pass4_pr_deliv import _emit_merged_pr_deliveries
from historical_auditor.pass4_dp_sup import _emit_dp_deliveries_and_sup_reviews
from historical_auditor.pass4_finalize import _emit_tasks_and_build_repo_result
def fetch_merged_prs_graphql(repo_slug: str, cache_dir: pathlib.Path | None = None) -> list[dict[str, Any]]:
    cache_file = (cache_dir / "graphql_v2" / f"{repo_slug.replace('/', '__')}.prs.json") if cache_dir else None
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    prs: list[dict[str, Any]] = []
    cursor: str | None = None
    page_size = 15
    while True:
        data = None
        last_err: Exception | None = None
        for ps in (page_size, 8, 4, 2):
            args = [
                "api", "graphql",
                "-F", f"owner={ORG}",
                "-F", f"name={repo_slug}",
                "-F", f"pageSize={ps}",
                "-f", f"query={PR_GRAPHQL_QUERY}",
            ]
            if cursor:
                args.extend(["-F", f"cursor={cursor}"])
            try:
                data = _run_gh_json(args, retries=3)
                page_size = min(15, max(ps, 8))
                break
            except Exception as exc:
                last_err = exc
                time.sleep(1.5)
        if data is None:
            raise RuntimeError(f"GraphQL PR fetch failed for {repo_slug} at cursor={cursor}: {last_err}")
        pr_conn = (((data or {}).get("data") or {}).get("repository") or {}).get("pullRequests") or {}
        nodes = pr_conn.get("nodes") or []
        prs.extend([n for n in nodes if isinstance(n, dict)])
        page = pr_conn.get("pageInfo") or {}
        if not page.get("hasNextPage") or not page.get("endCursor"):
            break
        cursor = page["endCursor"]

    if cache_file:
        write_json(cache_file, prs)
    return prs

def fetch_main_commit_stats_graphql(repo_slug: str, default_branch: str, cache_dir: pathlib.Path | None = None) -> dict[str, dict[str, Any]]:
    """Fetches GitHub author/committer login + additions/deletions for ALL reachable commits on default_branch."""
    cache_file = (cache_dir / "graphql_v2" / f"{repo_slug.replace('/', '__')}.history.json") if cache_dir else None
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    stats: dict[str, dict[str, Any]] = {}
    cursor: str | None = None
    qualified = f"refs/heads/{default_branch}"
    while True:
        args = [
            "api", "graphql",
            "-F", f"owner={ORG}",
            "-F", f"name={repo_slug}",
            "-F", f"branch={qualified}",
            "-f", f"query={HISTORY_GRAPHQL_QUERY}",
        ]
        if cursor:
            args.extend(["-F", f"cursor={cursor}"])
        data = _run_gh_json(args, retries=4)
        hist = (((((data or {}).get("data") or {}).get("repository") or {}).get("ref") or {}).get("target") or {}).get("history") or {}
        for node in hist.get("nodes") or []:
            if not isinstance(node, dict) or not node.get("oid"):
                continue
            auth = node.get("author") or {}
            comm = node.get("committer") or {}
            login = ((auth.get("user") or {}).get("login") or "").strip()
            comm_login = ((comm.get("user") or {}).get("login") or "").strip()
            stats[node["oid"]] = {
                "oid": node["oid"],
                "additions": int(node.get("additions") or 0),
                "deletions": int(node.get("deletions") or 0),
                "changed_files": int(node.get("changedFilesIfAvailable") or 0),
                "login": login,
                "author_name": str(auth.get("name") or "").strip(),
                "author_email": str(auth.get("email") or "").strip(),
                "committer_login": comm_login,
                "committer_name": str(comm.get("name") or "").strip(),
                "committer_email": str(comm.get("email") or "").strip(),
            }
        page = hist.get("pageInfo") or {}
        if not page.get("hasNextPage") or not page.get("endCursor"):
            break
        cursor = page["endCursor"]

    if cache_file:
        write_json(cache_file, stats)
    return stats

def fetch_repo_contributors_rest(repo_slug: str, cache_dir: pathlib.Path | None = None) -> list[dict[str, Any]]:
    """Fetches GitHub `GET /repos/{org}/{repo}/contributors?anon=1` (paginated & cached)."""
    cache_file = (cache_dir / "rest_v2" / f"{repo_slug.replace('/', '__')}.contributors.json") if cache_dir else None
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    rows: list[dict[str, Any]] = []
    try:
        pages = _run_gh_json(
            ["api", "--paginate", "--slurp", f"repos/{ORG}/{repo_slug}/contributors?anon=1&per_page=100"],
            retries=3,
        )
        if isinstance(pages, list):
            for pg in pages:
                if isinstance(pg, list):
                    rows.extend([it for it in pg if isinstance(it, dict)])
                elif isinstance(pg, dict):
                    rows.append(pg)
    except Exception:
        pass

    if cache_file:
        write_json(cache_file, rows)
    return rows

def fetch_pr_extra_commits_rest(
    repo_slug: str,
    pr_number: int,
    cache_dir: pathlib.Path | None = None,
) -> list[dict[str, Any]]:
    """Paginated REST fallback (`--slurp`) for PRs with >50 commits."""
    cache_file = (
        cache_dir / "rest_v2" / f"{repo_slug.replace('/', '__')}.pr{pr_number}.commits.json"
        if cache_dir
        else None
    )
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    rows: list[dict[str, Any]] = []
    try:
        pages = _run_gh_json(
            ["api", "--paginate", "--slurp", f"repos/{ORG}/{repo_slug}/pulls/{pr_number}/commits?per_page=100"],
            retries=3,
        )
        if isinstance(pages, list):
            for pg in pages:
                if isinstance(pg, list):
                    rows.extend([it for it in pg if isinstance(it, dict)])
                elif isinstance(pg, dict):
                    rows.append(pg)
    except Exception:
        pass

    if cache_file:
        write_json(cache_file, rows)
    return rows

def hydrate_pr_commits(
    pr: dict[str, Any],
    repo_slug: str,
    commit_stats: dict[str, dict[str, Any]],
    files_by_sha: dict[str, list[str]],
    cache_dir: pathlib.Path | None = None,
    extra_commits_fetcher: Any = None,
) -> list[dict[str, Any]]:
    """
    Collects ALL commits belonging to a PR, paginating via REST (`--slurp`) when GraphQL
    `commits(first: 50)` has `hasNextPage=True`, and hydrating `additions`/`deletions`/
    `changedFilesIfAvailable` + `author`/`committer` from `commit_stats` so >50-commit
    multi-author PRs (e.g. `world-3d-client` PR #1) never starve trailing commits.
    """
    num = int(pr["number"])
    commits_conn = pr.get("commits") or {}
    commit_objs: list[dict[str, Any]] = []
    seen_oids: set[str] = set()
    for cn in commits_conn.get("nodes") or []:
        c = (cn or {}).get("commit")
        if isinstance(c, dict) and c.get("oid") and c["oid"] not in seen_oids:
            seen_oids.add(c["oid"])
            commit_objs.append(c)

    if (commits_conn.get("pageInfo") or {}).get("hasNextPage"):
        fetcher = extra_commits_fetcher or (lambda r, n: fetch_pr_extra_commits_rest(r, n, cache_dir=cache_dir))
        for rc in fetcher(repo_slug, num):
            oid = rc.get("sha")
            if not oid or oid in seen_oids:
                continue
            seen_oids.add(oid)
            cm = rc.get("commit") or {}
            msg_lines = str(cm.get("message") or "").splitlines()
            st = commit_stats.get(oid) or {}
            c_auth_login = ((rc.get("author") or {}).get("login") or st.get("login") or "").strip()
            c_comm_login = ((rc.get("committer") or {}).get("login") or st.get("committer_login") or "").strip()
            commit_objs.append({
                "oid": oid,
                "messageHeadline": msg_lines[0] if msg_lines else "",
                "messageBody": "\n".join(msg_lines[1:]) if len(msg_lines) > 1 else "",
                "additions": int(st.get("additions") or 0),
                "deletions": int(st.get("deletions") or 0),
                "changedFilesIfAvailable": int(st.get("changed_files") or len(files_by_sha.get(oid, []))),
                "authoredDate": (cm.get("author") or {}).get("date", ""),
                "parents": {"totalCount": len(rc.get("parents") or [])},
                "author": {
                    "name": (cm.get("author") or {}).get("name") or st.get("author_name") or "",
                    "email": (cm.get("author") or {}).get("email") or st.get("author_email") or "",
                    "user": {"login": c_auth_login},
                },
                "committer": {
                    "name": (cm.get("committer") or {}).get("name") or st.get("committer_name") or "",
                    "email": (cm.get("committer") or {}).get("email") or st.get("committer_email") or "",
                    "user": {"login": c_comm_login},
                },
            })
    return commit_objs

def classify_landed_prs(
    all_merged_prs: list[dict[str, Any]],
    default_branch: str,
    reachable_shas: set[str],
    pr_ref_shas: dict[int, list[str]],
    live_pr_set: set[int],
    repo_slug: str,
    commit_stats: dict[str, dict[str, Any]],
    files_by_sha: dict[str, list[str]],
    cache_dir: pathlib.Path | None = None,
    main_patch_ids: dict[str, str] | None = None,
    pr_patch_ids: dict[int, str] | None = None,
    extra_commits_fetcher: Any = None,
) -> dict[str, Any]:
    """
    Deterministically classifies which merged PRs actually landed on `origin/main` across:
      1. Direct ancestry (`merge_commit_sha` in full `git rev-list origin/main` — covers BOTH
         direct `feature -> main` AND GitFlow `feature -> dev/develop/release/* -> main` merges).
      2. History-rewritten SHA match (`Merge pull request #N` / `(#N)` in `origin/main`, e.g.
         after `git filter-repo` secret purge on `sso-core`).
      3. Squash-promoted umbrella containment (`feature -> dev` PR's `merge_commit_sha` or
         unique head commit SHA appears inside a landed `dev/develop/staging -> main` umbrella PR).
      4. Stable `git patch-id` fallback match (`pr_patch_ids[num] in main_patch_ids`).

    Excludes:
      - Unmerged `staging`/`dev` PRs whose commits have NOT landed on `origin/main`.
      - Reverse merge-back PRs (`main -> dev/develop/staging/feature`).
      - Non-main PRs promoted EXCLUSIVELY by an already live-credited umbrella PR in `live_pr_set`.

    Also records `promoting_umbrella_mergers[child_pr_num]` so distinct human release arbiters
    who promoted `dev -> main` receive `+20%` supervisor integration credit on underlying PRs.
    """
    landed_prs: dict[int, dict[str, Any]] = {}
    landing_mode: dict[int, str] = {}
    commits_cache: dict[int, list[dict[str, Any]]] = {}
    reverse_sync_excluded: list[int] = []
    unmerged_non_main_excluded: list[int] = []
    live_umbrella_covered: list[int] = []
    promoting_umbrella_mergers: dict[int, list[str]] = defaultdict(list)

    def _get_commits(pr_obj: dict[str, Any]) -> list[dict[str, Any]]:
        n = int(pr_obj["number"])
        if n not in commits_cache:
            commits_cache[n] = hydrate_pr_commits(
                pr_obj,
                repo_slug,
                commit_stats,
                files_by_sha,
                cache_dir=cache_dir,
                extra_commits_fetcher=extra_commits_fetcher,
            )
        return commits_cache[n]

    # Phase A: Direct full-ancestry (`reachable_shas`) and history-rewritten PR reference matches
    unresolved_non_main: list[dict[str, Any]] = []
    for pr in all_merged_prs:
        num = int(pr["number"])
        if is_reverse_sync_pr(pr, default_branch):
            reverse_sync_excluded.append(num)
            continue
        m_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        base_ref = str(pr.get("baseRefName") or "").strip()

        if m_oid and m_oid in reachable_shas:
            landed_prs[num] = pr
            landing_mode[num] = "DIRECT_ANCESTRY" if base_ref == default_branch else "GITFLOW_ANCESTRY"
        elif num in pr_ref_shas:
            landed_prs[num] = pr
            landing_mode[num] = "REWRITTEN_SHA_REF" if base_ref == default_branch else "GITFLOW_REWRITTEN_REF"
        elif base_ref != default_branch:
            unresolved_non_main.append(pr)

    # Map commit SHAs inside ALL landed main-targeting PRs (sorted chronologically) -> list of umbrella PRs
    landed_main_prs = sorted(
        [p for p in landed_prs.values() if str(p.get("baseRefName") or "").strip() == default_branch],
        key=lambda p: (str(p.get("mergedAt") or ""), int(p.get("number") or 0)),
    )
    sha_to_landed_umbrellas: dict[str, list[dict[str, Any]]] = defaultdict(list)
    # Hydrate landed main-targeting PRs when there are non-main PRs (either directly landed or unresolved)
    has_non_main_prs = bool(unresolved_non_main) or any(
        str(p.get("baseRefName") or "").strip() != default_branch for p in landed_prs.values()
    )
    if has_non_main_prs:
        for u in landed_main_prs:
            u_head = str(u.get("headRefName") or "").strip()
            # Always hydrate umbrella-like PRs (dev/develop/staging/release/*) or any PR with commits
            if is_umbrella_head_branch(u_head) or ((u.get("commits") or {}).get("totalCount") or 0) <= 50:
                u_commits = _get_commits(u)
            else:
                u_commits = [
                    (cn or {}).get("commit")
                    for cn in ((u.get("commits") or {}).get("nodes") or [])
                    if isinstance((cn or {}).get("commit"), dict) and ((cn or {}).get("commit") or {}).get("oid")
                ]
            for c in u_commits:
                oid = c.get("oid")
                if oid:
                    sha_to_landed_umbrellas[oid].append(u)

    # Record promoting umbrella release mergers for Phase-A GitFlow PRs too
    for num, pr in list(landed_prs.items()):
        if str(pr.get("baseRefName") or "").strip() == default_branch:
            continue
        m_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        umbs = sha_to_landed_umbrellas.get(m_oid, [])
        if umbs:
            first_u = umbs[0]
            u_merger = ((first_u.get("mergedBy") or {}).get("login") or "").strip()
            if u_merger and not is_bot_actor(login=u_merger):
                promoting_umbrella_mergers[num].append(u_merger)

    # Phase B: Squash-promoted / patch-id matched non-main PRs
    for pr in sorted(unresolved_non_main, key=lambda p: (str(p.get("mergedAt") or ""), int(p.get("number") or 0))):
        num = int(pr["number"])
        m_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        matched_umbs: list[dict[str, Any]] = []
        mode: str | None = None

        if m_oid and m_oid in sha_to_landed_umbrellas:
            matched_umbs = sha_to_landed_umbrellas[m_oid]
            mode = "SQUASH_PROMOTED_UMBRELLA"
        else:
            # Check the PR's head-unique commit(s) (excluding commits already on main prior to PR merge)
            pr_commits = _get_commits(pr)
            if pr_commits:
                tail_c = pr_commits[-1]
                tail_oid = tail_c.get("oid") or ""
                if tail_oid and tail_oid not in reachable_shas and tail_oid in sha_to_landed_umbrellas:
                    matched_umbs = sha_to_landed_umbrellas[tail_oid]
                    mode = "SQUASH_PROMOTED_COMMIT"
                elif tail_oid and tail_oid in reachable_shas:
                    # Only count if tail commit was authored at/around PR lifecycle (not ancient main baseline)
                    pr_author_low = ((pr.get("author") or {}).get("login") or "").strip().lower()
                    tail_author_low = (((tail_c.get("author") or {}).get("user") or {}).get("login") or "").strip().lower()
                    if pr_author_low and tail_author_low == pr_author_low:
                        mode = "COMMIT_IN_MAIN_ANCESTRY"

        if not mode and main_patch_ids and pr_patch_ids:
            pid = pr_patch_ids.get(num)
            if pid and pid in main_patch_ids:
                mode = "PATCH_ID_MATCH"

        if not mode:
            unmerged_non_main_excluded.append(num)
            continue

        # If promoted EXCLUSIVELY by an already live-credited umbrella PR (e.g. web-nextjs PR #219 -> live PR #227),
        # exclude from historical catalog to guarantee ZERO double-counting against verified-completions.json.
        if matched_umbs:
            earliest_u = matched_umbs[0]
            if int(earliest_u["number"]) in live_pr_set:
                live_umbrella_covered.append(num)
                continue
            u_merger = ((earliest_u.get("mergedBy") or {}).get("login") or "").strip()
            if u_merger and not is_bot_actor(login=u_merger):
                promoting_umbrella_mergers[num].append(u_merger)

        landed_prs[num] = pr
        landing_mode[num] = mode

    # Deterministic chronological bottom-up processing order:
    # Sort strictly by mergedAt ascending, breaking ties with non-main (`feature -> dev`) PRs
    # before main-targeting umbrella PRs so:
    #   - Earlier main PRs (e.g. geo-maps #11) are credited BEFORE later feature->dev PRs (#14)
    #     that may carry an old copy of the earlier PR's commit in their branch history; AND
    #   - Every underlying `feature -> dev` PR ALWAYS precedes the umbrella `dev -> main` PR that promoted it.
    ordered_landed_prs = sorted(
        landed_prs.values(),
        key=lambda p: (
            str(p.get("mergedAt") or ""),
            0 if str(p.get("baseRefName") or "").strip() != default_branch else 1,
            int(p.get("number") or 0),
        ),
    )

    return {
        "ordered_prs": ordered_landed_prs,
        "pr_by_number": landed_prs,
        "landing_mode": landing_mode,
        "commits_cache": commits_cache,
        "promoting_umbrella_mergers": dict(promoting_umbrella_mergers),
        "reverse_sync_excluded": sorted(reverse_sync_excluded),
        "unmerged_non_main_excluded": sorted(unmerged_non_main_excluded),
        "live_umbrella_covered": sorted(live_umbrella_covered),
    }

def verify_rest_author_is_placeholder_bot(
    repo_slug: str,
    login: str,
    cache_dir: pathlib.Path | None = None,
) -> str | None:
    """
    Verifies whether a GitHub `/contributors` login with zero human commits in local git ancestry
    is an artifact of a bot-authored commit using a placeholder email (e.g., `GitHub Actions <your-email@example.com>`).
    Returns a descriptive exclusion reason if ALL sampled commits for `login` have bot author names/emails,
    otherwise returns None (meaning the contributor is a real human who must not be excluded).
    """
    cache_file = (
        cache_dir / "rest_v2" / f"{repo_slug.replace('/', '__')}.authorcheck.{login.lower()}.json"
        if cache_dir
        else None
    )
    commits: list[dict[str, Any]] | None = None
    if cache_file and cache_file.is_file():
        commits = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        try:
            data = _run_gh_json(
                ["api", f"repos/{ORG}/{repo_slug}/commits?author={login}&per_page=5"],
                retries=2,
            )
            if isinstance(data, list):
                commits = data
                if cache_file:
                    write_json(cache_file, commits)
        except Exception:
            commits = None

    if not commits:
        return None
    sample_desc = ""
    for item in commits:
        cm_auth = ((item or {}).get("commit") or {}).get("author") or {}
        cname = str(cm_auth.get("name") or "").strip()
        cemail = str(cm_auth.get("email") or "").strip()
        if not is_bot_actor(login=None, name=cname, email=cemail):
            return None
        if not sample_desc:
            sample_desc = f"{cname} <{cemail}>"
    return f"{login} (placeholder-email bot artifact: {sample_desc})"

def audit_single_repository(
    repo_entry: dict[str, Any],
    credited_prs: dict[str, set[int]],
    login_to_cid: dict[str, str],
    faulty_prs: dict[tuple[str, int], list[str]],
    faulty_shas: dict[tuple[str, str], list[str]],
    cache_dir: pathlib.Path,
    live_authors_by_repo: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    repo_slug = str(repo_entry.get("name") or repo_entry.get("repo_slug") or "").strip()
    science_branch = str(repo_entry.get("science_branch") or "devops-cybersecurity").strip()
    repo_code = get_repo_code(repo_slug)
    repo_low = repo_slug.lower()
    live_pr_set = credited_prs.get(repo_low, set())
    live_repo_authors = (live_authors_by_repo or {}).get(repo_low, set())

    bare_path, default_branch = ensure_bare_main_clone(repo_slug, cache_dir)
    local_hist = parse_local_main_history(bare_path, default_branch)
    reachable_shas: set[str] = local_hist["reachable"]
    first_parent: list[dict[str, Any]] = local_hist["first_parent"]
    all_commits: list[dict[str, Any]] = local_hist["all_commits"]
    files_by_sha: dict[str, list[str]] = local_hist["files_by_sha"]
    pr_ref_shas: dict[int, list[str]] = local_hist["pr_ref_shas"]

    all_merged_prs = fetch_merged_prs_graphql(repo_slug, cache_dir=cache_dir)
    commit_stats = fetch_main_commit_stats_graphql(repo_slug, default_branch, cache_dir=cache_dir)
    contributors_rest = fetch_repo_contributors_rest(repo_slug, cache_dir=cache_dir)
    unambiguous_email_map, known_logins_by_low = build_unambiguous_email_map(
        commit_stats, all_merged_prs, contributors_rest=contributors_rest
    )

    # Classify ALL PRs that landed on `origin/main` (including GitFlow feature -> dev -> main,
    # squash-promotions, and history-rewritten SHA refs), excluding unmerged dev/staging & reverse syncs.
    cls = classify_landed_prs(
        all_merged_prs=all_merged_prs,
        default_branch=default_branch,
        reachable_shas=reachable_shas,
        pr_ref_shas=pr_ref_shas,
        live_pr_set=live_pr_set,
        repo_slug=repo_slug,
        commit_stats=commit_stats,
        files_by_sha=files_by_sha,
        cache_dir=cache_dir,
    )
    main_prs: list[dict[str, Any]] = cls["ordered_prs"]
    pr_by_number: dict[int, dict[str, Any]] = cls["pr_by_number"]
    landing_mode: dict[int, str] = cls["landing_mode"]
    commits_cache: dict[int, list[dict[str, Any]]] = cls["commits_cache"]
    promoting_umbrella_mergers: dict[int, list[str]] = cls["promoting_umbrella_mergers"]

    # Track all SHAs matched to PRs for revert scanning & Pass 3 deduplication
    pr_matched_shas: set[str] = set()
    for pr in main_prs:
        num = int(pr["number"])
        m_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        if m_oid:
            pr_matched_shas.add(m_oid)
        for ref_sha in pr_ref_shas.get(num, []):
            pr_matched_shas.add(ref_sha)

    # Pass 1: Detect reverts across landed PRs and ALL reachable commits on `origin/main`
    reverted_pr_numbers: dict[int, str] = {}
    reverted_commit_shas: dict[str, str] = {}
    revert_pr_numbers: set[int] = set()
    revert_commit_shas: set[str] = set()

    for pr in main_prs:
        num = int(pr["number"])
        if num in live_pr_set:
            continue
        commits_nodes = ((pr.get("commits") or {}).get("nodes") or [])
        body_concat = "\n".join(
            f"{((cn or {}).get('commit') or {}).get('messageHeadline', '')}\n{((cn or {}).get('commit') or {}).get('messageBody', '')}"
            for cn in commits_nodes
        )
        is_rev, rev_shas, rev_prs = detect_revert_target(pr.get("title") or "", body_concat)
        if is_rev:
            revert_pr_numbers.add(num)
            for rp in rev_prs:
                reverted_pr_numbers[rp] = f"PR #{num}"
            for rsha in rev_shas:
                reverted_commit_shas[rsha[:7]] = f"PR #{num}"

    for c in all_commits:
        if c["sha"] in pr_matched_shas:
            continue
        is_rev, rev_shas, rev_prs = detect_revert_target(c["subject"], c["body"])
        if is_rev:
            revert_commit_shas.add(c["sha"])
            for rp in rev_prs:
                reverted_pr_numbers[rp] = f"commit {c['sha'][:7]}"
            for rsha in rev_shas:
                reverted_commit_shas[rsha[:7]] = f"commit {c['sha'][:7]}"

    rest_commit_cache: dict[str, dict[str, Any]] = {}
    raw_work_units: list[dict[str, Any]] = []
    live_pr_supervisor_reviews: list[dict[str, Any]] = []
    credited_commit_shas: set[str] = set()
    credited_pr_numbers: set[int] = set()
    pure_umbrella_prs_deduplicated = 0
    partial_umbrella_prs_deduplicated = 0
    gitflow_prs_recovered = 0

    # Pass 2: Process every landed PR bottom-up (underlying feature->dev PRs FIRST, then main PRs)
    for pr in main_prs:
        num, base_ref, pr_author_login, merged_by_login, merge_oid, pr_title, pr_url, merged_at, l_mode, commit_objs, all_files, eff_files, eff_add, eff_del, eff_file_cnt = _extract_pr_metadata_and_file_stats(pr, default_branch, repo_slug, landing_mode, commits_cache, commit_stats, files_by_sha, cache_dir)

        if num in live_pr_set:
            _record_live_credited_pr(num, merge_oid, pr_ref_shas, commit_objs, credited_commit_shas, credited_pr_numbers, eff_add, eff_del, eff_file_cnt, pr_author_login, unambiguous_email_map, known_logins_by_low, pr, repo_slug, merged_by_login, faulty_prs, login_to_cid, repo_code, science_branch, pr_url, pr_title, merged_at, live_pr_supervisor_reviews)
            continue

        # Zero double-counting on umbrella promotion PRs:
        # Exclude any commit SHAs already credited to underlying `feature -> dev` PRs or earlier landed PRs.
        net_new_commits, already_credited_commits = deduplicate_umbrella_pr_commits(
            num, commit_objs, credited_commit_shas, credited_pr_numbers
        )
        is_umbrella_deduped = len(already_credited_commits) > 0
        active_commit_objs = net_new_commits if is_umbrella_deduped else commit_objs

        # Determine human contributors & multi-author weights from active_commit_objs
        commit_author_candidates: list[tuple[dict[str, Any], list[str]]] = []
        distinct_humans: set[str] = set()
        human_case_map: dict[str, str] = {}

        for c in active_commit_objs:
            headline = str(c.get("messageHeadline") or "").strip()
            body = str(c.get("messageBody") or "").strip()
            p_cnt = int(((c.get("parents") or {}).get("totalCount") or 1))
            if p_cnt >= 2 and (MERGE_BACK_RE.search(headline) or MERGE_PR_SUBJECT_RE.search(headline)):
                continue
            if is_automated_commit_message(headline):
                continue
            auth = c.get("author") or {}
            comm = c.get("committer") or {}
            actors = resolve_commit_human_actors(
                (auth.get("user") or {}).get("login"),
                auth.get("name"),
                auth.get("email"),
                body,
                unambiguous_email_map,
                known_logins_by_low,
                committer_login=(comm.get("user") or {}).get("login"),
                committer_name=comm.get("name"),
                committer_email=comm.get("email"),
            )
            if not actors:
                continue
            for a in actors:
                distinct_humans.add(a.lower())
                human_case_map.setdefault(a.lower(), a)
            commit_author_candidates.append((c, actors))

        # If this umbrella PR had 100% of its human commits already credited in underlying `feature -> dev` PRs:
        # skip duplicate authoring XP completely (release merger already gets +20% integration credit on the underlying PRs).
        if is_umbrella_deduped and not commit_author_candidates:
            pure_umbrella_prs_deduplicated += 1
            if merge_oid:
                credited_commit_shas.add(merge_oid)
            for ref_sha in pr_ref_shas.get(num, []):
                credited_commit_shas.add(ref_sha)
                if l_mode in ("REWRITTEN_SHA_REF", "GITFLOW_REWRITTEN_REF"):
                    ref_meta = local_hist["meta_by_sha"].get(ref_sha) or {}
                    if len(ref_meta.get("parents") or []) >= 2:
                        credited_commit_shas.update(get_merge_commit_branch_shas(bare_path, ref_sha))
            credited_pr_numbers.add(num)
            continue

        # If partially deduplicated umbrella PR, recompute LOC & file counts strictly from net-new human commits
        if is_umbrella_deduped and commit_author_candidates:
            partial_umbrella_prs_deduplicated += 1
            nn_files_all: list[str] = []
            nn_eff_add = 0
            nn_eff_del = 0
            for c, _ in commit_author_candidates:
                oid = c["oid"]
                c_files = files_by_sha.get(oid, [])
                nn_files_all.extend(c_files)
                c_add = int(c.get("additions") or (commit_stats.get(oid) or {}).get("additions") or 0)
                c_del = int(c.get("deletions") or (commit_stats.get(oid) or {}).get("deletions") or 0)
                eff_cf = [f for f in c_files if not is_ignored_path(f)]
                ratio = (len(eff_cf) / max(len(c_files), 1)) if c_files else 1.0
                nn_eff_add += int(round(c_add * ratio))
                nn_eff_del += int(round(c_del * ratio))
            nn_files_uniq = list(dict.fromkeys(nn_files_all))
            nn_eff_files = [f for f in nn_files_uniq if not is_ignored_path(f)]
            if nn_files_uniq:
                all_files = nn_files_uniq
                eff_files = nn_eff_files
                eff_file_cnt = len(nn_eff_files)
            else:
                eff_file_cnt = max(1, sum(int(c.get("changedFilesIfAvailable") or 0) for c, _ in commit_author_candidates))
            eff_add = nn_eff_add
            eff_del = nn_eff_del

        # Fallback to PR author if non-umbrella PR had no non-merge human commit (e.g. squash-merged with empty commit list)
        if not distinct_humans:
            pr_actor = resolve_author_login(pr_author_login, None, None, unambiguous_email_map, known_logins_by_low)
            if not pr_actor:
                # Pure bot PR -> exclude completely
                if merge_oid:
                    credited_commit_shas.add(merge_oid)
                for ref_sha in pr_ref_shas.get(num, []):
                    credited_commit_shas.add(ref_sha)
                credited_pr_numbers.add(num)
                continue
            distinct_humans.add(pr_actor.lower())
            human_case_map[pr_actor.lower()] = pr_actor

        # Compute exact per-contributor weights (all commits already hydrated from GraphQL + commit_stats!)
        contributors_list, tier, base_xp, delivery_type, mult, pool_xp, mass_fmt, is_reverted, reverted_by = _score_pr_contributors(distinct_humans, commit_author_candidates, commit_stats, files_by_sha, rest_commit_cache, repo_slug, eff_add, eff_del, eff_file_cnt, num, revert_pr_numbers, reverted_pr_numbers, merge_oid, reverted_commit_shas, active_commit_objs, pr_title, all_files, human_case_map, login_to_cid)
        gitflow_prs_recovered = _finalize_merged_pr_unit(contributors_list, pr_author_login, pr, promoting_umbrella_mergers, num, merged_by_login, repo_slug, base_xp, faulty_prs, login_to_cid, is_reverted, merge_oid, credited_commit_shas, pr_ref_shas, l_mode, local_hist, bare_path, active_commit_objs, credited_pr_numbers, base_ref, default_branch, gitflow_prs_recovered, repo_low, pr_title, eff_files, all_files, science_branch, delivery_type, raw_work_units, merged_at, repo_code, pr_url, is_umbrella_deduped, eff_add, eff_del, eff_file_cnt, tier, mult, pool_xp, mass_fmt, reverted_by)

    dp_groups, non_first_parent_direct_commits_recovered = _collect_direct_push_groups(all_commits, credited_commit_shas, commit_stats, unambiguous_email_map, known_logins_by_low, revert_commit_shas, reverted_commit_shas)
    _append_direct_push_work_units(dp_groups, raw_work_units, repo_slug, repo_code, repo_low, science_branch, login_to_cid, faulty_shas)
    return _emit_tasks_and_build_repo_result(raw_work_units, repo_code, repo_slug, default_branch, science_branch, live_pr_supervisor_reviews, contributors_rest, all_commits, commit_stats, unambiguous_email_map, known_logins_by_low, live_repo_authors, cache_dir, lambda r, l: verify_rest_author_is_placeholder_bot(r, l, cache_dir=cache_dir), reachable_shas, first_parent, main_prs, gitflow_prs_recovered, pure_umbrella_prs_deduplicated, partial_umbrella_prs_deduplicated, non_first_parent_direct_commits_recovered, cls, live_pr_set)

def run_audit(
    repo_filter: str | None = None,
    all_active_repos: bool = False,
    cache_dir: pathlib.Path = DEFAULT_CACHE_DIR,
    write_ledgers: bool = False,
    max_workers: int = 6,
    pilot_report_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    registry = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
    completions = json.loads((ROOT / "ledger/verified-completions.json").read_text(encoding="utf-8"))
    accountability_path = ROOT / "ledger/accountability-log.json"
    accountability = json.loads(accountability_path.read_text(encoding="utf-8")) if accountability_path.exists() else {"records": []}

    credited_prs, login_to_cid = extract_live_credited_prs(completions)
    live_authors_by_repo: dict[str, set[str]] = defaultdict(set)
    for c in (completions or {}).get("completions", []):
        r = re.sub(r"^WORLD-OF-METARANG/", "", str(c.get("target_repo") or ""), flags=re.I).strip().lower()
        gh = str(c.get("github") or "").strip().lstrip("@")
        if r and gh:
            live_authors_by_repo[r].add(gh)
    faulty_prs, faulty_shas = extract_faulty_prs_from_accountability(accountability)

    all_repos = registry.get("repositories", [])
    if repo_filter:
        clean_target = repo_filter.replace(f"{ORG}/", "").strip().lower()
        target_repos = [r for r in all_repos if str(r.get("name") or "").strip().lower() == clean_target]
        if not target_repos:
            raise SystemExit(f"Repository '{repo_filter}' not found in schema/repo-registry.json")
    elif all_active_repos:
        target_repos = [r for r in all_repos if str(r.get("migration_status") or "active").lower() != "archived"]
    else:
        raise SystemExit("Specify either --repo <slug> or --all-active-repos")

    # Verify unique repo codes
    codes_seen: dict[str, str] = {}
    for r in target_repos:
        slug = r["name"]
        code = get_repo_code(slug)
        if code in codes_seen:
            raise RuntimeError(f"Duplicate repo code {code} for {slug} and {codes_seen[code]}")
        codes_seen[code] = slug

    results_by_repo: dict[str, dict[str, Any]] = {}
    if len(target_repos) == 1 or max_workers <= 1:
        for r in target_repos:
            slug = r["name"]
            print(f"[AUDIT] Auditing {ORG}/{slug} (full origin/main ancestry)...", flush=True)
            results_by_repo[slug] = audit_single_repository(
                r, credited_prs, login_to_cid, faulty_prs, faulty_shas, cache_dir, live_authors_by_repo=live_authors_by_repo
            )
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {
                pool.submit(
                    audit_single_repository,
                    r,
                    credited_prs,
                    login_to_cid,
                    faulty_prs,
                    faulty_shas,
                    cache_dir,
                    live_authors_by_repo,
                ): r["name"]
                for r in target_repos
            }
            for fut in concurrent.futures.as_completed(futs):
                slug = futs[fut]
                res = fut.result()
                results_by_repo[slug] = res
                s = res["summary"]
                rec = s["contributor_reconciliation"]
                print(
                    f"[AUDIT] {slug}: {s['historical_tasks_count']} HT-* "
                    f"(PR={s['merged_pr_tasks']}, GF={s['gitflow_prs_recovered']}, UmbDedup={s['pure_umbrella_prs_deduplicated']}/{s['partial_umbrella_prs_deduplicated']}, "
                    f"DP={s['direct_push_tasks']}, NFP_DP={s['non_first_parent_direct_commits_recovered']}, "
                    f"Sup+20%={s['supervisor_reviews_awarded']}, Reconcile={rec['status']} {rec['credited_human_count']}h/{len(rec['missing_human_contributors'])}miss)",
                    flush=True,
                )

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    all_tasks: list[dict[str, Any]] = []
    all_deliveries: list[dict[str, Any]] = []
    all_sup_reviews: list[dict[str, Any]] = []
    repo_summaries: dict[str, Any] = {}

    for r in target_repos:
        slug = r["name"]
        res = results_by_repo[slug]
        repo_summaries[slug] = res["summary"]
        all_tasks.extend(res["tasks"])
        all_deliveries.extend(res["deliveries"])
        all_sup_reviews.extend(res["supervisor_reviews"])

    catalog_doc = {
        "schema_version": "1.1.0",
        "task_uid": "MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS",
        "generated_at": now_iso,
        "total_repositories_audited": len(target_repos),
        "total_historical_tasks": len(all_tasks),
        "policy": {
            "scope": "full origin/main commit ancestry (`git rev-list origin/main`, including GitFlow feature->dev->main PRs landed via ancestry/squash-promotion/rewritten-SHA; unmerged staging/dev and reverse main->dev sync PRs excluded)",
            "umbrella_deduplication": "underlying feature->dev PRs credited 100% to specialist authors; already-credited commit SHAs excluded from umbrella PR authoring LOC; distinct release merger receives +20% supervisor integration credit + net-new direct commits",
            "tiers_base_xp": {k: int(v) for k, v in TIERS_BASE_XP.items()},
            "merged_pr_multiplier": 1.0,
            "direct_push_multiplier": 0.5,
            "supervisor_arbiter_bonus_pct": 20.0,
            "mass_format_tier_cap": "L1 (150 XP base)",
            "revert_policy": "REVERTED_NET_ZERO (0 XP)",
            "identity_policy": "1 Account = 1 Independent Profile (no account merging; git-<handle> fallback; bots excluded)",
            "evolution_anchor_format": "Evolves-From: HT-<REPO_CODE>-<NNNN>",
        },
        "repositories_summary": repo_summaries,
        "tasks": all_tasks,
    }

    inv_errors = validate_catalog_invariants(catalog_doc)
    if inv_errors:
        raise RuntimeError("Historical catalog invariant failures:\n" + "\n".join(inv_errors[:25]))

    excluded_prs_map = {k: sorted(v) for k, v in sorted(credited_prs.items()) if v}
    deliveries_doc = {
        "schema_version": "3.1.0",
        "task_uid": "MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS",
        "pilot_task_uid": "MR-RESUME-PILOT-01",
        "updated_at": now_iso,
        "total_repositories_indexed": len(target_repos),
        "repositories_indexed": [r["name"] for r in target_repos],
        "scoring_policy": {
            "tiers_base_xp": {k: int(v) for k, v in TIERS_BASE_XP.items()},
            "merged_pr_multiplier": 1.0,
            "direct_push_multiplier": 0.5,
            "supervisor_arbiter_bonus_pct": 20.0,
            "mass_format_tier_cap": "L1",
            "revert_policy": "REVERTED_NET_ZERO",
            "umbrella_pr_deduplication": True,
            "full_main_ancestry_recovery": True,
            "deduplication_source": "ledger/verified-completions.json",
            "excluded_bot_logins": sorted(BOT_LOGINS_EXACT),
            "excluded_already_credited_prs": excluded_prs_map,
        },
        "deliveries": all_deliveries,
    }

    supervisor_doc = {
        "schema_version": "1.1.0",
        "task_uid": "MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS",
        "updated_at": now_iso,
        "bonus_rate_pct": 20.0,
        "faulty_pr_policy": "0 XP positive bonus when PR introduced attributed fault in ledger/accountability-log.json (-33% Preview Miss applies)",
        "total_reviews_evaluated": len(all_sup_reviews),
        "total_awarded_count": sum(1 for r in all_sup_reviews if r["status"] == "AWARDED_DEFECT_FREE"),
        "total_denied_faulty_count": sum(1 for r in all_sup_reviews if r["status"] == "DENIED_FAULTY_PR"),
        "total_awarded_xp": round(sum(float(r["awarded_xp"]) for r in all_sup_reviews), 1),
        "reviews": all_sup_reviews,
    }

    if write_ledgers:
        write_json(ROOT / "ledger/historical-tasks-catalog.json", catalog_doc)
        write_json(ROOT / "ledger/historical-deliveries.json", deliveries_doc)
        write_json(ROOT / "ledger/supervisor-reviews.json", supervisor_doc)

    if pilot_report_path:
        write_json(pilot_report_path, {
            "catalog": catalog_doc,
            "deliveries_count": len(all_deliveries),
            "supervisor_reviews": supervisor_doc,
        })

    return {
        "catalog": catalog_doc,
        "deliveries": deliveries_doc,
        "supervisor_reviews": supervisor_doc,
    }

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deep origin/main historical auditor for WORLD-OF-METARANG (41 repos).")
    parser.add_argument("--repo", help="Audit a single repository slug (e.g., web-nextjs).")
    parser.add_argument("--all-active-repos", action="store_true", help="Audit all active repositories in schema/repo-registry.json.")
    parser.add_argument("--write", action="store_true", help="Write ledger/historical-tasks-catalog.json, ledger/historical-deliveries.json, and ledger/supervisor-reviews.json.")
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR), help="Scratch directory for read-only bare blobless clones.")
    parser.add_argument("--workers", type=int, default=6, help="Parallel worker threads for multi-repo audits.")
    parser.add_argument("--pilot-out", help="Optional path to dump single-repo pilot audit JSON.")
    args = parser.parse_args(argv)

    out = run_audit(
        repo_filter=args.repo,
        all_active_repos=args.all_active_repos,
        cache_dir=pathlib.Path(args.cache_dir),
        write_ledgers=args.write,
        max_workers=args.workers,
        pilot_report_path=pathlib.Path(args.pilot_out) if args.pilot_out else None,
    )
    print(json.dumps({
        "total_repositories_audited": out["catalog"]["total_repositories_audited"],
        "total_historical_tasks": out["catalog"]["total_historical_tasks"],
        "total_deliveries": len(out["deliveries"]["deliveries"]),
        "total_supervisor_reviews_awarded": out["supervisor_reviews"]["total_awarded_count"],
        "total_supervisor_reviews_denied_faulty": out["supervisor_reviews"]["total_denied_faulty_count"],
        "total_supervisor_xp": out["supervisor_reviews"]["total_awarded_xp"],
    }, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
