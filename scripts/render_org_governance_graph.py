#!/usr/bin/env python3
"""Idempotent 7-Language README & GEMINI.md Governance Graph Renderer.

Injects/updates `<!-- METARANG-GOV-GRAPH:START --> ... <!-- METARANG-GOV-GRAPH:END -->`
across root `README.md`, existing localized 7-language READMEs (FA/EN/AR/RU/ZH/TR/JA),
and `GEMINI.md` without overwriting repository-specific documentation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from gov_graph.i18n_templates import render_gemini_gov_graph, render_readme_gov_graph  # noqa: E402
from gov_graph.loaders import infer_local_test_commands, load_governance_sources  # noqa: E402

START_MARKER = "<!-- METARANG-GOV-GRAPH:START -->"
END_MARKER = "<!-- METARANG-GOV-GRAPH:END -->"
BLOCK_RE = re.compile(
    re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
    flags=re.DOTALL,
)
LANG_FILE_RE = re.compile(r"README\.([a-z]{2})(?:-[A-Za-z0-9]+)?\.md$", flags=re.IGNORECASE)
RTL_LANGS = frozenset({"fa", "ar"})


def inject_bounded_block(existing_text: str, body_markdown: str, *, rtl: bool = False) -> str:
    norm = existing_text.replace("\r\n", "\n")
    wrapped = f"{START_MARKER}\n{body_markdown.strip()}\n{END_MARKER}"

    if BLOCK_RE.search(norm):
        updated = BLOCK_RE.sub(lambda _m: wrapped, norm, count=1)
        return updated if updated.endswith("\n") else updated + "\n"

    stripped = norm.rstrip()
    if rtl and stripped.endswith("</div>"):
        prefix = stripped[:-6].rstrip()
        return f"{prefix}\n\n---\n\n{wrapped}\n\n</div>\n"

    sep = "\n\n---\n\n" if stripped else ""
    return f"{stripped}{sep}{wrapped}\n"


def discover_repo_doc_targets(repo_dir: Path) -> list[tuple[Path, str]]:
    targets: list[tuple[Path, str]] = []
    seen: set[Path] = set()

    def add(fp: Path, kind: str) -> None:
        if fp.is_file() and fp not in seen:
            seen.add(fp)
            targets.append((fp, kind))

    add(repo_dir / "README.md", "en")
    add(repo_dir / "profile" / "README.md", "en")
    for pattern in ("docs/i18n/README.*.md", "docs/README.*.md", "README.*.md"):
        for fp in sorted(repo_dir.glob(pattern)):
            m = LANG_FILE_RE.search(fp.name)
            lang = m.group(1).lower() if m else "en"
            add(fp, lang)
    add(repo_dir / "GEMINI.md", "gemini")
    return targets


def build_repo_context(sources: dict[str, Any], org_root: Path, slug: str) -> dict[str, Any]:
    repo = sources["by_slug"][slug]
    repo_dir = org_root / slug
    return {
        "organization": sources["organization"],
        "constitution_version": sources["constitution_version"],
        "constitution_url": sources["constitution_url"],
        "control_plane_repos": sources["control_plane_repos"],
        "algo_registry_url": sources["algo_registry_url"],
        "sheet_tabs": sources["sheet_tabs"],
        "repo": repo,
        "upstream": sources["upstream_map"].get(slug, []),
        "downstream": sources["downstream_map"].get(slug, []),
        "algos": sources["algos_by_repo"].get(slug, []),
        "test_commands": infer_local_test_commands(repo_dir, str(repo.get("ci_profile") or "auto")),
    }


def render_org_governance_graphs(
    org_root: Path,
    *,
    apply: bool = False,
    filter_repos: set[str] | None = None,
) -> dict[str, Any]:
    sources = load_governance_sources(org_root)
    changed_files: list[str] = []
    checked_repos = 0
    per_repo: dict[str, list[str]] = {}

    for repo in sources["active_repos"]:
        slug = str(repo["name"]).strip()
        if filter_repos and slug not in filter_repos:
            continue
        repo_dir = org_root / slug
        if not repo_dir.is_dir():
            continue
        checked_repos += 1
        ctx = build_repo_context(sources, org_root, slug)
        repo_changes: list[str] = []

        for fp, kind in discover_repo_doc_targets(repo_dir):
            existing = fp.read_text(encoding="utf-8")
            body = render_gemini_gov_graph(ctx) if kind == "gemini" else render_readme_gov_graph(ctx, kind)
            updated = inject_bounded_block(existing, body, rtl=(kind in RTL_LANGS))
            if updated != existing:
                rel = f"{slug}/{fp.relative_to(repo_dir).as_posix()}"
                changed_files.append(rel)
                repo_changes.append(fp.relative_to(repo_dir).as_posix())
                if apply:
                    fp.write_bytes(updated.encode("utf-8"))
        if repo_changes:
            per_repo[slug] = repo_changes

    return {
        "ok": True,
        "mode": "apply" if apply else "check",
        "repos_checked": checked_repos,
        "repos_changed": len(per_repo),
        "files_changed": len(changed_files),
        "per_repo": per_repo,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render 7-language README & GEMINI.md Governance Graph blocks.")
    parser.add_argument("--org-root", default=str(SCRIPT_DIR.parents[1]))
    parser.add_argument("--repos", default="", help="Optional comma-separated repo slug filter")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Exit 1 if any file needs governance graph update")
    mode.add_argument("--apply", action="store_true", help="Write updated governance graph blocks to disk")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    filt = {s.strip() for s in args.repos.split(",") if s.strip()} or None
    report = render_org_governance_graphs(Path(args.org_root).resolve(), apply=bool(args.apply), filter_repos=filt)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"[GOV-GRAPH:{report['mode'].upper()}] repos_checked={report['repos_checked']} "
            f"repos_changed={report['repos_changed']} files_changed={report['files_changed']}"
        )
    if args.check and report["files_changed"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
