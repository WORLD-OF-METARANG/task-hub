#!/usr/bin/env python3
"""BOT-1001 Governance-Graph Investigator: assembles an evidence packet for a target repo (<= 140 LOC).

Sources (5 intelligence repos): executive-specs, repo-topology, code-graph, audit-engine, task-hub.
Reads local checkouts under --gov-root, or falls back to the GitHub contents API (read-only).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

ORG = "WORLD-OF-METARANG"
WANTED_RULES = ("GOV-STAGE-11", "GOV-DATA-14", "GOV-PRIV-13", "GOV-MODULAR-07", "GOV-AUTONOMY-15", "GOV-RCA-12")
METADATA_ROUTES = {"robots.ts": "/robots.txt", "sitemap.ts": "/sitemap.xml", "manifest.ts": "/manifest.webmanifest"}


class GovSource:
    """Reads a JSON/text file from a local checkout, else from the GitHub contents API."""

    def __init__(self, gov_root: str | None, token: str = "") -> None:
        self.root, self.token = (Path(gov_root) if gov_root else None), token

    def text(self, repo: str, rel: str) -> str | None:
        if self.root and (self.root / repo / rel).is_file():
            return (self.root / repo / rel).read_text(encoding="utf-8")
        if not self.token:
            return None
        req = urllib.request.Request(f"https://api.github.com/repos/{ORG}/{repo}/contents/{rel}",
                                     headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return base64.b64decode(json.loads(resp.read())["content"]).decode("utf-8")
        except Exception:  # noqa: BLE001 - missing source is reported, never fatal
            return None

    def json(self, repo: str, rel: str) -> Any:
        raw = self.text(repo, rel)
        return json.loads(raw) if raw else None

    def listdir(self, repo: str, rel: str) -> list[str]:
        base = (self.root / repo / rel) if self.root else None
        return sorted(p.name for p in base.iterdir()) if base and base.is_dir() else []


def served_route(path: str) -> str | None:
    """Maps a repo file to the public URL it serves (static public/* or App Router file)."""
    if path.startswith("public/"):
        return "/" + path[len("public/"):]
    m = re.match(r"^src/app/(.*)$", path)
    if not m:
        return None
    rest, name = m.group(1), Path(m.group(1)).name
    if name in METADATA_ROUTES:
        return METADATA_ROUTES[name]
    if re.match(r"^(route|page)\.(ts|tsx|js|jsx)$", name):
        return "/" + re.sub(r"\[[^\]]+\]", "*", str(Path(rest).parent)).strip(".")
    return None


def detect_collisions(paths: list[str]) -> list[dict[str, Any]]:
    by_route: dict[str, list[str]] = {}
    for p in paths:
        route = served_route(p)
        if route:
            by_route.setdefault(route, []).append(p)
    return [{"route": r, "files": sorted(fs), "kind": "STATIC_VS_DYNAMIC"}
            for r, fs in by_route.items() if any(f.startswith("public/") for f in fs) and any(f.startswith("src/app/") for f in fs)]


def repo_paths(target_root: str | None, topo: dict | None) -> list[str]:
    if target_root and Path(target_root).is_dir():
        root = Path(target_root)
        return sorted(str(p.relative_to(root)) for sub in ("public", "src/app") if (root / sub).is_dir() for p in (root / sub).rglob("*") if p.is_file())
    return list((topo or {}).get("sample_paths") or [])


def lockstep_edges(edges: dict | None, repo: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"upstream": [], "downstream": []}
    for e in (edges or {}).get("edges", []):
        if e.get("relation_type") not in {"runtime_api_or_contract", "consumes_contract", "consumes_sdk", "calls_api", "shares_schema"}:
            continue
        if e.get("source") == repo:
            out["downstream"].append(f"{e['target']}:{e['relation_type']}")
        elif e.get("target") == repo:
            out["upstream"].append(f"{e['source']}:{e['relation_type']}")
    return {k: sorted(set(v)) for k, v in out.items()}


def investigate(repo: str, src: GovSource, target_root: str | None = None) -> dict[str, Any]:
    const = src.json("executive-specs", "constitution/governance-constitution.json") or {}
    laws = [{"law_id": l["law_id"], "title": l.get("title_en"), "invariants": (l.get("invariants") or [])[:4]}
            for l in const.get("laws", []) if l.get("law_id") in WANTED_RULES]
    topo = src.json("repo-topology", f"topology/snapshots/{repo}.json")
    graph = src.json("code-graph", f"snapshots/repos/{repo}.symbols.json") or {}
    app_files = sorted({s["file"] for s in graph.get("symbols", []) if str(s.get("file", "")).startswith("src/app/")})
    tech = None
    for group in src.listdir("audit-engine", "catalog"):
        tech = tech or src.json("audit-engine", f"catalog/{group}/{repo}/technical-analysis.json")
    registry = next((r for r in (src.json("task-hub", "schema/repo-registry.json") or {}).get("repositories", []) if r.get("name") == repo), {})
    ledger = src.json("task-hub", "ledger/accountability-log.json") or {}
    regress = [r.get("incident_id") for r in ledger.get("records", []) if r.get("repository") == repo]
    return {
        "repo": repo,
        "constitution_version": const.get("constitution_version"),
        "active_laws": laws,
        "topology": {"scanned_at": (topo or {}).get("scanned_at"), "edges": lockstep_edges(src.json("repo-topology", "topology/edges.json"), repo),
                     "file_collisions": detect_collisions(repo_paths(target_root, topo))},
        "code_graph": {"baseline_commit_sha": graph.get("baseline_commit_sha"), "symbol_count": len(graph.get("symbols", [])), "app_router_files": app_files},
        "audit_engine": {"audit_version": (tech or {}).get("audit_version"), "keys": sorted((tech or {}).keys())[:12], "found": tech is not None},
        "task_hub": {"stage_url": registry.get("stage_url"), "has_staging_branch": registry.get("has_staging_branch"), "regression_fingerprints": regress[:10]},
        "missing_sources": [n for n, v in (("constitution", const), ("topology", topo), ("code_graph", graph), ("audit_engine", tech), ("registry", registry)) if not v],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--gov-root", default=os.environ.get("GOV_ROOT"))
    ap.add_argument("--target-root")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    packet = investigate(args.repo, GovSource(args.gov_root, os.environ.get("BOT_1001_TOKEN", "")), args.target_root)
    text = json.dumps(packet, indent=2, sort_keys=True)
    Path(args.out).write_text(text + "\n", encoding="utf-8") if args.out else print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
