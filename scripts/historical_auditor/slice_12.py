"""Companion module slice_12 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_02 import CO_AUTHOR_RE
from historical_auditor.slice_11 import resolve_author_login
def resolve_commit_human_actors(
    gh_login: str | None,
    author_name: str | None,
    author_email: str | None,
    body: str | None,
    unambiguous_email_to_login: dict[str, str],
    known_logins_by_low: dict[str, str] | None = None,
    committer_login: str | None = None,
    committer_name: str | None = None,
    committer_email: str | None = None,
) -> list[str]:
    """
    Resolves all human actors for a commit:
    1. Primary git/GitHub author (if non-bot)
    2. All human `Co-authored-by:` trailers in the commit body
    3. Distinct human committer fallback ONLY when primary author is a bot and no human co-authors exist
       (excludes `GitHub <noreply@github.com>` / `web-flow`).
    """
    actors: list[str] = []
    seen_low: set[str] = set()

    primary = resolve_author_login(gh_login, author_name, author_email, unambiguous_email_to_login, known_logins_by_low)
    if primary:
        actors.append(primary)
        seen_low.add(primary.lower())

    for co_name, co_email in CO_AUTHOR_RE.findall(body or ""):
        co_actor = resolve_author_login(
            None, co_name.strip(), co_email.strip(), unambiguous_email_to_login, known_logins_by_low
        )
        if co_actor and co_actor.lower() not in seen_low:
            actors.append(co_actor)
            seen_low.add(co_actor.lower())

    if not actors and (committer_login or committer_email):
        comm_actor = resolve_author_login(
            committer_login, committer_name, committer_email, unambiguous_email_to_login, known_logins_by_low
        )
        if comm_actor and comm_actor.lower() not in seen_low:
            actors.append(comm_actor)
            seen_low.add(comm_actor.lower())

    return actors
