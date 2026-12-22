"""Batched GraphQL signal collector & privacy-safe Citizen-ID roster resolver (GOV-RCA-12)."""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import HUB_REPO, HUB_ROOT, ORG_NAME
from .github_client import graphql_request

REGISTRY_PATH = HUB_ROOT / "schema" / "repo-registry.json"
ROSTER_PATH = HUB_ROOT / "schema" / "citizen-roster.json"
CURSOR_PATH = HUB_ROOT / "ledger" / "rca-triage-cursor.json"

BOT_TITLE_PREFIX_RE = re.compile(
    r"^\s*\[(?:SEC|ARCH|MR|EP|GAP|PERF|DOC|IDEA)(?:-[A-Z0-9]+)*\]",
    re.IGNORECASE,
)
RCA_MARKER_RE = re.compile(r"<!--\s*METARANG-RCA-ID:([a-f0-9]{16,64})\s*-->", re.IGNORECASE)
BOT_LOGINS = frozenset({
    "github-actions", "github-actions[bot]", "dependabot", "dependabot[bot]",
    "world-of-metarang-governance-app", "world-of-metarang-governance-app[bot]",
    "metarang-governance[bot]", "cursoragent", "renovate[bot]",
})
PRIORITY_WEIGHTS = {
    "verified-inspector": 45,
    "chief-architect": 35,
    "org-lead": 28,
    "core-specialist": 20,
    "community": 10,
}


def compute_rca_id(org: str, repo: str, issue_number: int) -> str:
    """Return deterministic SHA-256 fingerprint for (org, repo, issue_number)."""
    return hashlib.sha256(f"{org}/{repo}#{int(issue_number)}".encode("utf-8")).hexdigest()[:16]


def load_active_repo_registry(registry_path: Path = REGISTRY_PATH) -> list[dict[str, Any]]:
    """Dynamically resolve all active repositories from schema/repo-registry.json."""
    repos = (json.loads(registry_path.read_text(encoding="utf-8")).get("repositories")) or []
    return [r for r in repos if isinstance(r, dict) and r.get("name")]


def load_citizen_roster(roster_path: Path = ROSTER_PATH) -> dict[str, dict[str, Any]]:
    """Load privacy-safe Citizen-ID roster indexed by lowercase github_login."""
    if not roster_path.is_file():
        return {}
    citizens = (json.loads(roster_path.read_text(encoding="utf-8")).get("citizens")) or []
    return {str(e["github_login"]).strip().lower(): dict(e) for e in citizens if e.get("github_login")}


