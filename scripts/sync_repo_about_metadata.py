#!/usr/bin/env python3
"""Diff-only GitHub About (description, homepage, topics) synchronizer.

Reads target bilingual `about_description`, `homepage_url`, and `topics` dynamically from
`schema/repo-registry.json` (zero hardcoded repo counts or slug arrays per AE-HC-02) and
invokes PATCH/PUT only when live GitHub repository metadata differs.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

HUB_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = HUB_ROOT / "schema" / "repo-registry.json"


def load_active_repo_targets(registry_path: Path, filter_repos: set[str] | None = None) -> tuple[str, list[dict[str, Any]]]:
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    org = str(data.get("organization") or "WORLD-OF-METARANG").strip()
    targets: list[dict[str, Any]] = []
    for entry in data.get("repositories", []):
        if not isinstance(entry, dict):
            continue
        if str(entry.get("migration_status") or "active").lower() != "active":
            continue
        slug = str(entry.get("name") or "").strip()
        if not slug or (filter_repos and slug not in filter_repos):
            continue
        targets.append({
            "slug": slug,
            "description": str(entry.get("about_description") or entry.get("description") or "").strip(),
            "homepage": str(entry.get("homepage_url") or "").strip(),
            "topics": [str(t).strip().lower() for t in (entry.get("topics") or []) if str(t).strip()],
        })
    return org, targets


def compute_about_diff(current: dict[str, Any], target: dict[str, Any]) -> dict[str, Any]:
    cur_desc = str(current.get("description") or "").strip()
    cur_hp = str(current.get("homepage") or "").strip()
    cur_topics = sorted({str(t).strip().lower() for t in (current.get("topics") or []) if str(t).strip()})
    tgt_desc = str(target.get("description") or "").strip()
    tgt_hp = str(target.get("homepage") or "").strip()
    tgt_topics = sorted({str(t).strip().lower() for t in (target.get("topics") or []) if str(t).strip()})

    desc_diff = cur_desc != tgt_desc
    hp_diff = cur_hp != tgt_hp
    topics_diff = cur_topics != tgt_topics
    return {
        "needs_patch_repo": desc_diff or hp_diff,
        "needs_put_topics": topics_diff,
        "changed": desc_diff or hp_diff or topics_diff,
        "description_changed": desc_diff,
        "homepage_changed": hp_diff,
        "topics_changed": topics_diff,
        "patch_payload": {"description": tgt_desc, "homepage": tgt_hp},
        "topics_payload": {"names": tgt_topics},
    }


def _http_request(method: str, endpoint: str, token: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "MetaRang-About-Sync/1.0",
            **({"Content-Type": "application/json"} if body is not None else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def _gh_cli_request(method: str, endpoint: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    cmd = ["gh", "api", "-X", method, endpoint.lstrip("/"), "-H", "Accept: application/vnd.github+json"]
    stdin_text = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        stdin_text = json.dumps(payload)
    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, check=False, timeout=45)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"gh api failed ({proc.returncode})")
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def make_github_client(token: str = "") -> Callable[[str, str, dict[str, Any] | None], dict[str, Any]]:
    tok = (token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if tok:
        return lambda m, ep, pl=None: _http_request(m, ep, tok, pl)
    return _gh_cli_request


def sync_all_about(
    registry_path: Path = DEFAULT_REGISTRY,
    *,
    apply: bool = False,
    filter_repos: set[str] | None = None,
    api_call: Callable[[str, str, dict[str, Any] | None], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    org, targets = load_active_repo_targets(registry_path, filter_repos=filter_repos)
    client = api_call or make_github_client()
    results: list[dict[str, Any]] = []
    counts = {"total": len(targets), "in_sync": 0, "updated": 0, "planned": 0, "errors": 0}

    for tgt in targets:
        slug = tgt["slug"]
        try:
            current = client("GET", f"repos/{org}/{slug}", None)
            diff = compute_about_diff(current, tgt)
            status = "IN_SYNC"
            actions: list[str] = []
            if diff["changed"]:
                if diff["needs_patch_repo"]:
                    actions.append("PATCH_REPO")
                    if apply:
                        client("PATCH", f"repos/{org}/{slug}", diff["patch_payload"])
                if diff["needs_put_topics"]:
                    actions.append("PUT_TOPICS")
                    if apply:
                        client("PUT", f"repos/{org}/{slug}/topics", diff["topics_payload"])
                status = "UPDATED" if apply else "PLANNED"
                counts["updated" if apply else "planned"] += 1
            else:
                counts["in_sync"] += 1
            results.append({
                "repo": slug,
                "status": status,
                "actions": actions,
                "description_changed": diff["description_changed"],
                "homepage_changed": diff["homepage_changed"],
                "topics_changed": diff["topics_changed"],
            })
        except Exception as exc:
            counts["errors"] += 1
            results.append({"repo": slug, "status": "ERROR", "error": str(exc)})

    return {"ok": counts["errors"] == 0, "mode": "apply" if apply else "dry-run", "organization": org, **counts, "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Diff-only GitHub About synchronizer for WORLD-OF-METARANG.")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--repos", default="", help="Optional comma-separated repo slug filter")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Inspect diffs without mutating GitHub (default)")
    mode.add_argument("--apply", action="store_true", help="Apply diff-only PATCH/PUT updates to GitHub")
    parser.add_argument("--json", action="store_true", help="Emit full JSON summary")
    args = parser.parse_args(argv)

    filt = {s.strip() for s in args.repos.split(",") if s.strip()} or None
    summary = sync_all_about(Path(args.registry), apply=bool(args.apply), filter_repos=filt)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"[ABOUT-SYNC:{summary['mode'].upper()}] total={summary['total']} in_sync={summary['in_sync']} "
            f"updated={summary['updated']} planned={summary['planned']} errors={summary['errors']}"
        )
        for item in summary["results"]:
            if item["status"] != "IN_SYNC":
                detail = ",".join(item.get("actions", [])) or item.get("error", "")
                print(f"  - {item['repo']}: {item['status']} ({detail})")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
