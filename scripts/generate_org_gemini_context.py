#!/usr/bin/env python3
"""
MR-INFRA-06-CONTEXT — Canonical 39-Repository GEMINI.md & docs/tasks/ Context Generator.
Generates zero-secret, stack-aware AI engineering context blueprints for all 39 repositories
from schema/repo-registry.json and validates structural & security compliance.
"""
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
    out = []
    for r in items:
        slug = r.get("repo_slug") or r.get("name") or str(r).split("/")[-1]
        out.append({
            "slug": slug,
            "domain": r.get("domain_category") or r.get("domain") or "Enterprise Platform",
            "stack": r.get("primary_stack") or r.get("stack") or "Multi-Language",
            "gov_mode": r.get("governance_mode") or "Single-Point-Of-Entry (task-hub)",
        })
    return out


def render_gemini_md(repo: dict) -> str:
    slug = repo["slug"]
    return "\n".join([
        f"# GEMINI.md — Canonical AI Engineering Context (`WORLD-OF-METARANG/{slug}`)",
        "",
        "## 1. Repository Identity & Technology Stack",
        f"- **Repository:** `WORLD-OF-METARANG/{slug}`",
        f"- **Scientific & Architectural Domain:** {repo['domain']}",
        f"- **Primary Technology Stack:** {repo['stack']}",
        f"- **Governance Intake Policy:** {repo['gov_mode']} (`WORLD-OF-METARANG/task-hub`)",
        "",
        "## 2. Mandatory Issue-First & Pull Request Governance",
        "- **Zero Direct Main Commits:** Every feature, refactor, or infrastructure update requires an approved `Task-UID` in `WORLD-OF-METARANG/task-hub` before opening a branch.",
        "- **DCO & Attribution:** Sign off commits with `git commit -s` and include `Task-UID`, `Citizen-ID`, and `Closes WORLD-OF-METARANG/...#<issue>` in the PR body.",
        "- **4 Mandatory Hard Gates (`ci-actions@v2`):**",
        "  1. `governance`: Conventional Commit title, DCO sign-off, Citizen-ID, and linked Hub metadata.",
        "  2. `auto-ci`: Lint, typecheck, unit/integration test suite, and UTF-8 JSON/GeoJSON integrity.",
        "  3. `security-gate`: Zero-Override Gitleaks, Semgrep SAST, Trivy, stack scanners, and immutable 40-char Action SHAs.",
        "  4. `ai-spec-gate`: Gemini Spec Hard Gate verifying deliverables against the issue Acceptance Criteria.",
        "",
        "## 3. Handoff Documentation & 7-Language Standards",
        "- Document every completed task under `docs/tasks/<TASK-UID>/README.md` (Bilingual English + Persian summary, I/O contracts, and verification commands).",
        "- Align localization keys and RTL/LTR directionality (`fa, ar` RTL; `en, ru, zh, tr, ja` LTR) with `WORLD-OF-METARANG/i18n-engine` and `WORLD-OF-METARANG/shared-contracts`.",
        "",
        "## 4. Gemini CLI & Edge MCP Federation (`/mcp/dev`)",
        "- Connect Gemini CLI using resource `metarang://cli/gemini-config` on `WORLD-OF-METARANG/ai-mcp-server`.",
        "- Run `dev_analyze_task_spec`, `dev_inspect_shared_contract`, and `dev_get_blast_radius` (`CodeGraphRPC`) prior to cross-repository modifications.",
        "",
    ])


def generate_all() -> dict:
    repos = load_repos()
    out_dir = ROOT / "context" / "repos"
    out_dir.mkdir(parents=True, exist_ok=True)

    for repo in repos:
        content = render_gemini_md(repo)
        if SECRET_PAT.search(content):
            raise ValueError(f"Secret pattern detected while generating GEMINI.md for {repo['slug']}")
        (out_dir / f"{repo['slug']}.GEMINI.md").write_text(content, encoding="utf-8", newline="\n")
        if repo["slug"] == "task-hub":
            (ROOT / "GEMINI.md").write_text(content, encoding="utf-8", newline="\n")

    tasks_index_doc = "\n".join([
        "# WORLD-OF-METARANG — Task Handoff Documentation Standard (`docs/tasks/`)",
        "",
        "Every merged Pull Request linked to a `Task-UID` records its architectural handoff under `docs/tasks/<TASK-UID>/README.md` containing:",
        "1. **English Summary:** Scope, exported APIs/ABIs/schemas, and downstream repository consumers.",
        "2. **خلاصه فارسی:** شرح دقیق دستاورد فنی و نحوه تست و بهره‌برداری.",
        "",
    ])
    (ROOT / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "tasks" / "README.md").write_text(tasks_index_doc, encoding="utf-8", newline="\n")

    manifest = {
        "schema_version": "2.3.0",
        "task_uid": "MR-INFRA-06-CONTEXT",
        "total_repositories": len(repos),
        "generated_files": [f"context/repos/{r['slug']}.GEMINI.md" for r in repos],
    }
    (ROOT / "context" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


if __name__ == "__main__":
    res = generate_all()
    print(f"[GEMINI-CONTEXT-OK] Generated {res['total_repositories']} canonical GEMINI.md blueprints.")