def resolve_reporter_profile(login: str, roster: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Resolve reporter Citizen-ID, role, and triage priority weight."""
    entry = roster.get(str(login or "").strip().lower())
    if not entry:
        return {
            "github_login": login or "unknown",
            "citizen_id": None,
            "claim_status": "unverified",
            "role": "Community Reporter",
            "reporter_priority": "community",
            "priority_weight": PRIORITY_WEIGHTS["community"],
            "is_verified_inspector": False,
        }
    priority = str(entry.get("reporter_priority") or "core-specialist")
    return {
        "github_login": entry["github_login"],
        "citizen_id": entry["citizen_id"],
        "claim_status": entry["claim_status"],
        "role": entry["role"],
        "reporter_priority": priority,
        "priority_weight": PRIORITY_WEIGHTS.get(priority, 15),
        "is_verified_inspector": priority == "verified-inspector"
        or str(entry.get("citizen_id", "")).upper() == "HM-2000003",
    }


def verify_citizen_id_claim(
    login: str,
    claimed_citizen_id: str,
    roster: dict[str, dict[str, Any]],
) -> tuple[bool, str]:
    """Prevent Citizen-ID spoofing using case-folded comparison against locked roster entries."""
    norm_cid = str(claimed_citizen_id or "").strip().upper()
    norm_login = str(login or "").strip().lower()
    if not re.match(r"^HM-\d{4,10}$", norm_cid):
        return False, "INVALID_CITIZEN_ID_FORMAT"
    for entry_login, entry in roster.items():
        if str(entry.get("citizen_id") or "").upper() == norm_cid:
            if entry_login == norm_login:
                return True, "VERIFIED_ROSTER_MATCH"
            if entry.get("anti_spoof_locked", True):
                return False, f"SPOOF_BLOCKED_LOCKED_TO_{entry['github_login']}"
    return True, "UNLISTED_COMMUNITY_CLAIM"


def is_bot_login(login: str) -> bool:
    low = str(login or "").strip().lower()
    return not low or low in BOT_LOGINS or low.endswith("[bot]")


def is_bot_dispatched_issue(issue: dict[str, Any]) -> bool:
    """Detect automated forensic/tracker issues subject to RCA-INV-05 bot shield."""
    labels = {str(l).lower() for l in (issue.get("labels") or [])}
    return bool(
        BOT_TITLE_PREFIX_RE.search(str(issue.get("title") or ""))
        or is_bot_login(str(issue.get("author") or ""))
        or "stage:dispatched" in labels
    )


def extract_existing_rca_markers(issue: dict[str, Any]) -> list[str]:
    return [
        m.group(1).lower()
        for c in (issue.get("comments") or [])
        for m in RCA_MARKER_RE.finditer(str(c.get("body") or ""))
    ]


def load_cursor(cursor_path: Path = CURSOR_PATH) -> dict[str, Any]:
    if cursor_path.is_file():
        return json.loads(cursor_path.read_text(encoding="utf-8"))
    return {"schema_version": "1.0.0", "last_run_utc": None, "repo_watermarks": {}}


def save_cursor(cursor: dict[str, Any], cursor_path: Path = CURSOR_PATH) -> None:
    cursor["last_run_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cursor_path.parent.mkdir(parents=True, exist_ok=True)
    cursor_path.write_text(json.dumps(cursor, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def _normalize_gql_issue(repo_name: str, node: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo": repo_name,
        "number": int(node["number"]),
        "database_id": int(node.get("databaseId") or 0),
        "title": str(node.get("title") or ""),
        "body": str(node.get("body") or ""),
        "state": str(node.get("state") or "OPEN").upper(),
        "url": str(node.get("url") or f"https://github.com/{ORG_NAME}/{repo_name}/issues/{node['number']}"),
        "author": str(((node.get("author") or {}).get("login")) or "ghost"),
        "created_at": str(node.get("createdAt") or ""),
        "updated_at": str(node.get("updatedAt") or ""),
        "labels": [str(lbl.get("name")) for lbl in (((node.get("labels") or {}).get("nodes")) or []) if lbl],
        "milestone": ((node.get("milestone") or {}).get("title")),
        "comments": [
            {
                "author": str(((c.get("author") or {}).get("login")) or "ghost"),
                "body": str(c.get("body") or ""),
                "created_at": str(c.get("createdAt") or ""),
                "url": str(c.get("url") or ""),
            }
            for c in (((node.get("comments") or {}).get("nodes")) or [])
            if isinstance(c, dict)
        ],
    }


def _repo_gql_fragment(alias: str, slug: str) -> str:
    fields = (
        "number databaseId title body state url createdAt updatedAt author { login } "
        "milestone { title } labels(first: 10) { nodes { name } } "
        "comments(last: 10) { nodes { author { login } body createdAt url } }"
    )
    return (
        f'{alias}: repository(owner: "{ORG_NAME}", name: "{slug}") {{\n'
        f'  openIssues: issues(states: OPEN, first: 30, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{ nodes {{ {fields} }} }}\n'
        f'  closedIssues: issues(states: CLOSED, first: 20, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{ nodes {{ {fields} }} }}\n'
        f'  archivedIssues: issues(states: CLOSED, labels: ["legacy:archived"], first: 20, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{ nodes {{ {fields} }} }}\n'
        f'}}'
    )


def collect_org_issue_signals(
    token: str | None = None,
    *,
    registry_path: Path = REGISTRY_PATH,
    roster_path: Path = ROSTER_PATH,
    cursor_path: Path = CURSOR_PATH,
    target_issue: str | None = None,
    batch_size: int = 10,
) -> dict[str, Any]:
    """Collect open & archived/closed issues via batched GraphQL (0 KV reads/writes)."""
    gh_token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    repos = load_active_repo_registry(registry_path)
    roster = load_citizen_roster(roster_path)
    cursor = load_cursor(cursor_path)

    target_repo, target_num = (None, None)
    if target_issue and "#" in target_issue:
        r_part, n_part = target_issue.strip().rsplit("#", 1)
        target_repo, target_num = r_part.split("/")[-1].strip(), int(n_part.strip())

    scan_repos = [r["name"] for r in repos if r["name"] != HUB_REPO]
    open_issues: list[dict[str, Any]] = []
    closed_by_key: dict[tuple[str, int], dict[str, Any]] = {}
    watermarks = cursor.setdefault("repo_watermarks", {})

    for idx in range(0, len(scan_repos), batch_size):
        chunk = scan_repos[idx : idx + batch_size]
        query = "query {\n" + "\n".join(_repo_gql_fragment(f"r{p}", s) for p, s in enumerate(chunk)) + "\n}"
        try:
            data = graphql_request(query, gh_token)
        except RuntimeError:
            continue
        for pos, slug in enumerate(chunk):
            repo_data = data.get(f"r{pos}") or {}
            latest_ts = watermarks.get(slug, "")
            for node in ((repo_data.get("openIssues") or {}).get("nodes")) or []:
                item = _normalize_gql_issue(slug, node)
                item["reporter_profile"] = resolve_reporter_profile(item["author"], roster)
                item["rca_id"] = compute_rca_id(ORG_NAME, slug, item["number"])
                item["existing_rca_markers"] = extract_existing_rca_markers(item)
                item["bot_dispatched"] = is_bot_dispatched_issue(item)
                latest_ts = max(latest_ts, item["updated_at"])
                if target_repo is None or (slug == target_repo and item["number"] == target_num):
                    open_issues.append(item)
            for bucket in ("closedIssues", "archivedIssues"):
                for node in ((repo_data.get(bucket) or {}).get("nodes")) or []:
                    closed_item = _normalize_gql_issue(slug, node)
                    closed_by_key[(slug, closed_item["number"])] = closed_item
            if latest_ts:
                watermarks[slug] = latest_ts

    return {
        "active_repos_count": len(repos),
        "open_issues": open_issues,
        "closed_issues": list(closed_by_key.values()),
        "roster": roster,
        "cursor": cursor,
    }
