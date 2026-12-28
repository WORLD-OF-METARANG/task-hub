#!/usr/bin/env python3
"""
WORLD-OF-METARANG — Self-Discovering Preflight Context & Pattern Extractor.

Usage:
  python3 task-hub/scripts/metarang_preflight.py --repos core-microservices,web-nextjs
  python3 task-hub/scripts/metarang_preflight.py --repos core-microservices,web-nextjs --format markdown
  python3 task-hub/scripts/metarang_preflight.py --repos task-hub --live-leases

Dynamically inspects live repositories (zero hardcoded repository counts) and emits a
structured JSON or Markdown brief covering:
  - Active laws & arbiter rule IDs from executive-specs/constitution/governance-constitution.json
  - Repo architecture patterns, directory conventions, test runner, CI gates, DNA & code-graph symbols
  - Upstream providers & downstream consumer repositories whose contracts must not be broken
  - Active TH-04 open PR merge leases (when --live-leases enabled or gh CLI available)
  - Forensic dossier permalinks & open forensic bug anchors
  - Cataloged core-algorithms entries (with invariant lock & test coverage flags)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
ORG_NAME = "WORLD-OF-METARANG"


def _load_json_local_or_raw(local_path: Path, raw_url: str, allow_network: bool = True) -> dict[str, Any]:
    if local_path.is_file():
        return json.loads(local_path.read_text(encoding="utf-8"))
    if not allow_network:
        return {}
    try:
        req = urllib.request.Request(raw_url, headers={"User-Agent": "WORLD-OF-METARANG-Preflight/2.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, dict) else {}
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        return {}


def detect_repo_patterns_and_runner(repo_dir: Path) -> dict[str, Any]:
    """Inspect a live repository checkout to infer directory layout, stack patterns, test runner & CI gates."""
    if not repo_dir.is_dir():
        return {
            "checkout_present": False,
            "top_level_dirs": [],
            "detected_test_runners": [],
            "ci_gates": [],
            "has_gemini_md": False,
            "has_agents_md": False,
            "has_bootloader": False,
        }

    top_dirs = sorted(
        p.name for p in repo_dir.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in {"node_modules", "vendor", "dist", ".next", "__pycache__"}
    )[:15]

    runners: list[str] = []
    if (repo_dir / "package.json").is_file():
        try:
            pkg = json.loads((repo_dir / "package.json").read_text(encoding="utf-8"))
            scripts = pkg.get("scripts") or {}
            if "test" in scripts:
                runners.append(f"npm test ({scripts['test']})")
            if "typecheck" in scripts:
                runners.append(f"npm run typecheck ({scripts['typecheck']})")
            if "build" in scripts:
                runners.append(f"npm run build ({scripts['build']})")
        except Exception:
            runners.append("npm test")
    if (repo_dir / "worker" / "package.json").is_file():
        runners.append("npm --prefix worker test")
    if (repo_dir / "go.mod").is_file() or any((repo_dir / "services").glob("*/go.mod")) if (repo_dir / "services").is_dir() else False:
        runners.append("go test ./...")
    if (repo_dir / "composer.json").is_file():
        runners.append("php artisan test / vendor/bin/phpunit")
    if (repo_dir / "foundry.toml").is_file() or list(repo_dir.glob("*.sol")) or (repo_dir / "src").is_dir() and list((repo_dir / "src").glob("*.sol")):
        runners.append("forge test")
    if (repo_dir / "tests").is_dir() and list((repo_dir / "tests").glob("test_*.py")):
        runners.append("pytest -v tests/")

    ci_gates: list[str] = []
    wf_path = repo_dir / ".github" / "workflows" / "metarang-core.yml"
    if wf_path.is_file():
        wf_text = wf_path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"reusable-([a-z0-9-]+)\.yml@v2", wf_text):
            gate = m.group(1)
            if gate not in ci_gates:
                ci_gates.append(gate)

    gemini_path = repo_dir / "GEMINI.md"
    agents_path = repo_dir / "AGENTS.md"
    has_bootloader = False
    for g in (gemini_path, agents_path):
        if g.is_file() and "Autonomous Preflight Bootloader" in g.read_text(encoding="utf-8", errors="ignore"):
            has_bootloader = True

    return {
        "checkout_present": True,
        "top_level_dirs": top_dirs,
        "detected_test_runners": runners or ["ci-actions@v2 declarative checks"],
        "ci_gates": ci_gates,
        "has_gemini_md": gemini_path.is_file(),
        "has_agents_md": agents_path.is_file(),
        "has_bootloader": has_bootloader,
    }


def query_live_open_prs(repo_slug: str) -> list[dict[str, Any]]:
    """Query open PRs via gh CLI (fail-open if offline or unauthenticated)."""
    try:
        proc = subprocess.run(
            [
                "gh", "pr", "list", "-R", f"{ORG_NAME}/{repo_slug}",
                "--state", "open", "--limit", "10",
                "--json", "number,title,author,headRefName,url,labels",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        prs = json.loads(proc.stdout)
        return [
            {
                "pr_number": p.get("number"),
                "title": p.get("title"),
                "author": (p.get("author") or {}).get("login") if isinstance(p.get("author"), dict) else p.get("author"),
                "head_ref": p.get("headRefName"),
                "labels": [l.get("name") for l in (p.get("labels") or []) if isinstance(l, dict)],
                "url": p.get("url"),
            }
            for p in prs
        ]
    except Exception:
        return []


def build_preflight_brief(
    repo_slugs: list[str],
    org_root: Path | None = None,
    live_leases: bool = False,
    allow_network: bool = True,
) -> dict[str, Any]:
    root = org_root or HUB_ROOT.parent
    _dm = json.loads((HUB_ROOT / "schema" / "repo-domain-metadata.json").read_text(encoding="utf-8"))
    _vr = _dm.get("preflight_vault_repos") or {}

    constitution = _load_json_local_or_raw(
        root / _vr["constitution"] / "constitution" / "governance-constitution.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/executive-specs/main/constitution/governance-constitution.json",
        allow_network=allow_network,
    )
    ratified_params_doc = _load_json_local_or_raw(
        root / _vr["constitution"] / "constitution" / "ratified-domain-parameters.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/executive-specs/main/constitution/ratified-domain-parameters.json",
        allow_network=allow_network,
    )
    ratified_params = ratified_params_doc.get("parameters") or []
    repo_registry = _load_json_local_or_raw(
        HUB_ROOT / "schema" / "repo-registry.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/task-hub/main/schema/repo-registry.json",
        allow_network=allow_network,
    )
    edges_doc = _load_json_local_or_raw(
        root / _vr["topology"] / "topology" / "edges.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/repo-topology/main/topology/edges.json",
        allow_network=allow_network,
    )
    dossier_index = _load_json_local_or_raw(
        root / _vr["audit"] / "catalog" / "dossier-url-index.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/audit-engine/main/catalog/dossier-url-index.json",
        allow_network=allow_network,
    )
    algo_registry = _load_json_local_or_raw(
        root / _vr["algorithms"] / "catalog" / "algorithms-registry.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/core-algorithms/main/catalog/algorithms-registry.json",
        allow_network=allow_network,
    )
    tasks_index = _load_json_local_or_raw(
        HUB_ROOT / "ledger" / "tasks-index.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/task-hub/main/ledger/tasks-index.json",
        allow_network=allow_network,
    )

    # Also pull consumer graph from ci-actions if available locally
    default_consumer_map: dict[str, list[str]] = {}
    ca_arbiter = root / _vr["ci_actions"] / "scripts" / "cross_repo_contract_arbiter.py"
    if ca_arbiter.is_file():
        try:
            import importlib.util

            spec = importlib.util.spec_from_file_location("preflight_consumer_arbiter", ca_arbiter)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                default_consumer_map = {k: list(v) for k, v in getattr(mod, "DEFAULT_CONSUMER_GRAPH", {}).items()}
        except Exception:
            pass

    active_repos = repo_registry.get("repositories") or []
    reg_by_slug = {
        str(r.get("name") or r.get("repo_slug") or "").lower(): r
        for r in active_repos
        if isinstance(r, dict)
    }
    edges = edges_doc.get("edges") or []
    dossier_repos = dossier_index.get("repositories") or {}
    algos = algo_registry.get("algorithms") or []
    tasks = tasks_index.get("tasks") or []

    repo_briefs: list[dict[str, Any]] = []
    for raw_slug in repo_slugs:
        slug = raw_slug.strip()
        if not slug:
            continue
        low = slug.lower()
        reg_meta = reg_by_slug.get(low) or {}
        repo_dir = root / slug
        patterns = detect_repo_patterns_and_runner(repo_dir)

        dna_local = repo_dir / "metarang.dna.json"
        if not dna_local.is_file():
            dna_local = root / _vr["topology"] / "topology" / "dna" / f"{slug}.dna.json"
        dna = _load_json_local_or_raw(
            dna_local,
            f"https://raw.githubusercontent.com/{ORG_NAME}/{slug}/main/metarang.dna.json",
            allow_network=allow_network,
        )

        sym_snap = _load_json_local_or_raw(
            root / _vr["code_graph"] / "snapshots" / "repos" / f"{slug}.symbols.json",
            f"https://raw.githubusercontent.com/{ORG_NAME}/code-graph/main/snapshots/repos/{slug}.symbols.json",
            allow_network=False,
        )

        upstream = sorted({
            str(e.get("to") or e.get("target") or "")
            for e in edges
            if str(e.get("from") or e.get("source") or "").lower() == low
            and str(e.get("to") or e.get("target") or "")
        })
        downstream_set = {
            str(e.get("from") or e.get("source") or "")
            for e in edges
            if str(e.get("to") or e.get("target") or "").lower() == low
            and str(e.get("from") or e.get("source") or "")
        }
        for c in default_consumer_map.get(slug, []):
            downstream_set.add(c)
        downstream = sorted(downstream_set)

        dossier_entry = dossier_repos.get(slug) or {}
        open_bug_anchors = [
            {
                "task_uid": t.get("task_uid"),
                "title": t.get("title"),
                "stage": t.get("stage"),
                "tier": t.get("tier"),
                "issue_url": t.get("issue_url") or t.get("html_url"),
            }
            for t in tasks
            if str(t.get("target_repo") or "").lower() == low
            and str(t.get("stage") or "").lower() not in {"completed", "closed", "done"}
        ][:10]

        repo_algos = [
            {
                "algo_id": a.get("algo_id"),
                "category": a.get("category"),
                "title_en": a.get("title_en"),
                "file_path": a.get("file_path"),
                "permalink": a.get("permalink"),
                "invariant_locked": bool(a.get("invariant_locked", False)),
                "test_coverage_status": a.get("test_coverage_status"),
            }
            for a in algos
            if str(a.get("source_repo") or "").lower() == low
        ]

        open_prs = query_live_open_prs(slug) if live_leases else []

        repo_briefs.append({
            "repo_slug": slug,
            "science_branch": reg_meta.get("science_branch"),
            "layer": reg_meta.get("layer"),
            "ci_profile": reg_meta.get("ci_profile"),
            "detected_stack": reg_meta.get("detected_stack") or dna.get("primary_stack"),
            "governance_mode": reg_meta.get("governance_mode", "single-point-of-entry"),
            "patterns": patterns,
            "dna": {
                "criticality_tier": dna.get("criticality_tier"),
                "deployment_plane": dna.get("deployment_plane"),
                "atomic_lock_peers": dna.get("atomic_lock_peers") or [],
            },
            "code_graph_symbols_count": len(sym_snap.get("symbols") or []),
            "upstream_providers": upstream,
            "downstream_consumers": downstream,
            "active_th04_leases": open_prs,
            "forensic_dossier": {
                "dossier_url": dossier_entry.get("dossier_url"),
                "technical_analysis_url": dossier_entry.get("technical_analysis_url"),
                "dossier_sha256": dossier_entry.get("dossier_sha256"),
            },
            "open_forensic_bug_anchors": open_bug_anchors,
            "core_algorithms": repo_algos,
        })

    return {
        "organization": ORG_NAME,
        "constitution_version": constitution.get("constitution_version", "2.0.0"),
        "constitution_url": "https://github.com/WORLD-OF-METARANG/executive-specs/blob/main/constitution/governance-constitution.json",
        "active_repository_count": len(active_repos),
        "active_laws": [
            {
                "law_id": l.get("law_id"),
                "title_en": l.get("title_en"),
                "severity": l.get("severity"),
                "enforced_rule_codes": l.get("enforced_rule_codes") or [],
            }
            for l in (constitution.get("laws") or [])
        ],
        "registered_arbiter_rule_codes": [
            r.get("rule_code") for r in (constitution.get("arbiter_rule_registry") or []) if r.get("rule_code")
        ],
        "ratified_domain_parameters": [
            {
                "param_id": p.get("param_id"),
                "domain": p.get("domain"),
                "target_repos": p.get("target_repos") or [],
                "title_en": p.get("title_en"),
                "values": p.get("values") or {},
            }
            for p in ratified_params
            if isinstance(p, dict) and p.get("param_id")
        ],
        "repositories": repo_briefs,
    }


def render_markdown_brief(brief: dict[str, Any]) -> str:
    ratified_ids = ", ".join(p["param_id"] for p in (brief.get("ratified_domain_parameters") or []))
    lines: list[str] = [
        f"# WORLD-OF-METARANG — Autonomous Governance Preflight Brief (Constitution `v{brief['constitution_version']}`)",
        "",
        f"- **Active Org Repositories (Dynamic Registry):** `{brief['active_repository_count']}`",
        f"- **Living Constitution:** {brief['constitution_url']}",
        f"- **Active Laws:** `{len(brief['active_laws'])}` (`{', '.join(l['law_id'] for l in brief['active_laws'])}`)",
        f"- **Enforced Arbiter Rule Codes:** `{len(brief['registered_arbiter_rule_codes'])}`",
        f"- **Ratified Domain Parameters:** `{len(brief.get('ratified_domain_parameters') or [])}` (`{ratified_ids or 'None'}`)",
        "",
    ]
    for r in brief["repositories"]:
        lines.extend([
            f"## Repository: `WORLD-OF-METARANG/{r['repo_slug']}`",
            f"- **Science Branch / Layer / CI Profile:** `{r['science_branch']}` / `{r['layer']}` / `{r['ci_profile']}`",
            f"- **Code-Graph Indexed Symbols:** `{r['code_graph_symbols_count']}` · **Bootloader Installed:** `{r['patterns']['has_bootloader']}`",
            f"- **Top-Level Directories:** `{', '.join(r['patterns']['top_level_dirs']) or 'N/A'}`",
            f"- **Test Runners:** `{'; '.join(r['patterns']['detected_test_runners'])}`",
            f"- **CI Gates (`metarang-core.yml`):** `{', '.join(r['patterns']['ci_gates']) or 'ci-actions@v2'}`",
            f"- **Upstream Providers:** `{', '.join(r['upstream_providers']) or 'None'}`",
            f"- **Downstream Consumers (Do Not Break):** `{', '.join(r['downstream_consumers']) or 'None'}`",
            f"- **Forensic Dossier:** {r['forensic_dossier'].get('dossier_url') or 'N/A'}",
            f"- **Open Forensic Bug Anchors:** `{len(r['open_forensic_bug_anchors'])}` · **Active TH-04 Open PRs:** `{len(r['active_th04_leases'])}`",
            f"- **Cataloged Core Algorithms (`{len(r['core_algorithms'])}`):**",
        ])
        for a in r["core_algorithms"]:
            lock = "🔒 LOCKED" if a["invariant_locked"] else "🔓 tracked"
            lines.append(f"  - `{a['algo_id']}` ({lock}, tests=`{a['test_coverage_status']}`): {a['title_en']} — [{a['file_path']}]({a['permalink']})")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="WORLD-OF-METARANG Autonomous Governance Preflight Context Extractor")
    parser.add_argument("--repos", nargs="*", default=[], help="Comma- or space-separated repository slugs")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Output format (default: json)")
    parser.add_argument("--org-root", default=str(HUB_ROOT.parent), help="Workspace directory containing cloned repositories")
    parser.add_argument("--live-leases", action="store_true", help="Query live open PRs via gh CLI for TH-04 lease context")
    parser.add_argument("--offline", action="store_true", help="Disable fallback raw GitHub HTTP fetches")
    parser.add_argument("--validate-pr-title", default="", help="Validate PR Conventional Commit title offline")
    parser.add_argument("--validate-pr-body", default="", help="Validate PR HUB-META / Citizen-ID / DCO checkboxes offline")
    parser.add_argument("--validate-pr-body-file", default="", help="Path to PR body markdown file for offline validation")
    parser.add_argument("--pr-author", default="", help="GitHub login of PR author for roster anti-spoof verification")
    args = parser.parse_args()

    if args.validate_pr_title or args.validate_pr_body or args.validate_pr_body_file:
        from preflight_pr_validator import validate_pr_governance_metadata
        body_txt = Path(args.validate_pr_body_file).read_text(encoding="utf-8") if args.validate_pr_body_file else args.validate_pr_body
        res = validate_pr_governance_metadata(args.validate_pr_title, body_txt, pr_author=args.pr_author)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["valid"] else 1
    raw_repos = ",".join(args.repos) if isinstance(args.repos, list) else str(args.repos)
    slugs = [s.strip() for s in raw_repos.split(",") if s.strip()]
    if not slugs:
        parser.error("--repos is required unless --validate-pr-title/--validate-pr-body is specified")
    brief = build_preflight_brief(
        slugs,
        org_root=Path(args.org_root),
        live_leases=args.live_leases,
        allow_network=not args.offline,
    )
    if args.format == "markdown":
        print(render_markdown_brief(brief))
    else:
        print(json.dumps(brief, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
