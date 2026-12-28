"""Companion module slice_11 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from historical_auditor.slice_01 import ORG
from historical_auditor.slice_03 import is_bot_actor
from historical_auditor.slice_04 import normalize_git_handle
from historical_auditor.slice_08 import _run_gh_json
HISTORY_GRAPHQL_QUERY = """
query($owner: String!, $name: String!, $branch: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $branch) {
      target {
        ... on Commit {
          history(first: 100, after: $cursor) {
            pageInfo { hasNextPage endCursor }
            nodes {
              oid
              additions
              deletions
              changedFilesIfAvailable
              authoredDate
              committedDate
              messageHeadline
              author {
                name
                email
                user { login }
              }
              committer {
                name
                email
                user { login }
              }
            }
          }
        }
      }
    }
  }
}
"""

def fetch_commit_files_rest(repo_slug: str, sha: str, cache: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if sha in cache:
        return cache[sha]
    try:
        data = _run_gh_json(["api", f"repos/{ORG}/{repo_slug}/commits/{sha}"])
        if isinstance(data, dict):
            cache[sha] = data
            return data
    except Exception:
        pass
    return None

def resolve_author_login(
    gh_login: str | None,
    name: str | None,
    email: str | None,
    unambiguous_email_to_login: dict[str, str],
    known_logins_by_low: dict[str, str] | None = None,
) -> str | None:
    """
    Resolves a commit author to either a GitHub `@login` or deterministic `git-<handle>`.
    Returns None for bots. NEVER merges two distinct GitHub accounts.
    """
    clean_login = str(gh_login or "").strip().lstrip("@")
    if is_bot_actor(login=clean_login, name=name, email=email):
        return None
    if clean_login:
        return clean_login
    e_low = str(email or "").strip().lower()
    if e_low and e_low in unambiguous_email_to_login:
        mapped = unambiguous_email_to_login[e_low]
        if not is_bot_actor(login=mapped, name=name, email=email):
            return mapped
    if known_logins_by_low:
        # Exact case-insensitive match of email local-part (or git author name) to an existing
        # GitHub login seen in this repository (e.g. `abbasajorlou1371@gmail.com` -> `abbasajorlou1371`)
        if e_low and "@" in e_low:
            local = e_low.split("@", 1)[0]
            if "+" in local and e_low.endswith("users.noreply.github.com"):
                local = local.split("+", 1)[1]
            if local in known_logins_by_low:
                return known_logins_by_low[local]
        n_low = str(name or "").strip().lstrip("@").lower()
        if n_low in known_logins_by_low:
            return known_logins_by_low[n_low]
    return normalize_git_handle(name, email)
