"""Dynamic cross-repo loaders for the WORLD-OF-METARANG Governance Graph renderer.

Reads strictly from live JSON registries (zero hardcoded repo counts or static repo arrays).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[2]


def _read_json(path: Path, raw_url: str = "") -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    if raw_url:
        try:
            req = urllib.request.Request(raw_url, headers={"User-Agent": "MetaRang-GovGraph-Loader/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                doc = json.loads(resp.read().decode("utf-8"))
                return doc if isinstance(doc, dict) else {}
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            return {}
    return {}


def load_governance_sources(org_root: Path) -> dict[str, Any]:
    cand_hub = org_root / "task-hub"
    hub_dir = cand_hub if (cand_hub / "schema" / "repo-registry.json").is_file() else HUB_ROOT
    registry_doc = _read_json(hub_dir / "schema" / "repo-registry.json")
    org = str(registry_doc.get("organization") or "WORLD-OF-METARANG").strip()
    constitution_doc = _read_json(
        org_root / "executive-specs" / "constitution" / "governance-constitution.json",
        f"https://raw.githubusercontent.com/{org}/executive-specs/main/constitution/governance-constitution.json",
    )
    sheet_links_doc = _read_json(hub_dir / "ledger" / "sheets" / "public-tab-links.json")
    edges_doc = _read_json(
        org_root / "repo-topology" / "topology" / "edges.json",
        f"https://raw.githubusercontent.com/{org}/repo-topology/main/topology/edges.json",
    )

    algo_path = org_root / "core-algorithms" / "catalog" / "algorithms-registry.json"
    if not algo_path.is_file():
        alt = org_root / "core-algorithms" / "registry" / "algorithms-index.json"
        if alt.is_file():
            algo_path = alt
    algo_doc = _read_json(
        algo_path,
        f"https://raw.githubusercontent.com/{org}/core-algorithms/main/catalog/algorithms-registry.json",
    )
    active_repos = [
        r for r in registry_doc.get("repositories", [])
        if isinstance(r, dict) and str(r.get("migration_status") or "active").lower() == "active"
    ]
    by_slug = {str(r["name"]).strip(): r for r in active_repos if r.get("name")}

    upstream_map: dict[str, set[str]] = {slug: set() for slug in by_slug}
    downstream_map: dict[str, set[str]] = {slug: set() for slug in by_slug}
    for edge in edges_doc.get("edges", []):
        if not isinstance(edge, dict):
            continue
        src = str(edge.get("source") or "").strip()
        dst = str(edge.get("target") or "").strip()
        if not src or not dst or src == dst:
            continue
        if src in upstream_map and dst in by_slug:
            upstream_map[src].add(dst)
        if dst in downstream_map and src in by_slug:
            downstream_map[dst].add(src)

    algos_by_repo: dict[str, list[dict[str, Any]]] = {slug: [] for slug in by_slug}
    for alg in algo_doc.get("algorithms", []):
        if not isinstance(alg, dict):
            continue
        src_repo = str(alg.get("source_repo") or "").strip()
        if src_repo in algos_by_repo:
            algos_by_repo[src_repo].append(alg)

    tabs_dict = sheet_links_doc.get("tabs", {})
    sheet_tabs = sorted(
        (
            {
                "name": name,
                "order": int(meta.get("tab_order", 99)),
                "gid": meta.get("gid"),
                "url": str(meta.get("public_url") or "").strip(),
            }
            for name, meta in tabs_dict.items()
            if isinstance(meta, dict) and meta.get("public_url")
        ),
        key=lambda t: t["order"],
    )

    control_plane = [
        str(s).strip()
        for s in (constitution_doc.get("control_plane_repos") or [])
        if str(s).strip() in by_slug
    ]

    return {
        "organization": org,
        "constitution_version": str(constitution_doc.get("constitution_version") or "2.4.0"),
        "constitution_url": (
            f"https://github.com/{org}/executive-specs/blob/main/constitution/governance-constitution.json"
        ),
        "control_plane_repos": control_plane,
        "active_repos": active_repos,
        "by_slug": by_slug,
        "upstream_map": {k: sorted(v) for k, v in upstream_map.items()},
        "downstream_map": {k: sorted(v) for k, v in downstream_map.items()},
        "algos_by_repo": algos_by_repo,
        "sheet_tabs": sheet_tabs,
        "algo_registry_url": f"https://github.com/{org}/core-algorithms/blob/main/catalog/algorithms-registry.json",
    }


def infer_local_test_commands(repo_dir: Path, ci_profile: str) -> list[str]:
    cmds: list[str] = []
    if (repo_dir / "package.json").is_file():
        pkg = _read_json(repo_dir / "package.json")
        scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
        if "typecheck" in scripts:
            cmds.append("npm run typecheck")
        if "lint" in scripts:
            cmds.append("npm run lint")
        if "test" in scripts:
            cmds.append("npm test")
    if (repo_dir / "worker" / "package.json").is_file():
        cmds.append("npm --prefix worker test")
    if (repo_dir / "gateway" / "package.json").is_file():
        cmds.append("npm --prefix gateway test")
    if (repo_dir / "go.mod").is_file():
        cmds.append("go test -race ./...")
    if (repo_dir / "indexer" / "go.mod").is_file():
        cmds.append("go -C indexer test -race ./...")
    if (repo_dir / "foundry.toml").is_file():
        cmds.append("forge test -vvv")
    if (repo_dir / "composer.json").is_file():
        cmds.append("php artisan test" if (repo_dir / "artisan").is_file() else "vendor/bin/phpunit")
    if (repo_dir / "tests").is_dir() and any((repo_dir / "tests").glob("test_*.py")):
        cmds.append("pytest -v tests/")
    if not cmds:
        cmds.append(f"ci-actions@v2 declarative validation ({ci_profile or 'auto'})")
    return cmds
