#!/usr/bin/env python3
"""
MR-AUDIT-01-ENGINE (EP-ORG-AUDIT-00) — Automated 39-Repository Deep Operational,
CI/SHA, Security, Cross-Repo Contract & 7-Language README Readiness Audit Engine.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORG_BASE = ROOT.parent
DEFAULT_AUDIT_VERSION = "AUDIT-v2026.12.18-R1"
OFFICIAL_EXTRA_LOCALES = ("fa", "ar", "ru", "zh", "tr", "ja")
USES_RE = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)", re.MULTILINE)
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SECRET_RE = re.compile(r"(ghp_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|AIza[0-9A-Za-z_-]{32,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)")

CANONICAL_DOMAIN_MAP = {
    "task-hub": "Task, Algorithms & Code Graph",
    ".github": "DevSecOps & Git Governance",
    "ci-actions": "DevSecOps & Git Governance",
    "repo-topology": "Task, Algorithms & Code Graph",
    "core-algorithms": "Task, Algorithms & Code Graph",
    "shared-contracts": "Task, Algorithms & Code Graph",
    "shared-sdk": "Task, Algorithms & Code Graph",
    "executive-specs": "Task, Algorithms & Code Graph",
    "code-graph": "Task, Algorithms & Code Graph",
    "github-bale-router": "DevSecOps & Git Governance",
    "metarang-media": "Knowledge Base, AI & Media",
    "web-nextjs": "UI/UX, Frontend & i18n",
    "app-reactjs": "UI/UX, Frontend & i18n",
    "sso-web": "Core Backend, SSO & API Security",
    "shop-3d-web": "3D Marketplace & Assets",
    "faqhub-web": "Knowledge Base, AI & Media",
    "map-web": "Unity 3D World & National GIS Map",
    "ui-ux": "UI/UX, Frontend & i18n",
    "core-microservices": "Core Backend, SSO & API Security",
    "sso-core": "Core Backend, SSO & API Security",
    "admin-panel": "Core Backend, SSO & API Security",
    "shop-3d-api": "3D Marketplace & Assets",
    "faqhub-api": "Knowledge Base, AI & Media",
    "i18n-engine": "UI/UX, Frontend & i18n",
    "security-http3-api": "Core Backend, SSO & API Security",
    "map-api": "Unity 3D World & National GIS Map",
    "geo-maps": "Unity 3D World & National GIS Map",
    "world-3d-client": "Unity 3D World & National GIS Map",
    "world-3d-server": "Unity 3D World & National GIS Map",
    "assets-3d-models": "3D Marketplace & Assets",
    "token-psc": "Web3, Blockchain & DeFi",
    "token-psd": "Web3, Blockchain & DeFi",
    "contracts-citizen-levels": "Web3, Blockchain & DeFi",
    "contracts-sovereign-assets": "Web3, Blockchain & DeFi",
    "defi-uniswap-liquidity": "Web3, Blockchain & DeFi",
    "blockchain-abi": "Web3, Blockchain & DeFi",
    "dao-governance": "Web3, Blockchain & DeFi",
    "ai-mcp-server": "Knowledge Base, AI & Media",
    "ai-npc-engine": "Knowledge Base, AI & Media"
}

RUBRIC_WEIGHTS = {
    "ci_workflow_gates": 20,
    "action_sha_pinning": 15,
    "issue_guard_governance": 10,
    "build_and_test_harness": 20,
    "cross_repo_contracts": 15,
    "security_hygiene": 10,
    "ai_context_handoff": 5,
    "readme_7lang_seo": 5,
}


def load_registry() -> list[dict]:
    raw = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
    items = raw.get("repositories", raw) if isinstance(raw, dict) else raw
    out = []
    for idx, r in enumerate(items, 1):
        slug = r.get("repo_slug") or r.get("name") or str(r).split("/")[-1]
        out.append({
            "repo_id": r.get("repo_id") or f"REPO-{idx:03d}",
            "slug": slug,
            "domain_category": r.get("domain_category") or CANONICAL_DOMAIN_MAP.get(slug) or r.get("domain") or "Core Platform",
            "primary_stack": r.get("primary_stack") or "Multi-Stack",
            "governance_mode": r.get("governance_mode") or "Single-Point-Of-Entry (task-hub)",
        })
    return out


def load_topology_edges() -> list[dict]:
    dna_fp = ORG_BASE / "repo-topology" / "metarang.dna.json"
    if dna_fp.is_file():
        try:
            return json.loads(dna_fp.read_text(encoding="utf-8")).get("edges", [])
        except Exception:
            return []
    return []


def audit_single_repo_directory(repo_meta: dict, rdir: Path, topo_edges: list[dict], shared_ctx: dict) -> dict:
    slug = repo_meta["slug"]
    domain = repo_meta["domain_category"]
    scores = {}
    defects = []
    enhancements = []

    if not rdir.is_dir():
        return {
            "repo_id": repo_meta["repo_id"],
            "repo_slug": slug,
            "domain_category": domain,
            "primary_stack": repo_meta["primary_stack"],
            "checked_out": False,
            "stability_score_pct": 0,
            "scores": {k: 0 for k in RUBRIC_WEIGHTS},
            "locales_synced": "0/7",
            "microdata_schema": False,
            "gemini_md_deployed": False,
            "defects": [f"Local repository checkout missing for {slug}"],
            "enhancements": [],
        }

    # 1 & 2. CI/CD Workflows & 40-char Action SHA Pinning
    wf_dir = rdir / ".github" / "workflows"
    yml_files = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))) if wf_dir.is_dir() else []
    uses_ci_actions = False
    unpinned_actions = []

    for yfp in yml_files:
        ytxt = yfp.read_text(encoding="utf-8", errors="replace")
        if "WORLD-OF-METARANG/ci-actions" in ytxt or slug == "ci-actions":
            uses_ci_actions = True
        for m in USES_RE.finditer(ytxt):
            ref_target = m.group(1).strip().strip('"').strip("'")
            if ref_target.startswith("./") or ref_target.startswith("WORLD-OF-METARANG/ci-actions/"):
                continue
            if "@" in ref_target:
                act_name, ver = ref_target.rsplit("@", 1)
                if not SHA40_RE.match(ver):
                    unpinned_actions.append(f"{yfp.name}:{act_name}@{ver}")

    if slug == ".github":
        scores["ci_workflow_gates"] = 20 if (yml_files or (rdir / "profile" / "README.md").is_file()) else 12
    elif yml_files and uses_ci_actions:
        scores["ci_workflow_gates"] = 20
    elif yml_files:
        scores["ci_workflow_gates"] = 12
        defects.append("Workflows exist but do not invoke reusable WORLD-OF-METARANG/ci-actions@v2 gates")
    else:
        scores["ci_workflow_gates"] = 0
        defects.append("Missing .github/workflows CI/Security gate pipeline")

    if not unpinned_actions:
        scores["action_sha_pinning"] = 15
    else:
        scores["action_sha_pinning"] = 5
        defects.append(f"Unpinned third-party GitHub Action refs ({len(unpinned_actions)}): {', '.join(unpinned_actions[:4])}")

    # 3. Issue Guard Governance
    tmpl_dir = rdir / ".github" / "ISSUE_TEMPLATE"
    if slug == "task-hub":
        has_guard = tmpl_dir.is_dir() and len(list(tmpl_dir.glob("*.yml"))) >= 4
    elif slug == ".github":
        has_guard = True
    else:
        has_guard = tmpl_dir.is_dir() and any(tmpl_dir.iterdir())
    scores["issue_guard_governance"] = 10 if has_guard else 4
    if not has_guard:
        enhancements.append("Deploy standardized child-repo Bug-Only .github/ISSUE_TEMPLATE guard")

    # 4. Build Manifest, Lockfile & Automated Test Harness
    has_manifest = False
    has_tests = False
    pkg_json = rdir / "package.json"
    worker_pkg = rdir / "worker" / "package.json"
    gw_pkg = rdir / "gateway" / "package.json"
    gomod = rdir / "go.mod"
    idx_gomod = rdir / "indexer" / "go.mod"
    foundry = rdir / "foundry.toml"
    composer = rdir / "composer.json"
    unity_manifest = rdir / "Packages" / "manifest.json"

    for pjf in [pkg_json, worker_pkg, gw_pkg]:
        if pjf.is_file():
            has_manifest = True
            try:
                pjo = json.loads(pjf.read_text(encoding="utf-8"))
                scr = pjo.get("scripts") or {}
                if scr.get("test") and "no test specified" not in str(scr.get("test")).lower():
                    has_tests = True
            except Exception:
                defects.append(f"Malformed JSON in {pjf.relative_to(rdir).as_posix()}")

    for gmf in [gomod, idx_gomod]:
        if gmf.is_file():
            has_manifest = True
            if list(gmf.parent.rglob("*_test.go")):
                has_tests = True

    if foundry.is_file() or list(rdir.glob("contracts/**/*.sol")) or list(rdir.glob("src/**/*.sol")):
        has_manifest = True
        if list(rdir.rglob("*.t.sol")) or list(rdir.rglob("*.spec.ts")) or list(rdir.rglob("*.test.js")):
            has_tests = True

    if composer.is_file():
        has_manifest = True
        if (rdir / "tests").is_dir() and list((rdir / "tests").rglob("*Test.php")):
            has_tests = True

    if unity_manifest.is_file() or (rdir / "ProjectSettings").is_dir():
        has_manifest = True
        if list(rdir.rglob("*Tests*.cs")) or list(rdir.rglob("*.asmdef")):
            has_tests = True

    if (rdir / "tests").is_dir() and (list((rdir / "tests").rglob("test_*.py")) or list((rdir / "tests").rglob("*.test.mjs"))):
        has_manifest = True
        has_tests = True

    # Data/Spec/Asset repositories (e.g., repo-topology, executive-specs, geo-maps, assets-3d-models, ui-ux, .github)
    is_spec_or_asset_repo = slug in {".github", "repo-topology", "executive-specs", "geo-maps", "assets-3d-models", "ui-ux", "core-algorithms"}
    if is_spec_or_asset_repo and not has_manifest:
        has_manifest = any(rdir.glob("*.json")) or any(rdir.glob("**/*.md")) or any(rdir.glob("**/*.geojson"))
        has_tests = has_tests or (rdir / "tests").is_dir() or len(yml_files) > 0

    if has_manifest and has_tests:
        scores["build_and_test_harness"] = 20
    elif has_manifest:
        scores["build_and_test_harness"] = 11
        enhancements.append("Add executable unit/contract test suite wired into ci-actions auto-ci gate")
    else:
        scores["build_and_test_harness"] = 4
        defects.append("Missing standard build/package manifest and automated test suite")

    # 5. Cross-Repository Operational Contract Alignment
    connected_peers = sorted({
        (e.get("to") if e.get("from") == slug else e.get("from"))
        for e in topo_edges
        if e.get("from") == slug or e.get("to") == slug
    } - {None, ""})

    contract_ok = True
    if "Web3" in domain and slug not in {"blockchain-abi"}:
        if not shared_ctx.get("abi_bundle_ready"):
            contract_ok = False
            defects.append("Upstream blockchain-abi / shared-contracts 11-ABI registry missing")
        elif not list(rdir.rglob("*.sol")) and not list(rdir.rglob("*.json")):
            contract_ok = False
            enhancements.append("Align smart-contract artifacts & exported ABI verification with blockchain-abi")
    elif slug in {"web-nextjs", "app-reactjs", "sso-web", "shop-3d-web", "faqhub-web", "map-web", "admin-panel"}:
        # Check whether frontend repo consumes shared-sdk or i18n-engine or defines 7-locale routing
        pkg_txt = pkg_json.read_text(encoding="utf-8", errors="replace") if pkg_json.is_file() else ""
        if "@world-of-metarang/shared-sdk" not in pkg_txt and "i18n" not in pkg_txt.lower():
            enhancements.append("Wire @world-of-metarang/shared-sdk & canonical 7-locale i18n-engine dictionary sync")
            scores["cross_repo_contracts"] = 11
            contract_ok = None
    elif slug in {"core-microservices", "sso-core", "map-api", "shop-3d-api", "faqhub-api", "world-3d-server"}:
        if not list(rdir.rglob("*.proto")) and not list(rdir.rglob("*openapi*")):
            enhancements.append("Bind gRPC Protobuf / OpenAPI 3.1 service endpoints directly to shared-contracts")
            scores["cross_repo_contracts"] = 11
            contract_ok = None

    if contract_ok is True:
        scores["cross_repo_contracts"] = 15
    elif contract_ok is False:
        scores["cross_repo_contracts"] = 6

    # 6. Security & Supply-Chain Hygiene
    has_gitignore = (rdir / ".gitignore").is_file() or slug in {".github", "repo-topology", "executive-specs"}
    secret_hit = False
    for cfg_fp in list(rdir.glob("*.json"))[:10] + list(rdir.glob("*.toml"))[:5]:
        if cfg_fp.is_file() and cfg_fp.stat().st_size < 200_000:
            if SECRET_RE.search(cfg_fp.read_text(encoding="utf-8", errors="replace")):
                secret_hit = True
                break
    if secret_hit:
        scores["security_hygiene"] = 0
        defects.append("CRITICAL: Potential credential token pattern detected in root configuration file")
    elif has_gitignore:
        scores["security_hygiene"] = 10
    else:
        scores["security_hygiene"] = 6
        enhancements.append("Add standardized .gitignore excluding local secrets, .env, and build caches")

    # 7. AI Context (`GEMINI.md`) & Task Handoff (`docs/tasks/`)
    gemini_deployed = (rdir / "GEMINI.md").is_file()
    tasks_dir_ready = (rdir / "docs" / "tasks").is_dir()
    if gemini_deployed and tasks_dir_ready:
        scores["ai_context_handoff"] = 5
    elif gemini_deployed or tasks_dir_ready:
        scores["ai_context_handoff"] = 3
        enhancements.append("Deploy canonical GEMINI.md blueprint from task-hub/context/repos/ to repo root")
    else:
        scores["ai_context_handoff"] = 1
        enhancements.append("Distribute root GEMINI.md & initialize docs/tasks/ handoff directory")

    # 8. Multilingual 7-Language README.md & Schema.org Microdata Readiness
    readme_fp = (rdir / "profile" / "README.md") if (slug == ".github" and (rdir / "profile" / "README.md").is_file()) else (rdir / "README.md")
    has_en_readme = readme_fp.is_file() and readme_fp.stat().st_size > 200
    readme_txt = readme_fp.read_text(encoding="utf-8", errors="replace") if readme_fp.is_file() else ""
    has_microdata = 'itemtype="https://schema.org/SoftwareSourceCode"' in readme_txt
    extra_locales_found = [
        loc for loc in OFFICIAL_EXTRA_LOCALES
        if (rdir / "docs" / "i18n" / f"README.{loc}.md").is_file()
    ]
    total_locales = (1 if has_en_readme else 0) + len(extra_locales_found)
    if total_locales >= 7 and has_microdata:
        scores["readme_7lang_seo"] = 5
    elif has_en_readme:
        scores["readme_7lang_seo"] = 2
        enhancements.append(f"Upgrade README.md to 7-language docs/i18n/README.<locale>.md ({total_locales}/7) + Schema.org Microdata (EP-README-SYNC-00)")
    else:
        scores["readme_7lang_seo"] = 0
        defects.append("Missing substantive English root README.md (>200 bytes)")

    total_score = sum(scores.values())
    return {
        "repo_id": repo_meta["repo_id"],
        "repo_slug": slug,
        "domain_category": domain,
        "primary_stack": repo_meta["primary_stack"],
        "checked_out": True,
        "connected_peers_count": len(connected_peers),
        "workflows_count": len(yml_files),
        "unpinned_actions_count": len(unpinned_actions),
        "stability_score_pct": total_score,
        "scores": scores,
        "locales_synced": f"{total_locales}/7",
        "microdata_schema": has_microdata,
        "gemini_md_deployed": gemini_deployed,
        "defects": defects,
        "enhancements": enhancements,
    }


def build_domain_remediation_clusters(repo_results: list[dict], audit_version: str) -> list[dict]:
    by_domain = {}
    for r in repo_results:
        if r["defects"] or r["enhancements"]:
            by_domain.setdefault(r["domain_category"], []).append(r)

    clusters = []
    for idx, (dom, rlist) in enumerate(sorted(by_domain.items()), 1):
        rem_uid = f"MR-AUDIT-REM-{idx:02d}"
        defect_repos = [r for r in rlist if r["defects"]]
        avg_score = round(sum(r["stability_score_pct"] for r in rlist) / len(rlist), 1)
        clusters.append({
            "remediation_uid": rem_uid,
            "audit_version": audit_version,
            "domain_category": dom,
            "affected_repos": [r["repo_slug"] for r in rlist],
            "defect_repos_count": len(defect_repos),
            "total_defects": sum(len(r["defects"]) for r in rlist),
            "total_enhancements": sum(len(r["enhancements"]) for r in rlist),
            "cluster_avg_score_pct": avg_score,
            "recommended_tier": "L4-architect" if len(defect_repos) >= 2 else "L3-advanced",
            "recommended_base_score": 1900 if len(defect_repos) >= 2 else 950,
            "per_repo_findings": [
                {
                    "repo_slug": r["repo_slug"],
                    "score_pct": r["stability_score_pct"],
                    "defects": r["defects"],
                    "enhancements": r["enhancements"],
                }
                for r in rlist
            ],
        })
    return clusters


def run_full_org_audit(audit_version: str = DEFAULT_AUDIT_VERSION) -> dict:
    registry = load_registry()
    topo_edges = load_topology_edges()
    shared_ctx = {
        "abi_bundle_ready": (ORG_BASE / "shared-contracts" / "abi").is_dir() or (ORG_BASE / "blockchain-abi").is_dir(),
        "i18n_7lang_ready": (ORG_BASE / "i18n-engine").is_dir(),
    }

    results = [
        audit_single_repo_directory(rm, ORG_BASE / rm["slug"], topo_edges, shared_ctx)
        for rm in registry
    ]
    clusters = build_domain_remediation_clusters(results, audit_version)

    scores_all = [r["stability_score_pct"] for r in results]
    avg_org_score = round(sum(scores_all) / max(1, len(scores_all)), 1)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = {
        "schema_version": "1.0.0",
        "audit_version": audit_version,
        "generated_at": now_iso,
        "orchestrator": "WORLD-OF-METARANG/task-hub",
        "total_repositories": len(results),
        "total_checks_executed": len(results) * len(RUBRIC_WEIGHTS),
        "organization_avg_stability_pct": avg_org_score,
        "total_defects_detected": sum(len(r["defects"]) for r in results),
        "total_enhancements_proposed": sum(len(r["enhancements"]) for r in results),
        "remediation_clusters_count": len(clusters),
        "repositories": results,
        "remediation_clusters": clusters,
    }

    (ROOT / "ledger" / "org-39-repo-audit-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    md_rows = [
        f"# WORLD-OF-METARANG — 39-Repository Automated Audit Report (`{audit_version}`)",
        "",
        f"- **Generated At:** `{now_iso}`",
        f"- **Repositories Audited:** `{len(results)} / 39` (`{len(results) * len(RUBRIC_WEIGHTS)}` automated rubric checks)",
        f"- **Organization Mean Readiness & Stability:** **`{avg_org_score}%`**",
        f"- **Actionable Defects Detected:** `{report['total_defects_detected']}` | **Enhancement Proposals:** `{report['total_enhancements_proposed']}`",
        "",
        "| ID | Repository | Domain | Score | CI/SHA | Tests | Contracts | GEMINI.md | Locales | Defects / Enhancements |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in results:
        sc = r["scores"]
        ci_ok = "PASS" if (sc["ci_workflow_gates"] == 20 and sc["action_sha_pinning"] == 15) else "WARN"
        tst_ok = "PASS" if sc["build_and_test_harness"] == 20 else "GAP"
        cnt_ok = "PASS" if sc["cross_repo_contracts"] == 15 else "SYNC"
        gem_ok = "YES" if r["gemini_md_deployed"] else "STAGED"
        note = "; ".join((r["defects"] + r["enhancements"])[:2]) or "Verified baseline compliant"
        md_rows.append(
            f"| `{r['repo_id']}` | `WORLD-OF-METARANG/{r['repo_slug']}` | {r['domain_category']} | **{r['stability_score_pct']}%** | `{ci_ok}` | `{tst_ok}` | `{cnt_ok}` | `{gem_ok}` | `{r['locales_synced']}` | {note} |"
        )
    (ROOT / "docs" / "audits" / f"{audit_version}.md").write_text("\n".join(md_rows) + "\n", encoding="utf-8", newline="\n")
    return report


def validate_committed_report() -> dict:
    fp = ROOT / "ledger" / "org-39-repo-audit-report.json"
    if not fp.is_file():
        raise FileNotFoundError("Missing ledger/org-39-repo-audit-report.json")
    rep = json.loads(fp.read_text(encoding="utf-8"))
    if rep.get("total_repositories") != 39 or len(rep.get("repositories", [])) != 39:
        raise ValueError(f"Expected 39 audited repositories, got {rep.get('total_repositories')}")
    return rep


def main() -> int:
    parser = argparse.ArgumentParser(description="Run or validate 39-repo automated organization audit")
    parser.add_argument("--validate-only", action="store_true", help="Validate committed audit JSON without requiring sibling checkouts")
    parser.add_argument("--audit-version", default=DEFAULT_AUDIT_VERSION)
    args = parser.parse_args()

    if args.validate_only:
        rep = validate_committed_report()
        print(f"[AUDIT-VALIDATED] {rep['audit_version']} | repos={rep['total_repositories']} | avg={rep['organization_avg_stability_pct']}%")
        return 0

    rep = run_full_org_audit(args.audit_version)
    print(
        f"[AUDIT-COMPLETED] {rep['audit_version']} | repos={rep['total_repositories']}/39 | "
        f"checks={rep['total_checks_executed']} | avg_stability={rep['organization_avg_stability_pct']}% | "
        f"defects={rep['total_defects_detected']} | enhancements={rep['total_enhancements_proposed']} | "
        f"clusters={rep['remediation_clusters_count']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
