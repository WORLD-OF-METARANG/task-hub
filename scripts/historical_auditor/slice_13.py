"""Companion module slice_13 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from collections import defaultdict
import re
from historical_auditor.slice_03 import is_bot_actor, is_valid_citizen_id
def build_unambiguous_email_map(
    commit_stats: dict[str, dict[str, Any]],
    prs: list[dict[str, Any]],
    contributors_rest: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, str], dict[str, str]]:
    """
    Maps an email -> GitHub login ONLY if that exact email resolved to strictly ONE GitHub
    account across the repository (so two accounts sharing an email are never merged).
    Also returns `known_logins_by_low` for exact-login-match resolution.
    """
    email_logins: dict[str, set[str]] = defaultdict(set)
    login_case: dict[str, str] = {}

    def _rec(email: str | None, login: str | None, name: str | None = None) -> None:
        e = str(email or "").strip().lower()
        l = str(login or "").strip().lstrip("@")
        if l and not is_bot_actor(login=l, name=name, email=e):
            login_case.setdefault(l.lower(), l)
            if e:
                email_logins[e].add(l.lower())

    for st in commit_stats.values():
        _rec(st.get("author_email"), st.get("login"), st.get("author_name"))
        _rec(st.get("committer_email"), st.get("committer_login"), st.get("committer_name"))
    for pr in prs:
        _rec(None, ((pr.get("author") or {}).get("login") or ""))
        _rec(None, ((pr.get("mergedBy") or {}).get("login") or ""))
        for rv in ((pr.get("reviews") or {}).get("nodes") or []):
            _rec(None, (((rv or {}).get("author") or {}).get("login") or ""))
        for cn in ((pr.get("commits") or {}).get("nodes") or []):
            c = (cn or {}).get("commit") or {}
            a = c.get("author") or {}
            _rec(a.get("email"), (a.get("user") or {}).get("login"), a.get("name"))
            cm = c.get("committer") or {}
            _rec(cm.get("email"), (cm.get("user") or {}).get("login"), cm.get("name"))

    # Add human REST /contributors logins (excluding placeholder bot emails already checked in commit_stats)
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

    for row in contributors_rest or []:
        l = str(row.get("login") or "").strip().lstrip("@")
        if not l:
            continue
        if str(row.get("type") or "").lower() == "bot":
            continue
        if l.lower() in pure_placeholder_logins:
            continue
        _rec(None, l)

    email_map = {
        e: login_case[next(iter(logins))]
        for e, logins in email_logins.items()
        if len(logins) == 1
    }
    return email_map, login_case

def extract_live_credited_prs(completions_doc: dict[str, Any]) -> tuple[dict[str, set[int]], dict[str, str]]:
    credited: dict[str, set[int]] = defaultdict(set)
    login_to_cid: dict[str, str] = {}
    for c in (completions_doc or {}).get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = str(c.get("github") or "").strip().lstrip("@")
        if gh and is_valid_citizen_id(cid):
            login_to_cid[gh.lower()] = cid
        repo = re.sub(r"^WORLD-OF-METARANG/", "", str(c.get("target_repo") or ""), flags=re.I).strip().lower()
        m = re.search(r"/pull/(\d+)", str(c.get("pr_url") or ""), flags=re.I)
        if repo and m:
            credited[repo].add(int(m.group(1)))
    return credited, login_to_cid
