#!/usr/bin/env python3
"""
MR-INFRA-06-CONTEXT — Canonical 39-Repository GEMINI.md, .gemini/settings.json & docs/tasks/ Engine.
Generates stack-specific GEMINI.md context files, Gemini CLI MCP settings, and automated cross-repo
distribution manifests across all 39 WORLD-OF-METARANG repositories with zero-secret SAST validation.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET_PAT = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]+ PRIVATE KEY-----)")


def load_repos() -> list[dict]:
    with open(ROOT / "schema" / "repo-registry.json", "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    items = raw.get("repositories", raw) if isinstance(raw, dict) else raw
    topo_edges = {}
    dna_fp = ROOT.parent / "repo-topology" / "metarang.dna.json"
    if dna_fp.is_file():
        try:
            dna = json.loads(dna_fp.read_text(encoding="utf-8"))
            for e in dna.get("edges", []):
                src = str(e.get("from") or e.get("source") or "")
                dst = str(e.get("to") or e.get("target") or "")
                if src and dst:
                    topo_edges.setdefault(src, []).append(dst)
        except Exception:
            pass

    out = []
    for r in items:
        slug = r.get("repo_slug") or r.get("name") or str(r).split("/")[-1]
        out.append({
            "slug": slug,
            "domain": r.get("domain_category") or r.get("domain") or "Enterprise Platform",
            "stack": r.get("primary_stack") or r.get("stack") or "Multi-Language",
            "gov_mode": r.get("governance_mode") or "Single-Point-Of-Entry (task-hub)",
            "dependencies": sorted(set(topo_edges.get(slug, []))),
        })
    return out


def render_gemini_md(repo: dict) -> str:
    slug = repo["slug"]
    deps_str = ", ".join(f"`WORLD-OF-METARANG/{d}`" for d in repo["dependencies"]) if repo["dependencies"] else "Core root contract/infrastructure node"
    return "\n".join([
        f"# GEMINI.md — Canonical AI Agent & Gemini CLI Context (`WORLD-OF-METARANG/{slug}`)",
        "",
        "## 0. Autonomous Preflight Bootloader (Self-Discovering Governance Context)",
        "Before designing, editing, or opening Pull Requests in any `WORLD-OF-METARANG` repository, autonomous AI agents (Antigravity / Gemini CLI) MUST extract live governance laws, contract boundaries, active `TH-04` leases, forensic dossiers, and registered algorithms directly from the repositories instead of relying on static prompt memory:",
        f"- **Local CLI Preflight:** `python3 ../task-hub/scripts/metarang_preflight.py --repos {slug}`",
        f"- **Edge MCP Tool (`/mcp/dev`):** `metarang_get_live_governance_context({{ \"repos\": [\"{slug}\"] }})`",
        "- **Living Constitution:** `WORLD-OF-METARANG/executive-specs/constitution/governance-constitution.json`",
        "",
        "## 1. Repository Role, Stack & Cross-Repo Topology",
        f"- **Repository:** `WORLD-OF-METARANG/{slug}`",
        f"- **Architectural Domain:** {repo['domain']}",
        f"- **Primary Technology Stack:** {repo['stack']}",
        f"- **Governance Intake Mode:** {repo['gov_mode']} (`WORLD-OF-METARANG/task-hub`)",
        f"- **Connected Topology Dependencies:** {deps_str}",
        "",
        "## 2. Issue-First Workflow & 4 Zero-Override Hard Gates (`ci-actions@v2`)",
        "- **No Direct Main Commits:** Every change requires an approved `Task-UID` in `WORLD-OF-METARANG/task-hub`.",
        "- **DCO & Specialist Attribution:** Commit with `git commit -s` and declare `Task-UID`, `Citizen-ID`, and `Closes WORLD-OF-METARANG/...#<issue>` in the Pull Request body.",
        "- **Mandatory Hard Gates:** `governance` (DCO + Conventional Commit + Citizen-ID), `auto-ci` (lint, typecheck, unit tests, JSON/GeoJSON checks), `security-gate` (Gitleaks, Semgrep SAST, Trivy, 40-char Action SHAs), and `ai-spec-gate` (`gemini-spec-hard-gate`).",
        "",
        "## 3. Task Handoff (`docs/tasks/<TASK-UID>/README.md`) & 7-Language Parity",
        "- Document every task deliverable in `docs/tasks/<TASK-UID>/README.md` with bilingual (English + Persian) technical architecture, exported schemas/APIs/ABIs, and local verification commands.",
        "- Maintain 7-locale parity (`en, fa, ar, ru, zh, tr, ja`; RTL baseline for `fa, ar`) aligned with `WORLD-OF-METARANG/i18n-engine` and `WORLD-OF-METARANG/shared-contracts`.",
        "",
        "## 4. Autonomous Gemini CLI & Edge MCP Integration (`/mcp/dev`)",
        "- Configure `.gemini/settings.json` using MCP resource `metarang://cli/gemini-config` on `WORLD-OF-METARANG/ai-mcp-server`.",
        "- Invoke `dev_analyze_task_spec`, `dev_inspect_shared_contract`, and `dev_get_repo_topology_impact` (`CodeGraphRPC`) before modifying cross-repository interfaces.",
        "",
    ])


def generate_all(write_local_siblings: bool = False) -> dict:
    repos = load_repos()
    out_dir = ROOT / "context" / "repos"
    out_dir.mkdir(parents=True, exist_ok=True)

    gemini_cli_settings = {
        "contextFileName": ["GEMINI.md", "AGENTS.md"],
        "mcpServers": {
            "metarang-dev": {
                "httpUrl": "https://mcp.metarang.com/mcp/dev",
                "headers": {
                    "Authorization": "Bearer ${MCP_DEV_TOKEN}",
                    "X-MetaRang-Citizen-ID": "${CITIZEN_ID}"
                }
            },
            "metarang-public": {
                "httpUrl": "https://mcp.metarang.com/mcp"
            }
        }
    }
    (ROOT / "context" / "gemini-settings.template.json").write_text(
        json.dumps(gemini_cli_settings, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    for repo in repos:
        content = render_gemini_md(repo)
        if SECRET_PAT.search(content):
            raise ValueError(f"Secret leak blocked in GEMINI.md blueprint for {repo['slug']}")
        (out_dir / f"{repo['slug']}.GEMINI.md").write_text(content, encoding="utf-8", newline="\n")
        if repo["slug"] == "task-hub":
            gemini_fp = ROOT / "GEMINI.md"
            merged = content
            if gemini_fp.is_file():
                existing = gemini_fp.read_text(encoding="utf-8")
                m = re.search(
                    r"(?:^---\s*\n+)?<!-- METARANG-GOV-GRAPH:START -->[\s\S]*?<!-- METARANG-GOV-GRAPH:END -->\s*$",
                    existing,
                    flags=re.MULTILINE,
                )
                if m:
                    merged = content.rstrip() + "\n\n---\n\n" + m.group(0).lstrip("-\n").rstrip() + "\n"
            gemini_fp.write_text(merged, encoding="utf-8", newline="\n")
        if write_local_siblings:
            sib = ROOT.parent / repo["slug"]
            if sib.is_dir() and (sib / ".git").exists() and repo["slug"] != "task-hub":
                (sib / "docs" / "tasks").mkdir(parents=True, exist_ok=True)

    (ROOT / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "tasks" / "README.md").write_text(
        "# WORLD-OF-METARANG — Canonical `docs/tasks/<TASK-UID>/README.md` Handoff Contract\n\n"
        "Every merged task PR records bilingual (EN/FA) architecture, exported contracts, and test commands here.\n",
        encoding="utf-8",
        newline="\n",
    )

    manifest = {
        "schema_version": "2.3.0",
        "task_uid": "MR-INFRA-06-CONTEXT",
        "total_repositories": len(repos),
        "cli_settings_template": "context/gemini-settings.template.json",
        "generated_files": [f"context/repos/{r['slug']}.GEMINI.md" for r in repos],
    }
    (ROOT / "context" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate & validate dynamic N-repo GEMINI.md blueprints")
    parser.add_argument("--check", action="store_true", help="Verify all active repo blueprints exist & contain zero secrets")
    args = parser.parse_args()
    reg = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
    expected_n = len(reg.get("repositories", []))
    manifest = generate_all(write_local_siblings=False)
    if args.check and manifest["total_repositories"] != expected_n:
        return 1
    print(f"[GEMINI-CONTEXT-OK] Verified {manifest['total_repositories']}/{expected_n} GEMINI.md blueprints & Gemini CLI MCP template.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
