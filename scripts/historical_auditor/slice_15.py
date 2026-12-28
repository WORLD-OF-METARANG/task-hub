"""Companion module slice_15 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from historical_auditor.slice_03 import is_automated_commit_message, is_bot_actor
from historical_auditor.slice_11 import resolve_author_login
from historical_auditor.slice_12 import resolve_commit_human_actors
def reconcile_repo_contributors(
    repo_slug: str,
    contributors_rest: list[dict[str, Any]],
    all_commits: list[dict[str, Any]],
    commit_stats: dict[str, dict[str, Any]],
    unambiguous_email_map: dict[str, str],
    known_logins_by_low: dict[str, str],
    tasks: list[dict[str, Any]],
    supervisor_reviews: list[dict[str, Any]],
    live_repo_authors: set[str],
    placeholder_bot_verifier: Any = None,
) -> dict[str, Any]:
    """
    Cross-checks every non-bot human contributor from:
      - `GET /repos/WORLD-OF-METARANG/{repo}/contributors?anon=1`
      - Full `git rev-list origin/main` commit ancestry (author + Co-authored-by + committer)
    against the set of human contributors credited across tasks, supervisor reviews, and
    live verified completions for this repository.
    """
    # Identify GitHub accounts whose ONLY commits in this repo are bot-authored placeholder emails
    # (e.g., `GitHub Actions <your-email@example.com>` mapped by GitHub to an unrelated user).
    placeholder_bot_logins: set[str] = set()
    login_has_human_commit: set[str] = set()
    for st in commit_stats.values():
        l = str(st.get("login") or "").strip().lstrip("@").lower()
        if not l:
            continue
        if is_bot_actor(login=None, name=st.get("author_name"), email=st.get("author_email")):
            placeholder_bot_logins.add(l)
        else:
            login_has_human_commit.add(l)
    pure_placeholder_logins = placeholder_bot_logins - login_has_human_commit

    gh_human: dict[str, str] = {}
    bot_excluded: set[str] = set()

    for row in contributors_rest or []:
        rtype = str(row.get("type") or "").strip().lower()
        login = str(row.get("login") or "").strip().lstrip("@")
        if login:
            if rtype == "bot" or is_bot_actor(login=login):
                bot_excluded.add(f"{login} (bot)")
                continue
            if login.lower() in pure_placeholder_logins:
                bot_excluded.add(f"{login} (placeholder-email bot artifact: GitHub Actions <your-email@example.com>)")
                continue
            gh_human[login.lower()] = login
        else:
            aname = str(row.get("name") or "").strip()
            aemail = str(row.get("email") or "").strip()
            resolved = resolve_author_login(None, aname, aemail, unambiguous_email_map, known_logins_by_low)
            if not resolved:
                bot_excluded.add(f"anon:{aname}<{aemail}> (bot)")
                continue
            gh_human[resolved.lower()] = resolved

    git_human: dict[str, str] = {}
    for c in all_commits:
        if len(c["parents"]) >= 2:
            continue
        if is_automated_commit_message(c["subject"]):
            continue
        st = commit_stats.get(c["sha"]) or {}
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
        for a in actors:
            git_human[a.lower()] = a

    credited: dict[str, str] = {}
    for t in tasks:
        for ce in t.get("contributors") or []:
            g = str(ce.get("github") or "").strip()
            if g:
                credited[g.lower()] = g
    for sr in supervisor_reviews:
        rl = str(sr.get("reviewer_login") or "").strip()
        if rl:
            credited[rl.lower()] = rl
    for la in live_repo_authors:
        clean = str(la or "").strip().lstrip("@")
        if clean:
            credited[clean.lower()] = clean

    # If a REST /contributors login is absent from both `git_human` and `credited`, verify via REST
    # whether its commits are actually bot-authored placeholder emails (e.g. `GitHub Actions <your-email@example.com>`).
    if placeholder_bot_verifier is not None:
        for low in list(gh_human.keys()):
            if low not in credited and low not in git_human:
                reason = placeholder_bot_verifier(repo_slug, gh_human[low])
                if reason:
                    bot_excluded.add(reason)
                    del gh_human[low]

    expected_human = {**git_human, **gh_human}
    missing = sorted(expected_human[k] for k in expected_human if k not in credited)

    return {
        "repo_slug": repo_slug,
        "status": "COMPLETE" if not missing else "MISSING_CONTRIBUTORS",
        "github_contributors_human_count": len(gh_human),
        "git_ancestry_human_count": len(git_human),
        "credited_human_count": len(credited),
        "github_contributors_human": sorted(gh_human.values(), key=str.lower),
        "git_ancestry_human": sorted(git_human.values(), key=str.lower),
        "credited_human_contributors": sorted(credited.values(), key=str.lower),
        "bot_or_placeholder_excluded": sorted(bot_excluded, key=str.lower),
        "missing_human_contributors": missing,
    }
