#!/usr/bin/env python3
"""Idempotent Organization-Wide Backfill Script for Dispatched Forensic Issue Links.

Task-UID: MR-STAGE1-CROSSREPO-ARBITER-TH04-AND-DOSSIER-LINKS

Scans open dispatched forensic bug issues across WORLD-OF-METARANG (including
`repo-topology#13` / `SEC-RT-02`), replacing bare or mismatched
`audit-engine/catalog/.../FORENSIC_DOSSIER.md` strings with verified HTTP-200
clickable GitHub blob URLs from `audit-engine/catalog/dossier-url-index.json`,
and enriching `Forensic Anchor (file:line)` bullets with clickable `#L<start>-L<end>`
source permalinks.

Paced safely at 1.5s/edit with automatic 403/429 secondary rate-limit backoff.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import time
from typing import Any

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from dispatch_forensic_bug_issues import (  # noqa: E402
    AUDIT_ENGINE_BLOB_BASE,
    CANONICAL_DOSSIER_CATEGORY_BY_REPO,
    DOSSIER_URL_INDEX_PATH,
    format_source_anchor_links,
    load_canonical_dossier_index,
    resolve_clickable_dossier_url,
)

BARE_DOSSIER_RE = re.compile(
    r"(?<!https://github\.com/)(?<!blob/main/)`?(?:WORLD-OF-METARANG/)?audit-engine/catalog/([a-z0-9-]+)/([A-Za-z0-9._-]+)/FORENSIC_DOSSIER\.md`?"
)
FULL_DOSSIER_URL_RE = re.compile(
    r"https://github\.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/([a-z0-9-]+)/([A-Za-z0-9._-]+)/FORENSIC_DOSSIER\.md"
)
BARE_BULLET_FALLBACK_RE = re.compile(
    r"^(- \*\*Forensic Dossier:\*\*\s*)`?WORLD-OF-METARANG/audit-engine`?$",
    re.MULTILINE,
)
ANCHOR_LINE_RE = re.compile(
    r"^(- \*\*Forensic Anchor \(`file:line`\):\*\*\s*)`([^`]+)`\s*$",
    re.MULTILINE,
)


def rewrite_forensic_issue_body(body: str, repo_slug: str, dossier_url_map: dict[str, str] | None = None) -> tuple[str, bool]:
    """Deterministically upgrade bare/mismatched dossier paths and file:line anchors. Idempotent."""
    if not body:
        return body, False

    url_map = dossier_url_map or load_canonical_dossier_index()
    clean_repo = str(repo_slug or "").replace("WORLD-OF-METARANG/", "").strip()
    canonical_for_repo = url_map.get(clean_repo) or resolve_clickable_dossier_url(clean_repo)

    updated = str(body)

    # 1. Canonicalize existing full GitHub dossier URLs (fixes any mismatched catalog branch folder)
    def _fix_full(m: re.Match[str]) -> str:
        slug = m.group(2)
        return url_map.get(slug) or f"{AUDIT_ENGINE_BLOB_BASE}/catalog/{m.group(1)}/{slug}/FORENSIC_DOSSIER.md"

    updated = FULL_DOSSIER_URL_RE.sub(_fix_full, updated)

    # 2. Replace bare `WORLD-OF-METARANG/audit-engine/catalog/.../FORENSIC_DOSSIER.md` (with or without backticks)
    def _upgrade_bare(m: re.Match[str]) -> str:
        slug = m.group(2)
        return url_map.get(slug) or f"{AUDIT_ENGINE_BLOB_BASE}/catalog/{m.group(1)}/{slug}/FORENSIC_DOSSIER.md"

    updated = BARE_DOSSIER_RE.sub(_upgrade_bare, updated)

    # 3. Replace fallback bare `WORLD-OF-METARANG/audit-engine` bullet (e.g. web-nextjs items with empty dossier_ref)
    if canonical_for_repo:
        updated = BARE_BULLET_FALLBACK_RE.sub(rf"\1{canonical_for_repo}", updated)

    # 4. Enrich `- **Forensic Anchor (`file:line`):** \`file:line\`` with clickable GitHub source permalinks
    def _upgrade_anchor(m: re.Match[str]) -> str:
        prefix, raw_loc = m.group(1), m.group(2)
        enriched = format_source_anchor_links(clean_repo, raw_loc)
        return f"{prefix}{enriched}"

    updated = ANCHOR_LINE_RE.sub(_upgrade_anchor, updated)

    return updated, (updated != body)


def _gh_api_request(endpoint: str, method: str = "GET", payload: dict[str, Any] | None = None, max_retries: int = 5) -> Any:
    for attempt in range(1, max_retries + 1):
        cmd = ["gh", "api", "-X", method, endpoint, "-H", "Accept: application/vnd.github+json"]
        if payload is not None:
            cmd.extend(["--input", "-"])
            proc = subprocess.run(cmd, input=json.dumps(payload), text=True, capture_output=True)
        else:
            proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode == 0:
            return json.loads(proc.stdout) if proc.stdout.strip() else {}
        combined = f"{proc.stderr}\n{proc.stdout}".lower()
        if any(tok in combined for tok in ("rate limit", "secondary rate", "429", "403")) and attempt < max_retries:
            wait_s = 30 * attempt
            print(f"[RATE-LIMIT] {method} {endpoint} attempt {attempt}/{max_retries}; sleeping {wait_s}s...", file=sys.stderr, flush=True)
            time.sleep(wait_s)
            continue
        raise RuntimeError(f"gh api {method} {endpoint} failed: {proc.stderr.strip()[:300]}")


def list_open_forensic_issues(org: str = "WORLD-OF-METARANG", repos: list[str] | None = None) -> list[dict[str, Any]]:
    """Fetch open dispatched forensic issues across target repos (using state file or all 41 repos)."""
    target_repos = list(repos) if repos else sorted(CANONICAL_DOSSIER_CATEGORY_BY_REPO.keys())
    found: list[dict[str, Any]] = []
    for repo in target_repos:
        page = 1
        while True:
            items = _gh_api_request(f"repos/{org}/{repo}/issues?state=open&per_page=100&page={page}")
            if not isinstance(items, list) or not items:
                break
            for it in items:
                if it.get("pull_request"):
                    continue
                body = str(it.get("body") or "")
                if "Forensic Dossier" in body or "FORENSIC_DOSSIER.md" in body or "Forensic Anchor" in body:
                    found.append({
                        "repo": repo,
                        "number": int(it["number"]),
                        "title": str(it.get("title") or ""),
                        "url": str(it.get("html_url") or ""),
                        "body": body,
                    })
            if len(items) < 100:
                break
            page += 1
    return found


def run_backfill(
    execute: bool = False,
    pace_seconds: float = 1.5,
    repos: list[str] | None = None,
    org: str = "WORLD-OF-METARANG",
    index_path: pathlib.Path = DOSSIER_URL_INDEX_PATH,
) -> dict[str, Any]:
    url_map = load_canonical_dossier_index(index_path)
    issues = list_open_forensic_issues(org=org, repos=repos)
    patched = 0
    unchanged = 0
    failed = 0
    patched_items: list[dict[str, Any]] = []

    for it in issues:
        new_body, changed = rewrite_forensic_issue_body(it["body"], it["repo"], url_map)
        if not changed:
            unchanged += 1
            continue
        if not execute:
            patched += 1
            patched_items.append({"repo": it["repo"], "number": it["number"], "url": it["url"], "status": "WOULD_PATCH"})
            continue
        try:
            _gh_api_request(
                f"repos/{org}/{it['repo']}/issues/{it['number']}",
                method="PATCH",
                payload={"body": new_body},
            )
            patched += 1
            patched_items.append({"repo": it["repo"], "number": it["number"], "url": it["url"], "status": "PATCHED"})
            print(f"[PATCHED {patched}] {it['repo']}#{it['number']} -> {it['url']}", flush=True)
            if pace_seconds > 0:
                time.sleep(pace_seconds)
        except Exception as exc:
            failed += 1
            patched_items.append({"repo": it["repo"], "number": it["number"], "url": it["url"], "status": "FAILED", "error": str(exc)[:200]})
            print(f"[FAILED] {it['repo']}#{it['number']}: {exc}", file=sys.stderr, flush=True)

    return {
        "ok": failed == 0,
        "mode": "execute" if execute else "dry_run",
        "total_scanned": len(issues),
        "patched": patched,
        "unchanged": unchanged,
        "failed": failed,
        "items": patched_items,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Idempotently repair FORENSIC_DOSSIER.md and file:line links across open forensic issues.")
    parser.add_argument("--execute", action="store_true", help="Apply PATCH updates via GitHub API (default: dry-run).")
    parser.add_argument("--pace-seconds", type=float, default=1.5, help="Safe delay between issue PATCH calls (default: 1.5s).")
    parser.add_argument("--repos", nargs="*", default=None, help="Optional subset of repo slugs to process.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    args = parser.parse_args(argv)

    summary = run_backfill(execute=bool(args.execute), pace_seconds=args.pace_seconds, repos=args.repos)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"=== Forensic Issue Link Repair [{summary['mode'].upper()}] ===\n"
            f"Scanned: {summary['total_scanned']} | Patched: {summary['patched']} | Unchanged: {summary['unchanged']} | Failed: {summary['failed']}"
        )
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
