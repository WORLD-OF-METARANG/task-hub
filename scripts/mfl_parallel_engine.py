#!/usr/bin/env python3
"""
MR-GOV-DYNAMIC-N-01 — Technology-Weighted Parallel Extraction Engine (`scripts/mfl_parallel_engine.py`).

Executes concurrently across all N active repositories (40 -> 500+) from `schema/repo-registry.json`,
grouped by technology cluster weight w_k = (N_k / N) * 100%:
  1. Records real wall-clock parallel execution telemetry in `ledger/parallel-telemetry-repos.json`
     (T_parallel(N) vs 10 min/repo sequential baseline, effective ratio R_eff(N) vs inverse target 100/N%,
      and N=500 horizontal-scaling projection).
  2. Populates `ledger/historical-deliveries.json` (100% merged PRs, 50% direct pushes with explicit
     raw vs awarded XP formulas, zero double-counting against `ledger/verified-completions.json`).
  3. Populates `ledger/accountability-log.json` (`CRITICAL: -800`, `HIGH: -400`, `MEDIUM: -150`,
     33% Preview Miss shared liability, distinct-feature repeat escalation 1.0x/1.5x/2.25x/3.5x)
     and `ledger/org-forensic-issues-manifest.json` (100% of discovered forensic bugs across all N repos,
     held with `governance_hold: true` pending architect sign-off).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ORG_BASE = ROOT.parent
ORG = "WORLD-OF-METARANG"


def _load_mfl_pool_buckets() -> dict[str, Any]:
    fp = ROOT / "schema" / "repo-domain-metadata.json"
    return dict(json.loads(fp.read_text(encoding="utf-8")).get("mfl_pool_buckets", {})) if fp.is_file() else {}


_MFL_BUCKETS = _load_mfl_pool_buckets()

BOT_LOGINS = {
    "actions-user",
    "cursoragent",
    "dependabot",
    "dependabot[bot]",
    "github-actions",
    "github-actions[bot]",
    "world-of-metarang-governance-app",
    "world-of-metarang-governance-app[bot]",
    "semantic-release-bot",
    "metarang-bot",
    "copilot",
    "web-flow",
}

SEVERITY_BASE_PENALTY = {"CRITICAL": -800.0, "HIGH": -400.0, "MEDIUM": -150.0}
TIER_BASE_XP = {"L1": 150.0, "L2": 350.0, "L3": 700.0, "L4": 1200.0}
PR_NUM_IN_SUBJECT_RE = re.compile(r"\(#(\d+)\)")
MERGE_PR_SUBJECT_RE = re.compile(r"^Merge pull request #(\d+)\b", re.IGNORECASE)
FILE_PATH_RE = re.compile(r"([A-Za-z0-9_.\-/]+\.(?:ts|tsx|js|jsx|mjs|cjs|py|go|php|sol|cs|yml|yaml|json|toml|sh|md|proto|sql))")
VALID_CID_RE = re.compile(r"^HM-\d{4,10}$")

# Canonical technology cluster definitions for w_k = N_k / N * 100%
TECH_CLUSTER_META = {
    "frontend-node-ts": "Frontend & Web Portals (Next.js / React / TypeScript / UI-UX)",
    "governance-ci-specs": "Governance, DevSecOps & Declarative Specs (CI / Audit / Topology / Media)",
    "web3-solidity-defi": "Blockchain, Smart Contracts, DeFi & DAO (Solidity / Foundry / Hardhat)",
    "backend-go-php": "Backend Microservices & APIs (Go / gRPC / PHP Laravel)",
    "spatial-3d-unity-gis": "3D Spatial Worlds, Unity 6 & Geospatial GIS (C# / Node / GeoJSON)",
    "edge-workers-ai-mcp": "Edge Workers, AI/MCP & Code Intelligence (Cloudflare Workers / Python / Go AST)",
}


def to_persian_digits(text: str) -> str:
    return str(text).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def is_bot_actor(login: str, email: str = "", name: str = "") -> bool:
    low = str(login or "").strip().lower().lstrip("@")
    em = str(email or "").strip().lower()
    nm = str(name or "").strip().lower()
    if not low and not em and not nm:
        return True
    if low in BOT_LOGINS or low.endswith("[bot]") or low.endswith("-bot"):
        return True
    if "[bot]" in em or "noreply@github.com" in em and ("bot" in em or "action" in em):
        return True
    if "governance-app" in nm or "github-actions" in nm or "dependabot" in nm:
        return True
    return False


def classify_tech_cluster(repo: dict[str, Any]) -> str:
    slug = str(repo.get("name") or repo.get("repo_slug") or "").strip().lower()
    ci_prof = str(repo.get("ci_profile") or "").lower()
    branch = str(repo.get("science_branch") or "").lower()
    layer = str(repo.get("layer") or "").lower()

    if slug in set(_MFL_BUCKETS.get("edge_ai_security", [])):
        return "edge-workers-ai-mcp"
    if slug in set(_MFL_BUCKETS.get("constitutional_governance", [])):
        return "governance-ci-specs"
    if branch == "blockchain-cryptography" or "solidity" in ci_prof or "foundry" in ci_prof or slug in set(_MFL_BUCKETS.get("blockchain_extra", [])):
        return "web3-solidity-defi"
    if branch == "3d-spatial-unity" or slug in set(_MFL_BUCKETS.get("spatial_3d_extra", [])):
        return "spatial-3d-unity-gis"
    if branch == "backend-distributed" or "go" in ci_prof or "php" in ci_prof or "laravel" in ci_prof or slug in set(_MFL_BUCKETS.get("backend_extra", [])):
        return "backend-go-php"
    if branch in {"frontend-engineering", "shared-client-runtime-sdk", "ui-ux-design-systems"} or "node" in ci_prof or "next" in ci_prof:
        return "frontend-node-ts"
    if layer == "edge":
        return "edge-workers-ai-mcp"
    return "governance-ci-specs"


def repeat_multiplier(occ: int) -> float:
    if occ <= 1:
        return 1.0
    if occ == 2:
        return 1.5
    if occ == 3:
        return 2.25
    return 3.5


def classify_delivery_tier(title: str, commit_count: int = 1, loc_changed: int = 0) -> str:
    t = str(title or "").lower()
    if loc_changed >= 1500 or commit_count >= 12 or any(k in t for k in ("architect", "breaking", "feat!", "migration", "rewrite", "v2", "v3", "sso", "multisig", "foundry", "mcp", "audit-engine", "monorepo")):
        return "L4"
    if loc_changed >= 400 or commit_count >= 5 or t.startswith(("feat", "security", "sec(", "perf")):
        return "L3"
    if loc_changed >= 80 or commit_count >= 2 or t.startswith(("fix", "refactor", "test", "ci", "build")):
        return "L2"
    return "L1"


PRE_AUDIT_WAVE_CUTOFF_ISO = "2026-12-19T23:59:59Z"

PRE_MIGRATION_IMPORT_SUBJECT_RE = re.compile(
    r"(?:"
    r"^initial\s+(?:release|commit)\b|"
    r"^migrated\s+from\b|"
    r"^extract\s+unchanged\b|"
    r"^set\s+up\s+a\s+fresh\b|"
    r"^base\s+build\b|"
    r"^add\s+files\s+via\s+upload\b|"
    r"\bfiles\s+via\s+upload\b|"
    r"^add\s+new\s+files\b|"
    r"^add\s+files$|"
    r"^implement\s+go\s+api\s+and\s+next\.js\s+frontend\s+for\s+sso\b|"
    r"^update\s+and\s+rename\s+.+\.txt\s+to\s+.+\.sol\b"
    r")",
    re.IGNORECASE,
)

SINGLE_WAVE_BOOTSTRAP_SUBJECT_RE = re.compile(
    r"(?:"
    r"\bbootstrap\b|"
    r"\binitialize\b|"
    r"^feat\((?:hub|router|org|topology|graph|contracts|sdk|audit-engine|security|i18n|abi|seo-geo)\):|"
    r"^chore(?:\([a-z0-9_-]+\))?:\s*(?:bootstrap|snapshot|install)\b|"
    r"^ci\(governance\):\s*install\b|"
    r"^add\s+(?:core\s+functionality|initial\s+configuration)\b|"
    r"^revise\s+readme\.md\b"
    r")",
    re.IGNORECASE,
)


EXCLUDED_MIGRATION_BOOTSTRAP_MERGE_RE = re.compile(
    r"(?:"
    r"^Merge\s+pull\s+request\s+#\d+\b|"
    r"^Merge\s+(?:branch|remote-tracking\s+branch)\b|"
    r"^(?:Create|Add|Revise)\s+README\.md\b|"
    r"\bMR-AUDIT-02-REPO-BOOTSTRAP\b|"
    r"\bMR-README-00-INTEL-MESH\b|"
    r"\bMR-INFRA-(?:03-CI|07-CONTRACTS|10-MEDIA-BALE)\b|"
    r"\b(?:bootstrap|initialize|migrate)\b|"
    r"\barchive\s+8-branch\b|"
    r"^Add\s+(?:initial\s+configuration|core\s+functionality)\b|"
    r"^ci\((?:governance|core)\):\s*(?:install|sync)\b|"
    r"^(?:chore|feat)\(topology\):\s*(?:snapshot|analyze)\s+first\s+\d+\s+repos\b|"
    r"^feat\((?:contracts|sdk|graph)\):.*\(#1\)\s*$"
    r")",
    re.IGNORECASE,
)


def is_excluded_migration_bootstrap_or_merge_commit(subject: str) -> bool:
    """GAP-GOV-013: Exclude pure org-migration, initial repo-bootstrap/archive,
    merge commits, and initial README creation commits from personal author blame penalties.
    """
    sub = str(subject or "").strip()
    if not sub:
        return False
    return EXCLUDED_MIGRATION_BOOTSTRAP_MERGE_RE.search(sub) is not None


def is_pre_migration_or_bulk_import_commit(subject: str, loc: str = "") -> bool:
    """Detect wholesale legacy repo migration / initial monorepo import commits.

    Defects present in pre-existing legacy codebases imported during the
    iranpsc -> WORLD-OF-METARANG transfer are classified as PRE_MIGRATION_BASELINE
    so the importer is not falsely penalized with personal -XP.
    """
    sub = str(subject or "").strip()
    if not sub:
        return False
    return (
        PRE_MIGRATION_IMPORT_SUBJECT_RE.search(sub) is not None
        or is_excluded_migration_bootstrap_or_merge_commit(sub)
    )


def is_single_wave_template_or_bootstrap(
    subject: str, category: str, location: str, authored_at: str
) -> bool:
    """Rule 5 Enforcement: detect pre-audit single-wave template or initial scaffold rollouts.

    Identical template rollouts (e.g., metarang-core.yml across 35 repos) or
    founding bootstrap commits authored prior to AUDIT-v2026.12.19-R3 discovery
    count as non-escalating (1.0x) single-wave incidents rather than compounding
    1.5x -> 2.25x -> 3.5x across repositories.
    """
    sub = str(subject or "").strip()
    loc_low = str(location or "").lower()
    dt = str(authored_at or "").strip()
    is_pre_audit = (not dt) or (dt <= PRE_AUDIT_WAVE_CUTOFF_ISO)
    if not is_pre_audit:
        return False
    if category == "ci-workflow-governance-defect" or ".github/workflows/" in loc_low or "metarang-core.yml" in loc_low:
        return True
    if SINGLE_WAVE_BOOTSTRAP_SUBJECT_RE.search(sub):
        return True
    return False


def normalize_finding_category(finding: dict[str, Any]) -> str:
    text = " ".join(
        str(finding.get(k) or "")
        for k in ("id", "title", "detail", "summary", "description", "location")
    ).lower()
    if any(k in text for k in ("xss", "innerhtml", "dangerouslysetinnerhtml", "script", "html attribute", "stored xss", "microdata")):
        return "xss-or-html-injection"
    if any(k in text for k in ("sql", "fts5", "cypher", "command injection", "path traversal", "ssrf", "eval(")):
        return "injection-or-traversal"
    if any(k in text for k in ("unauthenticated", "fail-open", "auth", "jwt", "jwks", "bypass", "rbac", "cors", "csrf", "hmac", "constant-time", "timing", "oauth")):
        return "auth-or-access-control"
    if any(k in text for k in ("secret", "token", "key", "password", "dump", ".env", "credential", "private key")):
        return "secret-or-credential-exposure"
    if any(k in text for k in ("workflow", "metarang-core", "gemini_api_key", "ai-spec-gate", "actions", "permissions", "ci-actions", "codeowners")):
        return "ci-workflow-governance-defect"
    if any(k in text for k in ("reentrancy", "overflow", "solidity", "erc20", "erc721", "uniswap", "slippage", "oracle", "dao", "mint", "burn")):
        return "smart-contract-security"
    if any(k in text for k in ("rate limit", "dos", "unbounded", "memory", "o(n", "recursive", "cycle", "timeout", "lock", "kv write", "quota")):
        return "dos-or-resource-exhaustion"
    if any(k in text for k in ("sha1", "md5", "crypto", "tls", "http://", "mtls", "0-rtt", "hsts", "csp", "caddyfile")):
        return "cryptography-or-transport-security"
    if any(k in text for k in ("schema", "contract", "drift", "proto", "abi", "mismatch", "registry", "rpc")):
        return "contract-or-schema-drift"
    if any(k in text for k in ("i18n", "rtl", "locale", "translation", "svg", "flag")):
        return "i18n-or-localization-parity"
    if any(k in text for k in (".pyc", "unpinned", "dependency", "npm", "composer", "requirements.txt", "lockfile")):
        return "supply-chain-or-build-hygiene"
    return "code-quality-or-governance"


def gh_api_paged(endpoint: str, max_pages: int = 5) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    sep = "&" if "?" in endpoint else "?"
    for page in range(1, max_pages + 1):
        res = subprocess.run(
            ["gh", "api", f"{endpoint}{sep}per_page=100&page={page}"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0 or not res.stdout.strip():
            break
        try:
            batch = json.loads(res.stdout)
        except Exception:
            break
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def find_repo_technical_analysis(slug: str) -> tuple[dict[str, Any] | None, str]:
    cat_root = ORG_BASE / _MFL_BUCKETS.get("audit_repo", "") / "catalog"
    for fp in cat_root.rglob("technical-analysis.json"):
        if fp.parent.name == slug:
            try:
                rel_dossier = str((fp.parent / "FORENSIC_DOSSIER.md").relative_to(ORG_BASE / _MFL_BUCKETS.get("audit_repo", "")))
                return json.loads(fp.read_text(encoding="utf-8")), f"WORLD-OF-METARANG/audit-engine/{rel_dossier}"
            except Exception:
                return None, ""
    return None, ""


def extract_single_repo(
    repo_entry: dict[str, Any],
    live_pr_keys: set[tuple[str, int]],
    login_to_cid: dict[str, str],
    preserve_pilot_repo: str = _MFL_BUCKETS.get("default_pilot_repo", ""),
    offline: bool = False,
) -> dict[str, Any]:
    """Worker routine extracting historical deliveries & forensic findings for a single repository."""
    t0 = time.perf_counter()
    slug = str(repo_entry.get("name") or repo_entry.get("repo_slug") or "").strip()
    branch = str(repo_entry.get("science_branch") or "devops-cybersecurity").strip()
    cluster = classify_tech_cluster(repo_entry)
    rdir = ORG_BASE / slug

    deliveries: list[dict[str, Any]] = []
    pr_by_num: dict[int, dict[str, Any]] = {}
    pr_merge_shas: set[str] = set()
    email_to_login: dict[str, str] = {}
    name_to_login: dict[str, str] = {}
    latest_human_login = "hosseinqadiri"
    latest_human_sha = ""
    latest_human_date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    latest_human_subject = ""

    # 1. Fetch real GitHub PRs and commits (or local git fallback in offline mode)
    gh_prs: list[dict[str, Any]] = []
    gh_commits: list[dict[str, Any]] = []
    if not offline:
        gh_prs = gh_api_paged(f"repos/{ORG}/{slug}/pulls?state=closed&sort=created&direction=asc", max_pages=5)
        gh_commits = gh_api_paged(f"repos/{ORG}/{slug}/commits?sha=main", max_pages=5)

    for c in gh_commits:
        sha = str(c.get("sha") or "")
        author_obj = c.get("author") or {}
        committer_obj = c.get("committer") or {}
        git_author = (c.get("commit") or {}).get("author") or {}
        login = str(author_obj.get("login") or "").strip()
        email = str(git_author.get("email") or "").strip().lower()
        name = str(git_author.get("name") or "").strip().lower()
        if login and not is_bot_actor(login, email, name):
            if email:
                email_to_login[email] = login
            if name:
                name_to_login[name] = login
            if not latest_human_sha:
                latest_human_login = login
                latest_human_sha = sha
                latest_human_date = str(git_author.get("date") or latest_human_date)
                latest_human_subject = str((c.get("commit") or {}).get("message") or "").splitlines()[0]
        elif committer_obj.get("login") and not is_bot_actor(str(committer_obj.get("login"))):
            if not latest_human_sha:
                latest_human_login = str(committer_obj.get("login"))
                latest_human_sha = sha

    # Index merged PRs
    repo_prefix = re.sub(r"[^A-Z0-9]", "", slug.upper())[:8] or "REPO"
    pr_counter = 0
    for pr in gh_prs:
        if not pr.get("merged_at"):
            continue
        pnum = int(pr["number"])
        user_login = str((pr.get("user") or {}).get("login") or "").strip()
        msha = str(pr.get("merge_commit_sha") or "")
        if msha:
            pr_merge_shas.add(msha)
        pr_by_num[pnum] = {
            "number": pnum,
            "author": user_login,
            "merged_at": str(pr.get("merged_at") or ""),
            "title": str(pr.get("title") or ""),
            "merge_commit_sha": msha,
            "html_url": str(pr.get("html_url") or f"https://github.com/{ORG}/{slug}/pull/{pnum}"),
        }
        if slug == preserve_pilot_repo:
            continue
        if is_bot_actor(user_login):
            continue
        if (slug.lower(), pnum) in live_pr_keys:
            continue
        pr_counter += 1
        title = str(pr.get("title") or f"PR #{pnum}")
        tier = classify_delivery_tier(title, commit_count=1, loc_changed=0)
        base_xp = TIER_BASE_XP[tier]
        awarded_xp = round(base_xp * 1.0, 1)
        cid = login_to_cid.get(user_login.lower(), "PENDING_CITIZEN_ID")
        deliveries.append({
            "delivery_uid": f"HIST-{repo_prefix}-PR-{pnum:04d}",
            "source_status": "Historical-Verified",
            "target_repo": slug,
            "science_branch": branch,
            "github": user_login,
            "citizen_id": cid,
            "delivery_mode": "merged_pr",
            "pr_number": pnum,
            "pr_url": pr_by_num[pnum]["html_url"],
            "commit_shas": [msha] if msha else [],
            "merged_at": pr_by_num[pnum]["merged_at"],
            "title": title[:160],
            "tier": tier,
            "loc_changed": 0,
            "files_changed": 0,
            "base_xp": base_xp,
            "delivery_multiplier": 1.0,
            "awarded_xp": awarded_xp,
            "xp_formula_en": f"100% of {int(base_xp):,} XP → +{awarded_xp:,.1f} XP (Merged PR)",
            "xp_formula_fa": f"۱۰۰٪ از {to_persian_digits(f'{int(base_xp):,}')} امتیاز پایه ← +{to_persian_digits(f'{awarded_xp:,.1f}')} XP (PR مرج‌شده)",
        })

    # Group direct pushes on main by (github_login, UTC date) so multi-commit direct-push bursts form logical deliveries
    if slug != preserve_pilot_repo:
        dp_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for c in gh_commits:
            sha = str(c.get("sha") or "")
            if sha in pr_merge_shas:
                continue
            parents = c.get("parents") or []
            if len(parents) > 1:
                continue
            msg = str((c.get("commit") or {}).get("message") or "").splitlines()[0]
            if MERGE_PR_SUBJECT_RE.match(msg):
                continue
            m_pr = PR_NUM_IN_SUBJECT_RE.search(msg)
            if m_pr and int(m_pr.group(1)) in pr_by_num:
                continue
            if m_pr and (slug.lower(), int(m_pr.group(1))) in live_pr_keys:
                continue
            git_author = (c.get("commit") or {}).get("author") or {}
            email = str(git_author.get("email") or "").strip().lower()
            aname = str(git_author.get("name") or "").strip()
            login = str((c.get("author") or {}).get("login") or "").strip()
            if not login:
                login = email_to_login.get(email) or name_to_login.get(aname.lower()) or ""
            if not login or is_bot_actor(login, email, aname):
                continue
            # Also skip automated governance bot commit subjects
            if msg.startswith(("chore(hub):", "chore(media-queue):", "chore(ledger):", "docs(eval):", "chore(release):", "chore(audit): auto-sync")):
                continue
            date_iso = str(git_author.get("date") or "")
            day_key = date_iso[:10] if len(date_iso) >= 10 else "unknown"
            dp_groups[(login, day_key)].append({
                "sha": sha,
                "date": date_iso,
                "subject": msg,
            })

        dp_idx = 0
        for (login, day_key), commits_in_day in sorted(dp_groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            dp_idx += 1
            first_c = commits_in_day[0]
            shas = [x["sha"] for x in commits_in_day]
            title = first_c["subject"] if len(commits_in_day) == 1 else f"{first_c['subject']} (+{len(commits_in_day)-1} commits on {day_key})"
            tier = classify_delivery_tier(first_c["subject"], commit_count=len(commits_in_day), loc_changed=0)
            base_xp = TIER_BASE_XP[tier]
            awarded_xp = round(base_xp * 0.5, 1)
            cid = login_to_cid.get(login.lower(), "PENDING_CITIZEN_ID")
            deliveries.append({
                "delivery_uid": f"HIST-{repo_prefix}-DP-{dp_idx:04d}",
                "source_status": "Historical-Verified",
                "target_repo": slug,
                "science_branch": branch,
                "github": login,
                "citizen_id": cid,
                "delivery_mode": "direct_push",
                "pr_number": None,
                "pr_url": f"https://github.com/{ORG}/{slug}/commit/{first_c['sha']}",
                "commit_shas": shas,
                "commit_count": len(shas),
                "merged_at": first_c["date"],
                "title": title[:160],
                "tier": tier,
                "loc_changed": 0,
                "files_changed": 0,
                "base_xp": base_xp,
                "delivery_multiplier": 0.5,
                "awarded_xp": awarded_xp,
                "xp_formula_en": f"50% of {int(base_xp):,} XP → +{awarded_xp:,.1f} XP (Direct Push)",
                "xp_formula_fa": f"۵۰٪ از {to_persian_digits(f'{int(base_xp):,}')} امتیاز پایه ← +{to_persian_digits(f'{awarded_xp:,.1f}')} XP (پوش مستقیم)",
            })

    # 2. Extract forensic findings from audit-engine/catalog/.../technical-analysis.json & attribute via local git + PR metadata
    ta_doc, dossier_ref = find_repo_technical_analysis(slug)
    raw_findings = (ta_doc or {}).get("security_and_ci_findings") or []
    baseline_sha = str((ta_doc or {}).get("baseline_commit_sha") or latest_human_sha or "")
    findings_out: list[dict[str, Any]] = []

    # Map commit sha -> committer login for 33% Preview Miss verification
    commit_committer_login: dict[str, str] = {}
    commit_author_login: dict[str, str] = {}
    for c in gh_commits:
        s = str(c.get("sha") or "")
        al = str((c.get("author") or {}).get("login") or "")
        cl = str((c.get("committer") or {}).get("login") or "")
        if s and al:
            commit_author_login[s] = al
        if s and cl:
            commit_committer_login[s] = cl

    for idx_f, f in enumerate(raw_findings, start=1):
        fid = str(f.get("id") or f"SEC-{repo_prefix}-{idx_f:02d}").strip()
        sev = str(f.get("severity") or "MEDIUM").strip().upper()
        if sev not in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
            sev = "MEDIUM"
        loc = str(f.get("location") or "repository-root").strip()
        ftitle = str(f.get("title") or fid).strip()
        fdetail = str(f.get("detail") or ftitle).strip()
        category = normalize_finding_category(f)

        # Resolve introducing commit & human author via full GitHub file history (avoiding shallow-clone bias)
        anchor_files = FILE_PATH_RE.findall(loc)
        loc_low = loc.lower()
        title_low = ftitle.lower()
        is_org_debt_or_missing = (
            "missing " in loc_low
            or "repository root" in loc_low
            or "omits " in title_low
            or not anchor_files
            or all(af.lower().endswith((".md", ".dna.json")) for af in anchor_files)
        )
        intro_sha = ""
        intro_author_login = ""
        intro_email = ""
        intro_name = ""
        intro_date = latest_human_date
        intro_subject = ""
        intro_pr_num = None
        reviewer_login = ""

        if not is_org_debt_or_missing:
            for af in anchor_files[:2]:
                clean_af = af.lstrip("./")
                if not (rdir / clean_af).exists():
                    continue
                # Prefer full GitHub commit history for this specific path when online (handles shallow local clones!)
                if not offline:
                    res_c = subprocess.run(
                        ["gh", "api", f"repos/{ORG}/{slug}/commits?path={clean_af}&per_page=50"],
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )
                    if res_c.returncode == 0 and res_c.stdout.strip():
                        try:
                            path_commits = json.loads(res_c.stdout)
                        except Exception:
                            path_commits = []
                        if isinstance(path_commits, list) and path_commits:
                            # Walk from oldest commit (originator of the file/code) forward to first non-bot human
                            for pc in reversed(path_commits):
                                c_sha = str(pc.get("sha") or "")
                                ga = (pc.get("commit") or {}).get("author") or {}
                                c_em = str(ga.get("email") or "").strip().lower()
                                c_nm = str(ga.get("name") or "").strip()
                                c_dt = str(ga.get("date") or "")
                                c_sub = str((pc.get("commit") or {}).get("message") or "").splitlines()[0]
                                cand_login = str((pc.get("author") or {}).get("login") or "").strip()
                                if not cand_login:
                                    cand_login = email_to_login.get(c_em) or name_to_login.get(c_nm.lower()) or ""
                                if not cand_login and "@users.noreply.github.com" in c_em:
                                    cand_login = c_em.split("@")[0].split("+")[-1]
                                if cand_login and not is_bot_actor(cand_login, c_em, c_nm):
                                    intro_sha = c_sha
                                    intro_author_login = cand_login
                                    intro_email = c_em
                                    intro_name = c_nm
                                    intro_date = c_dt
                                    intro_subject = c_sub
                                    break
                            if intro_sha:
                                break
                if not intro_sha and (rdir / ".git").is_dir():
                    gl = subprocess.run(
                        ["git", "-C", str(rdir), "log", "--reverse", "--format=%H|%ae|%an|%aI|%s", "-n", "5", "--", clean_af],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    if gl.returncode == 0 and gl.stdout.strip():
                        for line in gl.stdout.strip().splitlines():
                            parts = line.split("|", 4)
                            if len(parts) != 5:
                                continue
                            c_sha, c_em, c_nm, c_dt, c_sub = parts
                            cand_login = commit_author_login.get(c_sha) or email_to_login.get(c_em.lower()) or name_to_login.get(c_nm.lower()) or ""
                            if not cand_login and "@users.noreply.github.com" in c_em.lower():
                                cand_login = c_em.split("@")[0].split("+")[-1]
                            if cand_login and not is_bot_actor(cand_login, c_em, c_nm):
                                intro_sha = c_sha
                                intro_author_login = cand_login
                                intro_email = c_em
                                intro_name = c_nm
                                intro_date = c_dt
                                intro_subject = c_sub
                                break
                        if intro_sha:
                            break

        if intro_subject:
            m_pr = PR_NUM_IN_SUBJECT_RE.search(intro_subject) or MERGE_PR_SUBJECT_RE.match(intro_subject)
            if m_pr:
                intro_pr_num = int(m_pr.group(1))
                pr_meta = pr_by_num.get(intro_pr_num)
                if pr_meta and pr_meta.get("author") and not is_bot_actor(pr_meta["author"]):
                    intro_author_login = pr_meta["author"]
                # Check if merged by a distinct human reviewer via committer on merge commit
                if pr_meta and pr_meta.get("merge_commit_sha"):
                    merger = commit_committer_login.get(pr_meta["merge_commit_sha"], "")
                    if merger and not is_bot_actor(merger) and merger.lower() != intro_author_login.lower():
                        reviewer_login = merger

        findings_out.append({
            "repo_slug": slug,
            "science_branch": branch,
            "finding_id": fid,
            "severity": sev,
            "category": category,
            "location": loc,
            "title": ftitle,
            "detail": fdetail,
            "baseline_commit_sha": baseline_sha,
            "dossier_ref": dossier_ref,
            "introducing_sha": intro_sha,
            "introducing_pr_number": intro_pr_num,
            "introducing_date": intro_date,
            "introducing_subject": intro_subject,
            "responsible_login": intro_author_login,
            "responsible_email": intro_email,
            "responsible_name": intro_name,
            "preview_miss_reviewer_login": reviewer_login,
            "personal_penalty_eligible": bool(intro_author_login) and not is_org_debt_or_missing,
        })

    elapsed_sec = round(time.perf_counter() - t0, 3)
    return {
        "slug": slug,
        "science_branch": branch,
        "cluster": cluster,
        "elapsed_sec": elapsed_sec,
        "deliveries": deliveries,
        "findings": findings_out,
        "prs_scanned": len(pr_by_num),
        "commits_scanned": len(gh_commits),
    }


def run_parallel_extraction(max_workers: int = 12, offline: bool = False) -> dict[str, Any]:
    wall_start = time.perf_counter()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    registry = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
    repos = [r for r in registry.get("repositories", []) if str(r.get("status", "active")).lower() not in {"archived", "retired"}]
    n_repos = len(repos)

    # Load verified-completions.json for zero double-counting and claimed Citizen-ID resolution
    vc_doc = json.loads((ROOT / "ledger" / "verified-completions.json").read_text(encoding="utf-8"))
    live_pr_keys: set[tuple[str, int]] = set()
    login_to_cid: dict[str, str] = {}
    for c in vc_doc.get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = str(c.get("github") or "").strip().lstrip("@")
        if gh and VALID_CID_RE.fullmatch(cid) and cid.upper() != "HM-0000000":
            login_to_cid[gh.lower()] = cid
        m = re.search(r"/pull/(\d+)", str(c.get("pr_url") or ""), flags=re.IGNORECASE)
        if m:
            clean_r = re.sub(r"^WORLD-OF-METARANG/", "", str(c.get("target_repo") or ""), flags=re.IGNORECASE).strip().lower()
            live_pr_keys.add((clean_r, int(m.group(1))))

    # Preserve verified pilot records for web-nextjs & sso-core verbatim
    existing_hist = json.loads((ROOT / "ledger" / "historical-deliveries.json").read_text(encoding="utf-8"))
    preserved_wn_deliveries = [d for d in existing_hist.get("deliveries", []) if str(d.get("target_repo") or "").lower() == _MFL_BUCKETS.get("default_pilot_repo", "")]

    existing_acc = json.loads((ROOT / "ledger" / "accountability-log.json").read_text(encoding="utf-8"))
    preserved_acc_records = [
        r for r in existing_acc.get("records", [])
        if str(r.get("incident_id") or "").startswith(("INC-2026-001", "INC-2026-WN-"))
    ]

    pilot_manifest_fp = ROOT / "ledger" / "pilot-web-nextjs-issues-manifest.json"
    preserved_wn_issues = json.loads(pilot_manifest_fp.read_text(encoding="utf-8")).get("issues", []) if pilot_manifest_fp.is_file() else []

    # Group repositories by technology cluster and compute exact w_k = N_k / N * 100%
    clusters: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in repos:
        clusters[classify_tech_cluster(r)].append(r)

    # Execute concurrently across ALL N repositories
    repo_results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {
            pool.submit(extract_single_repo, r, live_pr_keys, login_to_cid, _MFL_BUCKETS.get("default_pilot_repo", ""), offline): r["name"]
            for r in repos
        }
        for fut in concurrent.futures.as_completed(future_map):
            repo_results.append(fut.result())

    # Sort deterministically by registry order
    order_idx = {r["name"]: i for i, r in enumerate(repos)}
    repo_results.sort(key=lambda x: order_idx.get(x["slug"], 9999))

    # Assemble complete historical-deliveries.json (preserved web-nextjs + all 39 other repos)
    all_deliveries = list(preserved_wn_deliveries)
    for rr in repo_results:
        all_deliveries.extend(rr["deliveries"])

    # Deduplicate by (target_repo, pr_number) against live_pr_keys one final time
    final_deliveries = []
    excluded_prs_map: dict[str, list[int]] = defaultdict(list)
    for d in all_deliveries:
        pnum = d.get("pr_number")
        trepo = str(d.get("target_repo") or "").lower()
        if pnum is not None and (trepo, int(pnum)) in live_pr_keys:
            excluded_prs_map[trepo].append(int(pnum))
            continue
        # Auto-claim Citizen-ID if login is verified
        gh_l = str(d.get("github") or "").strip().lstrip("@").lower()
        if gh_l in login_to_cid:
            d["citizen_id"] = login_to_cid[gh_l]
        final_deliveries.append(d)

    for trepo, pnum in sorted(live_pr_keys):
        if pnum not in excluded_prs_map[trepo]:
            excluded_prs_map[trepo].append(pnum)
    excluded_prs_clean = {k: sorted(set(v)) for k, v in sorted(excluded_prs_map.items())}

    hist_doc = {
        "schema_version": "2.0.0",
        "task_uid": "MR-GOV-DYNAMIC-N-01",
        "pilot_task_uid": "MR-RESUME-PILOT-01",
        "updated_at": now_iso,
        "total_repositories_indexed": n_repos,
        "scoring_policy": {
            "tiers_base_xp": {"L1": 150, "L2": 350, "L3": 700, "L4": 1200},
            "merged_pr_multiplier": 1.0,
            "direct_push_multiplier": 0.5,
            "deduplication_source": "ledger/verified-completions.json",
            "excluded_bot_logins": sorted(BOT_LOGINS),
            "excluded_already_credited_prs": excluded_prs_clean,
        },
        "repositories_indexed": [r["name"] for r in repos],
        "deliveries": final_deliveries,
    }
    (ROOT / "ledger" / "historical-deliveries.json").write_text(
        json.dumps(hist_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Assemble complete accountability-log.json + org-forensic-issues-manifest.json across ALL N repos
    # Track distinct chronological feature occurrences per (author_login_lower, category)
    # starting from preserved pilot records (excluding catch-all generic buckets)
    occ_tracker: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)
    for rec in preserved_acc_records:
        auth_l = str((rec.get("responsible_author") or {}).get("github_login") or "").strip().lstrip("@").lower()
        cat = str(rec.get("category") or "general").strip().lower()
        ic0 = (rec.get("introducing_commits") or [{}])[0]
        authored_dt = str(ic0.get("authored_at") or "")
        feature_key = f"{rec.get('repository') or rec.get('pilot_repo')}:{ic0.get('pr_number') or ic0.get('sha') or rec.get('incident_id')}"
        if auth_l and cat != "code-quality-or-governance":
            occ_tracker[(auth_l, cat)][feature_key] = authored_dt

    new_acc_records: list[dict[str, Any]] = []
    org_manifest_issues: list[dict[str, Any]] = list(preserved_wn_issues)

    # Track finding IDs already covered by preserved web-nextjs pilot manifest
    covered_finding_keys: set[tuple[str, str]] = {
        ("web-nextjs", str(it.get("finding_id") or "").upper()) for it in preserved_wn_issues
    }

    # Flatten & sort all findings chronologically so escalation only applies to genuinely newer tasks
    sev_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    all_findings_flat: list[tuple[str, str, dict[str, Any]]] = []
    for rr in repo_results:
        slug = rr["slug"]
        repo_code = re.sub(r"[^A-Z0-9]", "", slug.upper())[:6] or "REPO"
        for f in rr["findings"]:
            all_findings_flat.append((slug, repo_code, f))
    all_findings_flat.sort(
        key=lambda item: (
            str(item[2].get("introducing_date") or "9999-12-31"),
            sev_rank.get(str(item[2].get("severity") or "MEDIUM"), 9),
            item[0],
            str(item[2].get("finding_id") or ""),
        )
    )

    # Track single-wave template rollouts & per-commit bootstrap collapses (Rule 5)
    wave_template_incident: dict[tuple[str, str], str] = {}
    bootstrap_commit_incident: dict[tuple[str, str, str], str] = {}
    feature_commit_cat_incident: dict[tuple[str, str, str, str], str] = {}

    pre_migration_count = 0
    single_wave_collapsed_count = 0
    inc_seq = 1
    for slug, repo_code, f in all_findings_flat:
        fid = f["finding_id"].upper()
        sev = f["severity"]
        author_login = str(f.get("responsible_login") or "").strip().lstrip("@")
        author_cid = login_to_cid.get(author_login.lower(), "PENDING_CITIZEN_ID") if author_login else "ORG_ARCH_DEBT"
        reviewer_login = str(f.get("preview_miss_reviewer_login") or "").strip().lstrip("@")
        reviewer_cid = login_to_cid.get(reviewer_login.lower(), "PENDING_CITIZEN_ID") if reviewer_login else ""
        intro_subject = str(f.get("introducing_subject") or "").strip()
        intro_sha = str(f.get("introducing_sha") or "").strip()
        intro_date = str(f.get("introducing_date") or "").strip()
        intro_pr = f.get("introducing_pr_number")
        cat = f["category"]

        inc_id = None
        blame_classification = "ORG_LEVEL_ARCH_DEBT"
        author_pen_label = "None (Org-Level / Pre-Existing Architecture Debt)"
        pm_label = "None (No External PR Reviewer)"
        manifest_author_label = f"@{author_login} ({author_cid})" if author_login else "Org-Level Architecture Debt"

        # Skip duplicating web-nextjs pilot accountability records & issues
        if slug == _MFL_BUCKETS.get("default_pilot_repo", "") and (slug, fid) in covered_finding_keys:
            continue

        # Rule A: Exclude wholesale legacy org-migration / initial monorepo import commits
        if f.get("personal_penalty_eligible") and is_pre_migration_or_bulk_import_commit(intro_subject, f.get("location", "")):
            pre_migration_count += 1
            blame_classification = "PRE_MIGRATION_BASELINE"
            manifest_author_label = "PRE_MIGRATION_BASELINE (Legacy Org Transfer)"
            author_pen_label = "None (PRE_MIGRATION_BASELINE — Legacy Repo Import)"
            pm_label = "None (Pre-Migration Baseline)"
        elif f.get("personal_penalty_eligible") and sev in SEVERITY_BASE_PENALTY and author_login and not is_bot_actor(author_login):
            base_pen = SEVERITY_BASE_PENALTY[sev]
            auth_key = author_login.lower()
            commit_or_pr = str(intro_pr or intro_sha[:12] or fid)
            is_wave = is_single_wave_template_or_bootstrap(intro_subject, cat, f.get("location", ""), intro_date)

            if is_wave and (cat == "ci-workflow-governance-defect" or ".github/workflows/" in str(f.get("location", "")).lower()):
                wave_key = (auth_key, cat)
                if wave_key in wave_template_incident:
                    single_wave_collapsed_count += 1
                    primary_id = wave_template_incident[wave_key]
                    blame_classification = "SINGLE_WAVE_TEMPLATE_COLLAPSED"
                    author_pen_label = f"Consolidated into 1.0x Single-Wave Incident ({primary_id})"
                    pm_label = "None (Single-Wave Template Rollout — Rule 5)"
                else:
                    inc_id = f"INC-2026-{repo_code}-{inc_seq:03d}"
                    inc_seq += 1
                    wave_template_incident[wave_key] = inc_id
                    blame_classification = "SINGLE_WAVE_TEMPLATE_1X"
                    occ, mult = 1, 1.0
                    eff_pen = round(base_pen * mult, 1)
                    author_pen_label = f"{eff_pen:,.1f} XP (1.0x Single-Wave Template)"
            elif is_wave:
                boot_key = (auth_key, slug, commit_or_pr)
                if boot_key in bootstrap_commit_incident:
                    single_wave_collapsed_count += 1
                    primary_id = bootstrap_commit_incident[boot_key]
                    blame_classification = "SINGLE_WAVE_BOOTSTRAP_COLLAPSED"
                    author_pen_label = f"Consolidated into 1.0x Bootstrap Wave Incident ({primary_id})"
                    pm_label = "None (Initial Bootstrap Wave — Rule 5)"
                else:
                    inc_id = f"INC-2026-{repo_code}-{inc_seq:03d}"
                    inc_seq += 1
                    bootstrap_commit_incident[boot_key] = inc_id
                    blame_classification = "SINGLE_WAVE_BOOTSTRAP_1X"
                    occ, mult = 1, 1.0
                    eff_pen = round(base_pen * mult, 1)
                    author_pen_label = f"{eff_pen:,.1f} XP (1.0x Bootstrap Wave)"
            else:
                feat_key = (auth_key, slug, commit_or_pr, cat)
                if feat_key in feature_commit_cat_incident:
                    single_wave_collapsed_count += 1
                    primary_id = feature_commit_cat_incident[feat_key]
                    blame_classification = "SAME_COMMIT_CONSOLIDATED"
                    author_pen_label = f"Consolidated into Same-Commit Incident ({primary_id})"
                    pm_label = "None (Same Commit/PR — Rule 5)"
                else:
                    inc_id = f"INC-2026-{repo_code}-{inc_seq:03d}"
                    inc_seq += 1
                    feature_commit_cat_incident[feat_key] = inc_id
                    blame_classification = "PERSONAL_FEATURE_DEFECT"
                    if cat == "code-quality-or-governance":
                        occ, mult = 1, 1.0
                    else:
                        distinct_feature_id = f"{slug}:{commit_or_pr}"
                        existing_dates = [d for k, d in occ_tracker[(auth_key, cat)].items() if k != distinct_feature_id]
                        # Escalate strictly when author repeats the exact defect class on a chronologically distinct later day/task
                        prior_distinct_days = {d[:10] for d in existing_dates if d and d[:10] < intro_date[:10]}
                        occ = len(prior_distinct_days) + 1
                        occ_tracker[(auth_key, cat)][distinct_feature_id] = intro_date
                        mult = repeat_multiplier(occ)
                    eff_pen = round(base_pen * mult, 1)
                    author_pen_label = f"{eff_pen:,.1f} XP ({mult}x)"

            if inc_id is not None:
                pm_applicable = bool(reviewer_login and reviewer_login.lower() != author_login.lower() and not is_bot_actor(reviewer_login))
                pm_xp = round(base_pen * 0.33, 1) if pm_applicable else 0.0
                if pm_applicable:
                    pm_label = f"@{reviewer_login} ({reviewer_cid}): {pm_xp:,.1f} XP (33% Preview Miss)"
                elif intro_pr:
                    pm_label = f"None (PR #{intro_pr} Self-Merged / No External Reviewer)"
                else:
                    pm_label = "None (Direct Push to main)"

                new_acc_records.append({
                    "incident_id": inc_id,
                    "finding_id": fid,
                    "task_uid": f"MR-AUDIT-{repo_code}-{fid}",
                    "repository": f"{ORG}/{slug}",
                    "pilot_repo": slug,
                    "category": cat,
                    "blame_classification": blame_classification,
                    "severity": sev,
                    "base_xp_penalty": base_pen,
                    "occurrence_in_category": occ,
                    "repeat_escalation_multiplier": mult,
                    "effective_xp_penalty": eff_pen,
                    "self_remediation_forgiveness_pct": 75,
                    "self_remediated": False,
                    "location": f["location"],
                    "title": f["title"],
                    "responsible_author": {
                        "git_author_name": f.get("responsible_name") or author_login,
                        "git_author_email": f.get("responsible_email") or "",
                        "github_login": f"@{author_login}",
                        "citizen_id": author_cid,
                    },
                    "preview_miss_reviewer": {
                        "applicable": pm_applicable,
                        "github_login": f"@{reviewer_login}" if pm_applicable else "",
                        "citizen_id": reviewer_cid if pm_applicable else "",
                        "role": "merger" if pm_applicable else "none",
                        "pr_number": intro_pr,
                        "shared_liability_pct": 33 if pm_applicable else 0,
                        "xp_penalty": pm_xp,
                        "classification": "Preview Miss" if pm_applicable else "None",
                    },
                    "introducing_commits": [
                        {
                            "sha": intro_sha or f.get("baseline_commit_sha"),
                            "pr_number": intro_pr,
                            "authored_at": intro_date,
                            "subject": intro_subject or f["title"],
                            "location": f["location"],
                        }
                    ],
                })

        # Add 100% of discovered bugs into org-forensic-issues-manifest.json
        tier_for_sev = "L4-architect" if sev == "CRITICAL" else ("L3-advanced" if sev == "HIGH" else "L2-standard")
        base_score_for_sev = 1000 if sev == "CRITICAL" else (700 if sev == "HIGH" else 350)
        pr_ref_tag = f"PR #{intro_pr}" if intro_pr else ("Direct Push" if intro_sha else "Org-Level Audit")
        org_manifest_issues.append({
            "finding_id": fid,
            "incident_ids": [inc_id] if inc_id else [],
            "blame_classification": blame_classification,
            "task_uid": f"MR-FIX-{repo_code}-{fid}",
            "target_repo": slug,
            "sub_repo": f"{ORG}/{slug}",
            "hub_repo": f"{ORG}/task-hub",
            "science_branch": f["science_branch"],
            "severity": sev,
            "priority": "P0" if sev == "CRITICAL" else ("P1" if sev == "HIGH" else "P2"),
            "tier": tier_for_sev,
            "base_score": base_score_for_sev,
            "personal_penalty_applicable": inc_id is not None,
            "attributed_author": manifest_author_label,
            "author_xp_penalty_label": author_pen_label,
            "preview_miss_label": pm_label,
            "location": f["location"],
            "introducing_ref": f"{(intro_sha or f.get('baseline_commit_sha') or '')[:12]} ({pr_ref_tag})",
            "dossier_ref": f["dossier_ref"],
            "hub_title": f"[MR-FIX-{repo_code}-{fid}] {f['title']} ({slug}) | رزومه بین الملل متن باز",
            "sub_title": f"[MR-FIX-{repo_code}-{fid}] Fix {fid}: {f['title']}",
            "summary_en": f["detail"],
        })

    # Write accountability-log.json (preserving existing schema_version & policy + INC-2026-001 + INC-2026-WN-* + calibrated N-repo incidents)
    acc_out = dict(existing_acc)
    acc_out["schema_version"] = existing_acc.get("schema_version", "1.0.0")
    acc_out["updated_at"] = now_iso
    acc_out["total_repositories_audited"] = n_repos
    acc_out["calibration_policy"] = {
        "pre_migration_baseline_excluded": pre_migration_count,
        "single_wave_and_same_commit_collapsed": single_wave_collapsed_count,
        "rule5_single_wave_non_escalation": True,
        "chronological_distinct_task_escalation_only": True,
    }
    acc_out["records"] = preserved_acc_records + new_acc_records
    (ROOT / "ledger" / "accountability-log.json").write_text(
        json.dumps(acc_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Write org-forensic-issues-manifest.json (100% of discovered bugs across all N repos, HELD pre-dispatch)
    sev_counts = defaultdict(int)
    for it in org_manifest_issues:
        sev_counts[str(it.get("severity") or "MEDIUM").upper()] += 1

    manifest_doc = {
        "schema_version": "2.0.0",
        "task_uid": "MR-GOV-DYNAMIC-N-01",
        "audit_version": "AUDIT-v2026.12.19-R3",
        "governance_hold": True,
        "dispatch_status": "DRY_RUN_STAGED_PENDING_ARCHITECT_SIGN_OFF",
        "generated_at": now_iso,
        "total_repositories": n_repos,
        "total_issues": len(org_manifest_issues),
        "severity_breakdown": dict(sorted(sev_counts.items())),
        "issues": org_manifest_issues,
    }
    (ROOT / "ledger" / "org-forensic-issues-manifest.json").write_text(
        json.dumps(manifest_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Compute wall-clock parallel telemetry & N=500 projection
    wall_elapsed_sec = round(time.perf_counter() - wall_start, 3)
    wall_elapsed_min = round(wall_elapsed_sec / 60.0, 4)
    seq_baseline_min_per_repo = 10.0
    seq_baseline_min = round(n_repos * seq_baseline_min_per_repo, 2)
    r_eff_pct = round((wall_elapsed_min / seq_baseline_min) * 100.0, 4) if seq_baseline_min > 0 else 0.0
    inverse_target_pct = round(100.0 / max(1, n_repos), 4)
    speedup_factor = round(seq_baseline_min / max(0.0001, wall_elapsed_min), 1)
    mean_repo_sec = round(sum(r["elapsed_sec"] for r in repo_results) / max(1, len(repo_results)), 3)

    # Cluster breakdown with w_k = N_k / N * 100%
    cluster_rows = []
    for cid_key, desc in TECH_CLUSTER_META.items():
        c_repos = [r for r in repo_results if r["cluster"] == cid_key]
        nk = len(c_repos)
        wk = round((nk / max(1, n_repos)) * 100.0, 2)
        c_sum_sec = round(sum(r["elapsed_sec"] for r in c_repos), 3)
        c_max_sec = round(max((r["elapsed_sec"] for r in c_repos), default=0.0), 3)
        c_deliv = sum(len(r["deliveries"]) for r in c_repos) + (len(preserved_wn_deliveries) if cid_key == "frontend-node-ts" else 0)
        c_find = sum(len(r["findings"]) for r in c_repos)
        cluster_rows.append({
            "cluster_id": cid_key,
            "description": desc,
            "repo_count_nk": nk,
            "tech_weight_wk_pct": wk,
            "repo_slugs": [r["slug"] for r in c_repos],
            "cumulative_worker_sec": c_sum_sec,
            "critical_path_max_repo_sec": c_max_sec,
            "deliveries_extracted": c_deliv,
            "forensic_findings_extracted": c_find,
        })

    # N=500 projection using measured mean_repo_sec across horizontal worker pools
    n500_seq_min = 500.0 * seq_baseline_min_per_repo  # 5,000 min
    n500_w12_min = round((500.0 * mean_repo_sec / 12.0) / 60.0, 2)
    n500_w64_min = round((500.0 * mean_repo_sec / 64.0) / 60.0, 2)
    n500_w128_min = round((500.0 * mean_repo_sec / 128.0) / 60.0, 2)

    telemetry_doc = {
        "schema_version": "1.0.0",
        "task_uid": "MR-GOV-DYNAMIC-N-01",
        "generated_at": now_iso,
        "execution_mode": "offline_local_git" if offline else "live_github_api_and_local_git",
        "active_repositories_n": n_repos,
        "max_parallel_workers": max_workers,
        "wall_clock_parallel_sec": wall_elapsed_sec,
        "wall_clock_parallel_min": wall_elapsed_min,
        "sequential_baseline_min_per_repo": seq_baseline_min_per_repo,
        "sequential_baseline_total_min": seq_baseline_min,
        "effective_per_repo_ratio_r_eff_pct": r_eff_pct,
        "inverse_target_ratio_pct": inverse_target_pct,
        "beats_inverse_target": r_eff_pct <= inverse_target_pct,
        "real_speedup_factor_x": speedup_factor,
        "mean_single_repo_sec": mean_repo_sec,
        "sum_of_worker_repo_sec": round(sum(r["elapsed_sec"] for r in repo_results), 3),
        "totals_extracted": {
            "historical_deliveries": len(final_deliveries),
            "merged_pr_deliveries": sum(1 for d in final_deliveries if d["delivery_mode"] == "merged_pr"),
            "direct_push_deliveries": sum(1 for d in final_deliveries if d["delivery_mode"] == "direct_push"),
            "accountability_records": len(acc_out["records"]),
            "staged_org_forensic_issues": len(org_manifest_issues),
        },
        "technology_clusters": cluster_rows,
        "projection_n500": {
            "target_n": 500,
            "sequential_baseline_min": n500_seq_min,
            "inverse_target_ratio_pct": 0.2,
            "projected_12_workers_min": n500_w12_min,
            "projected_12_workers_r_eff_pct": round((n500_w12_min / n500_seq_min) * 100.0, 4),
            "projected_64_workers_min": n500_w64_min,
            "projected_64_workers_r_eff_pct": round((n500_w64_min / n500_seq_min) * 100.0, 4),
            "projected_128_workers_min": n500_w128_min,
            "projected_128_workers_r_eff_pct": round((n500_w128_min / n500_seq_min) * 100.0, 4),
        },
        "per_repo_timings": [
            {
                "repo_slug": r["slug"],
                "cluster": r["cluster"],
                "elapsed_sec": r["elapsed_sec"],
                "prs_scanned": r["prs_scanned"],
                "commits_scanned": r["commits_scanned"],
                "deliveries": len(r["deliveries"]),
                "findings": len(r["findings"]),
            }
            for r in repo_results
        ],
    }
    (ROOT / "ledger" / "parallel-telemetry-repos.json").write_text(
        json.dumps(telemetry_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return telemetry_doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Execute MFL technology-weighted parallel extraction across all N active repos.")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent worker threads (default: 12)")
    parser.add_argument("--offline", action="store_true", help="Skip live gh API calls (use local git + catalog only)")
    args = parser.parse_args(argv)
    tel = run_parallel_extraction(max_workers=args.workers, offline=args.offline)
    print(
        f"[MFL-PARALLEL-ENGINE] N={tel['active_repositories_n']} | "
        f"T_parallel={tel['wall_clock_parallel_sec']}s ({tel['wall_clock_parallel_min']}m) vs {tel['sequential_baseline_total_min']}m seq | "
        f"R_eff={tel['effective_per_repo_ratio_r_eff_pct']}% (target <= {tel['inverse_target_ratio_pct']}%) | "
        f"speedup={tel['real_speedup_factor_x']}x | "
        f"deliveries={tel['totals_extracted']['historical_deliveries']} | "
        f"incidents={tel['totals_extracted']['accountability_records']} | "
        f"staged_bugs={tel['totals_extracted']['staged_org_forensic_issues']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
