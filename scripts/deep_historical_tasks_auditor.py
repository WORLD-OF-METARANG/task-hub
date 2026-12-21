#!/usr/bin/env python3
"""
MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS — Deep `origin/main` Historical Auditor.

Strictly read-only against all 41 WORLD-OF-METARANG repositories (via bare blobless
`origin/main` clones in a scratch cache + batched GitHub GraphQL/REST metadata).

Key invariants enforced:
1. Strict `origin/main` scope: only merged PRs whose merge commit landed on `main`
   (excluding PRs already credited in `ledger/verified-completions.json`) plus cohesive
   human direct-push commit units on `main`'s first-parent history.
2. No account merging (1 Account = 1 Independent Profile): every distinct human GitHub
   `@login` stays independent unless bound to a verified `Citizen-ID` (`HM-XXXXXXX`).
   Unresolved legacy git authors map deterministically to `git-<handle>`. Bots excluded.
3. Revert neutralization (`REVERTED_NET_ZERO`, `0 XP`) & mass-formatting/lint/whitespace
   sweep cap strictly at `L1` (`150 XP` base).
4. Retroactive Historical Task Catalog (`HT-<REPO_CODE>-<NNNN>`) with `capability_domain`,
   `feature_module`, bilingual titles, `evolution_ready_anchor` (`Evolves-From: HT-*`),
   and schema validation.
5. Multi-Author PR proportional attribution (`share_pct` summing to `100.0%`) excluding
   bots, merge-back commits, and lockfiles/generated vendor files.
6. Supervisor / Human Final Code Arbiter Credit (`+20%` of PR base XP, split evenly if
   multiple distinct human supervisors approved/merged; strictly `0 XP` when the PR
   introduced an attributed engineering fault in `ledger/accountability-log.json`).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORG = "WORLD-OF-METARANG"
DEFAULT_CACHE_DIR = pathlib.Path(os.environ.get("MR_HIST_CACHE_DIR", "/tmp/mr-hist-cache"))

TIERS_BASE_XP: dict[str, float] = {
    "L1": 150.0,
    "L2": 350.0,
    "L3": 700.0,
    "L4": 1200.0,
}
SUPERVISOR_BONUS_RATE = 0.20

REPO_CODES: dict[str, str] = {
    "web-nextjs": "WN",
    "app-reactjs": "AR",
    "sso-web": "SSOW",
    "shop-3d-web": "S3DW",
    "faqhub-web": "FQW",
    "map-web": "MAPW",
    "core-microservices": "CMS",
    "sso-core": "SSOC",
    "admin-panel": "ADM",
    "shop-3d-api": "S3DA",
    "faqhub-api": "FQA",
    "i18n-engine": "I18N",
    "map-api": "MAPA",
    "world-3d-client": "W3DC",
    "world-3d-server": "W3DS",
    "assets-3d-models": "A3DM",
    "geo-maps": "GEO",
    "token-psc": "PSC",
    "token-psd": "PSD",
    "contracts-citizen-levels": "CCL",
    "contracts-sovereign-assets": "CSA",
    "defi-uniswap-liquidity": "DEFI",
    "blockchain-abi": "ABI",
    "dao-governance": "DAO",
    "ai-mcp-server": "MCP",
    "ai-npc-engine": "NPC",
    "ui-ux": "UIUX",
    "security-http3-api": "H3",
    ".github": "GH",
    "ci-actions": "CI",
    "task-hub": "TH",
    "repo-topology": "RT",
    "core-algorithms": "ALG",
    "github-bale-router": "BR",
    "metarang-media": "MED",
    "code-graph": "CG",
    "shared-contracts": "SC",
    "shared-sdk": "SDK",
    "executive-specs": "ES",
    "audit-engine": "AE",
    "multiverse-foundation": "MFL",
}

BOT_LOGINS_EXACT: set[str] = {
    "actions-user",
    "copilot",
    "cursoragent",
    "dependabot",
    "dependabot[bot]",
    "github-actions",
    "github-actions[bot]",
    "github-advanced-security",
    "github-code-quality",
    "metarang-bot",
    "semantic-release-bot",
    "web-flow",
    "world-of-metarang-governance-app",
    "world-of-metarang-governance-app[bot]",
    "renovate",
    "renovate[bot]",
    "mergify",
    "mergify[bot]",
    "codecov",
    "codecov[bot]",
    "snyk-bot",
    "vercel",
    "vercel[bot]",
    "netlify",
    "netlify[bot]",
    "google-labs-jules",
    "google-labs-jules[bot]",
    "copilot-swe-agent",
    "copilot-swe-agent[bot]",
    "chatgpt-codex-connector",
    "chatgpt-codex-connector[bot]",
    "claude",
    "claude[bot]",
    "ghost",
}

BOT_EMAIL_MARKERS = (
    "[bot]@users.noreply.github.com",
    "actions@github.com",
    "github-actions@",
    "noreply@anthropic.com",
    "cursoragent@",
    "@cursor.com",
    "copilot@",
    "dependabot@",
    "semantic-release@",
    "governance-app[bot]",
    "metarang-bot@",
    "jules@",
    "codex@",
)

BOT_NAMES_EXACT = {
    "cursor agent",
    "cursoragent",
    "github actions",
    "dependabot",
    "actions-user",
    "claude",
    "copilot",
    "github copilot",
    "google labs jules",
    "semantic-release-bot",
}

AUTOMATED_COMMIT_PATTERNS = (
    re.compile(r"^chore\(hub\):\s*auto-sync", re.IGNORECASE),
    re.compile(r"^chore\(media-queue\):", re.IGNORECASE),
    re.compile(r"^chore\(release\):", re.IGNORECASE),
    re.compile(r"^chore\(claim\):", re.IGNORECASE),
    re.compile(r"^chore\(sla\):", re.IGNORECASE),
    re.compile(r"^chore\(audit\):\s*auto-", re.IGNORECASE),
    re.compile(r"^bump\s+.*\s+from\s+.*\s+to\s+", re.IGNORECASE),
    re.compile(r"^build\(deps(?:-dev)?\):\s*bump\s+", re.IGNORECASE),
    re.compile(r"^chore\(deps(?:-dev)?\):\s*bump\s+", re.IGNORECASE),
)

LOCKFILE_BASENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "composer.lock",
    "go.sum",
    "cargo.lock",
    "poetry.lock",
    "gemfile.lock",
    "pipfile.lock",
    "bun.lockb",
    "bun.lock",
    "shrinkwrap.json",
    "npm-shrinkwrap.json",
}

IGNORED_PATH_PREFIXES = (
    "vendor/",
    "lib/",
    "node_modules/",
    "dist/",
    ".next/",
    "build/",
    "out/",
    "coverage/",
    "third_party/",
    "third-party/",
    "packages/vendor/",
    "public/build/",
)

IGNORED_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".map",
    ".snap",
    ".lock",
)

CO_AUTHOR_RE = re.compile(r"^\s*Co-authored-by:\s*([^<\n]+?)\s*<([^>\n]+)>", re.IGNORECASE | re.MULTILINE)
REVERT_HEADLINE_RE = re.compile(r'^\s*revert(?:\([^)]*\))?:\s*|^\s*revert\s+"([^"]+)"|^\s*revert\s+\'([^\']+)\'', re.IGNORECASE)
REVERT_SHA_RE = re.compile(r"This\s+reverts\s+commit\s+([0-9a-f]{7,40})", re.IGNORECASE)
REVERT_PR_RE = re.compile(r"Reverts\s+(?:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)?#(\d+)", re.IGNORECASE)
PR_NUM_IN_SUBJECT_RE = re.compile(r"\(#(\d+)\)\s*$")
MERGE_PR_SUBJECT_RE = re.compile(r"^Merge\s+pull\s+request\s+#(\d+)\b", re.IGNORECASE)
MERGE_BACK_RE = re.compile(
    r"^Merge\s+(?:remote-tracking\s+)?branch\s+['\"]?(?:origin/)?(?:main|master|develop|staging)['\"]?",
    re.IGNORECASE,
)

MASS_FORMAT_KEYWORDS_RE = re.compile(
    r"\b(prettier|eslint|format(?:ting|ted)?|reformat(?:ting|ted)?|lint[- ]?fix|crlf|lf\s+line|line[- ]?ending|"
    r"whitespace|indent(?:ation)?|code[- ]?style|beautify|auto[- ]?format|gofmt|rustfmt|php-cs-fixer|"
    r"style[- ]?fix|formatting\s+only|tabs?\s+to\s+spaces?|spaces?\s+to\s+tabs?|eol\s+norm)\b",
    re.IGNORECASE,
)
FUNCTIONAL_KEYWORDS_RE = re.compile(
    r"\b(feat(?:ure)?|implement|endpoint|api|auth|oauth|sso|jwt|security|fix(?:ed)?\s+bug|migration|"
    r"schema|contract|token|payment|checkout|wallet|land|parcel|3d|unity|map|gis|tile|socket|grpc|"
    r"database|query|cache|seo|json-ld|i18n|translation|dashboard|modal|form|profile|level|alliance)\b",
    re.IGNORECASE,
)
FORMAT_CONFIG_FILES = {
    ".prettierrc",
    ".prettierrc.json",
    ".prettierrc.js",
    ".prettierrc.cjs",
    ".prettierrc.yml",
    ".prettierignore",
    ".eslintrc",
    ".eslintrc.json",
    ".eslintrc.js",
    ".eslintrc.cjs",
    "eslint.config.mjs",
    "eslint.config.js",
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    ".stylelintrc",
}

VALID_CITIZEN_ID_RE = re.compile(r"^HM-\d{4,10}$")

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

CAPABILITY_RULES: list[tuple[str, str, str, re.Pattern[str]]] = [
    ("land-sales-commerce", "land-marketplace", "تجارت املاک و بازار زمین متارنگ", re.compile(r"(land|parcel|vod|property|estate|auction|buy|sell|store|cart|payment|checkout|wallet|shop|order|price|trade)", re.I)),
    ("sso-authentication", "identity-oauth-sso", "احراز هویت، تونل زمان و SSO", re.compile(r"(sso|oauth|login|auth|token|jwt|session|register|signup|password|otp|verify|citizen[-_]?id|account|kyc)", re.I)),
    ("3d-world-networking", "spatial-3d-runtime", "موتور سه‌بعدی، یونیتی و شبکه مکانی", re.compile(r"(unity|three|3d|mesh|glb|gltf|fbx|avatar|scene|shader|camera|collider|physics|multiplayer|socket|ws|webgl|world|model)", re.I)),
    ("gis-offline-tiles", "geospatial-map-tiles", "نقشه مکانی، GIS و کاشی‌های برداری", re.compile(r"(map|maplibre|tile|geojson|gis|coord|polygon|leaflet|postgis|osm|spatial|location|region|city)", re.I)),
    ("smart-contract-tokenomics", "web3-contracts-tokenomics", "قراردادهای هوشمند، بلاک‌چین و توکنومیکس", re.compile(r"(solidity|\.sol|foundry|hardhat|contract|erc20|erc721|erc1155|abi|psc|psd|uniswap|defi|liquidity|dao|voting|treasury|arbitrum|web3|viem|wagmi)", re.I)),
    ("seo-i18n-localization", "seo-multilingual-i18n", "سئو ساختاریافته و بومی‌سازی ۷ زبانه", re.compile(r"(seo|json-ld|schema\.org|sitemap|robots|meta|i18n|locale|lang|translat|rtl|persian|arabic|multilingual|readme\.fa)", re.I)),
    ("citizen-profile-levels", "citizen-progression-profiles", "پروفایل شهروندی، سطوح و رزومه", re.compile(r"(citizen|profile|level|pele|rank|badge|leaderboard|xp|resume|portfolio|follower|follow|challenge|dynasty|alliance)", re.I)),
    ("education-knowledge-hub", "education-faq-content", "آموزش، دانشگاه متاورس و پایگاه دانش", re.compile(r"(education|video|course|faq|question|answer|wiki|blog|article|news|tutorial|guide|media|discussion)", re.I)),
    ("ui-design-system", "ui-components-styling", "رابط کاربری، دیزاین سیستم و واکنش‌گرایی", re.compile(r"(ui|ux|design|theme|dark|light|css|scss|tailwind|component|navbar|sidebar|header|footer|modal|button|icon|svg|font|responsive|layout|style)", re.I)),
    ("testing-qa-automation", "qa-e2e-unit-testing", "تست خودکار، پایپ‌لاین QA و پایداری", re.compile(r"(test|vitest|jest|playwright|cypress|pytest|msw|lighthouse|axe|coverage|spec|e2e|mock|qa)", re.I)),
    ("security-hardening-audit", "devsecops-security-audit", "امنیت سایبری، ممیزی و سخت‌سازی", re.compile(r"(sec|security|xss|csrf|ssrf|sqli|sanitiz|gitleaks|semgrep|trivy|audit|mtls|quic|http3|caddy|cors|rate[-_]?limit|hmac|sha256|cve|vuln)", re.I)),
    ("ai-mcp-orchestration", "ai-mcp-agents-graph", "هوش مصنوعی، پروتکل MCP و گراف کد", re.compile(r"(mcp|npc|gemini|llm|agent|graph|indexer|ast|mfl|compiler|synthesizer|prompt|ai)", re.I)),
    ("devops-ci-governance", "ci-cd-governance-ops", "زیرساخت CI/CD، داکر و حاکمیت مخزن", re.compile(r"(workflow|\.github|action|docker|ci|cd|deploy|wrangler|worker|bale|router|sheet|ledger|governance|template|label|issue|release|topology|dna)", re.I)),
    ("api-microservices-core", "backend-api-services", "میکروسرویس‌ها، API و پایگاه داده", re.compile(r"(api|grpc|proto|service|controller|handler|model|migration|sql|redis|queue|cache|laravel|php|golang|server|backend|admin)", re.I)),
]


def to_persian_digits(val: Any) -> str:
    return str(val).translate(PERSIAN_DIGITS)


def get_repo_code(repo_slug: str) -> str:
    slug = repo_slug.strip().lower()
    if slug in REPO_CODES:
        return REPO_CODES[slug]
    parts = [p for p in re.split(r"[^a-z0-9]+", slug) if p]
    if not parts:
        return "REPO"
    code = "".join(p[:2].upper() for p in parts[:3])[:6]
    return code or "REPO"


def is_valid_citizen_id(cid: Any) -> bool:
    s = str(cid or "").strip().upper()
    return bool(VALID_CITIZEN_ID_RE.fullmatch(s)) and s != "HM-0000000"


def is_bot_actor(login: str | None = None, name: str | None = None, email: str | None = None) -> bool:
    l = str(login or "").strip().lstrip("@").lower()
    n = str(name or "").strip().lower()
    e = str(email or "").strip().lower()

    if l:
        if l in BOT_LOGINS_EXACT or l.endswith("[bot]") or l.endswith("-bot") or l.startswith("bot-"):
            return True
    if any(m in e for m in BOT_EMAIL_MARKERS):
        return True
    if n in BOT_LOGINS_EXACT or n in BOT_NAMES_EXACT or n.endswith("[bot]") or n.endswith(" bot"):
        return True
    return False


def is_automated_commit_message(subject: str) -> bool:
    s = str(subject or "").strip()
    return any(p.search(s) for p in AUTOMATED_COMMIT_PATTERNS)


def is_ignored_path(path: str) -> bool:
    p = str(path or "").strip().replace("\\", "/").lstrip("./")
    if not p:
        return True
    low = p.lower()
    base = low.rsplit("/", 1)[-1]
    if base in LOCKFILE_BASENAMES:
        return True
    if any(low.startswith(pref) for pref in IGNORED_PATH_PREFIXES):
        return True
    if any(f"/{pref}" in low for pref in ("vendor/", "node_modules/", "dist/", ".next/")):
        return True
    if any(low.endswith(suf) for suf in IGNORED_SUFFIXES):
        return True
    return False


def normalize_git_handle(name: str | None, email: str | None) -> str:
    """Deterministic `git-<handle>` identity for unresolved legacy git authors (no merging!)."""
    e = str(email or "").strip().lower()
    n = str(name or "").strip().lower()
    # Prefer email local-part if informative and non-generic
    handle_src = ""
    if e and "@" in e:
        local = e.split("@", 1)[0]
        # Strip GitHub noreply numeric prefix if present (e.g. 12345+login@users.noreply.github.com)
        if "+" in local and e.endswith("users.noreply.github.com"):
            local = local.split("+", 1)[1]
        if local and local not in ("noreply", "unknown", "user", "admin", "root", "dev", "developer", "info"):
            handle_src = local
    if not handle_src and n and n not in ("unknown", "user", "admin", "root"):
        handle_src = n
    if not handle_src:
        handle_src = e.split("@", 1)[0] if "@" in e else (n or "anonymous")
    clean = re.sub(r"[^a-z0-9._-]+", "-", handle_src).strip(".-_")
    if not clean:
        clean = "anonymous"
    return f"git-{clean[:40]}"


def detect_revert_target(headline: str, body: str = "") -> tuple[bool, list[str], list[int]]:
    text = f"{headline or ''}\n{body or ''}"
    is_rev = bool(REVERT_HEADLINE_RE.search(headline or "")) or bool(REVERT_SHA_RE.search(text)) or bool(REVERT_PR_RE.search(text))
    if not is_rev:
        return False, [], []
    shas = [m.group(1).lower() for m in REVERT_SHA_RE.finditer(text)]
    prs = [int(m.group(1)) for m in REVERT_PR_RE.finditer(text)]
    # Also check `Revert "... (#123)"` pattern
    m_sub = re.search(r'Revert\s+"[^"]*\(#(\d+)\)"', headline or "", re.IGNORECASE)
    if m_sub:
        prs.append(int(m_sub.group(1)))
    return True, list(dict.fromkeys(shas)), list(dict.fromkeys(prs))


def detect_mass_format_sweep(
    title: str,
    commit_messages: list[str],
    files: list[str],
    additions: int,
    deletions: int,
) -> bool:
    """
    Detects automated mass-formatting / lint-fix / whitespace-only sweeps so cosmetic diffs
    are capped strictly at L1 (150 XP base).
    """
    combined_titles = " | ".join([title or "", *(commit_messages or [])])
    has_format_kw = bool(MASS_FORMAT_KEYWORDS_RE.search(combined_titles))
    has_func_kw = bool(FUNCTIONAL_KEYWORDS_RE.search(combined_titles))

    non_ignored_files = [f for f in files if not is_ignored_path(f)]
    if files and not non_ignored_files:
        # Pure lockfile / vendor sweep
        return True

    if non_ignored_files and all(pathlib.PurePosixPath(f).name.lower() in FORMAT_CONFIG_FILES for f in non_ignored_files):
        return True

    if has_format_kw and not has_func_kw:
        return True

    # Symmetric massive line replacement (e.g., CRLF->LF or Prettier across >= 20 files, >= 800 lines changed)
    total_churn = additions + deletions
    if total_churn >= 800 and len(non_ignored_files) >= 20:
        imbalance = abs(additions - deletions) / max(total_churn, 1)
        if imbalance <= 0.08 and not has_func_kw:
            return True
        if imbalance <= 0.12 and has_format_kw:
            return True

    return False


def classify_tier(
    effective_loc: int,
    effective_files: int,
    mass_format_capped: bool = False,
    reverted_net_zero: bool = False,
) -> tuple[str, float]:
    if reverted_net_zero:
        return "REVERTED", 0.0
    if mass_format_capped:
        return "L1", TIERS_BASE_XP["L1"]
    if effective_loc >= 1500 or (effective_files >= 25 and effective_loc >= 600) or (effective_loc >= 800 and effective_files >= 12):
        return "L4", TIERS_BASE_XP["L4"]
    if effective_loc >= 400 or (effective_files >= 10 and effective_loc >= 200):
        return "L3", TIERS_BASE_XP["L3"]
    if effective_loc >= 80 or effective_files >= 4:
        return "L2", TIERS_BASE_XP["L2"]
    return "L1", TIERS_BASE_XP["L1"]


def infer_capability_and_titles(
    repo_slug: str,
    raw_title: str,
    files: list[str],
    science_branch: str,
    delivery_type: str,
    pr_number: int | None = None,
) -> tuple[str, str, str, str]:
    """Infers (capability_domain, feature_module, title_en, title_fa) deterministically."""
    clean_title = re.sub(r"\s+", " ", str(raw_title or "").strip())
    clean_title = re.sub(r"\s*\(#\d+\)\s*$", "", clean_title).strip()
    if not clean_title:
        clean_title = f"{repo_slug} main branch update"

    corpus = f"{repo_slug} {clean_title} {' '.join(files[:30])}"
    cap_domain = "platform-core-engineering"
    feat_module = re.sub(r"[^a-z0-9-]+", "-", repo_slug.lower()).strip("-") or "core"
    domain_fa = "توسعه هسته و زیرساخت مهندسی"

    for dom, mod, fa_lbl, pat in CAPABILITY_RULES:
        if pat.search(corpus):
            cap_domain = dom
            feat_module = mod
            domain_fa = fa_lbl
            break

    # Refine feature_module from most common top-level meaningful directory in non-ignored files
    dir_counts: dict[str, int] = defaultdict(int)
    for f in files:
        if is_ignored_path(f):
            continue
        parts = [p for p in f.replace("\\", "/").split("/") if p]
        if len(parts) >= 2:
            top = parts[0]
            sub = parts[1] if top in ("src", "app", "pages", "components", "packages", "services", "internal", "cmd", "contracts", "scripts", "docs") and len(parts) >= 3 else top
            slug_dir = re.sub(r"[^a-z0-9_-]+", "-", sub.lower()).strip("-_")
            if slug_dir and slug_dir not in ("src", "app", "index", "test", "tests", "public"):
                dir_counts[slug_dir] += 1
    if dir_counts:
        top_dir = max(dir_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
        feat_module = f"{feat_module}/{top_dir}"[:64]

    ref_tag = f"PR #{pr_number}" if pr_number else "Direct Push"
    title_en = f"{clean_title} ({repo_slug} · {ref_tag})"[:180]
    if delivery_type == "REVERTED_NET_ZERO":
        title_fa = f"[بازگردانی‌شده — ۰ XP] {domain_fa}: {clean_title} ({repo_slug})"[:180]
    elif delivery_type == "DIRECT_PUSH_MAIN":
        title_fa = f"[پوش مستقیم ۵۰٪] {domain_fa}: {clean_title} ({repo_slug})"[:180]
    else:
        title_fa = f"{domain_fa}: {clean_title} ({repo_slug} · PR #{pr_number})"[:180]
    return cap_domain, feat_module, title_en, title_fa


def allocate_proportional_shares(
    weights: dict[str, float],
    pool_xp: float,
) -> list[dict[str, Any]]:
    """
    Computes exact share_pct (summing to 100.00%) and awarded_xp (summing to pool_xp)
    across contributors deterministically.
    """
    clean_items = [(k, max(0.0, float(v))) for k, v in weights.items() if k]
    if not clean_items:
        return []
    total_w = sum(v for _, v in clean_items)
    if total_w <= 0.0:
        # Equal fallback
        clean_items = [(k, 1.0) for k, _ in clean_items]
        total_w = float(len(clean_items))

    # Sort descending by weight, then alphabetically for determinism
    clean_items.sort(key=lambda kv: (-kv[1], kv[0].lower()))

    raw_shares = [(k, (v / total_w) * 100.0) for k, v in clean_items]
    rounded_shares = [round(pct, 2) for _, pct in raw_shares]
    pct_diff = round(100.0 - sum(rounded_shares), 2)
    if rounded_shares and abs(pct_diff) > 0:
        rounded_shares[0] = round(rounded_shares[0] + pct_diff, 2)

    pool_rounded = round(float(pool_xp), 1)
    if pool_rounded <= 0.0:
        awarded_list = [0.0 for _ in clean_items]
    else:
        awarded_list = [round(pool_rounded * (pct / 100.0), 1) for pct in rounded_shares]
        xp_diff = round(pool_rounded - sum(awarded_list), 1)
        if awarded_list and abs(xp_diff) > 0:
            awarded_list[0] = round(awarded_list[0] + xp_diff, 1)

    out = []
    for (k, w), pct, awd in zip(clean_items, rounded_shares, awarded_list):
        out.append({
            "login": k,
            "effective_weight": round(w, 2),
            "share_pct": pct,
            "awarded_xp": awd,
        })
    return out


def compute_supervisor_credits(
    repo_slug: str,
    pr_number: int,
    base_xp: float,
    code_authors_lower: set[str],
    approved_reviewers: list[str],
    merged_by: str | None,
    faulty_prs: dict[tuple[str, int], list[str]],
    login_to_cid: dict[str, str],
    reverted_net_zero: bool = False,
) -> list[dict[str, Any]]:
    """
    Awards +20% Supervisor & Final Human Code Arbiter Credit for defect-free merged PRs
    approved or reviewed-and-merged by human supervisor(s) distinct from the PR's code authors.
    Strictly 0 XP if the PR introduced an attributed engineering fault in accountability-log.json.
    """
    if reverted_net_zero or base_xp <= 0.0:
        return []

    supervisors: dict[str, set[str]] = {}
    canonical_case: dict[str, str] = {}

    for rev in approved_reviewers or []:
        clean = str(rev or "").strip().lstrip("@")
        if not clean or is_bot_actor(login=clean):
            continue
        low = clean.lower()
        if low in code_authors_lower:
            continue
        canonical_case.setdefault(low, clean)
        supervisors.setdefault(low, set()).add("APPROVED_REVIEWER")

    if merged_by:
        clean_m = str(merged_by).strip().lstrip("@")
        if clean_m and not is_bot_actor(login=clean_m):
            low_m = clean_m.lower()
            if low_m not in code_authors_lower:
                canonical_case.setdefault(low_m, clean_m)
                supervisors.setdefault(low_m, set()).add("FINAL_MERGER_ARBITER")

    if not supervisors:
        return []

    linked_incidents = faulty_prs.get((repo_slug.lower(), int(pr_number)), [])
    sorted_lows = sorted(supervisors.keys())
    n_sup = len(sorted_lows)

    results = []
    if linked_incidents:
        for low in sorted_lows:
            login = canonical_case[low]
            roles = supervisors[low]
            role_lbl = "APPROVED_AND_MERGED" if len(roles) >= 2 else next(iter(roles))
            results.append({
                "reviewer_login": login,
                "citizen_id": login_to_cid.get(low, "PENDING_CITIZEN_ID"),
                "role": role_lbl,
                "bonus_pct": 0.0,
                "awarded_xp": 0.0,
                "status": "DENIED_FAULTY_PR",
                "linked_incident_ids": sorted(set(linked_incidents)),
                "reason": "PR introduced attributed engineering fault(s) in accountability-log.json; 0 XP supervisor bonus (-33% Preview Miss applies).",
            })
        return results

    total_bonus_xp = round(float(base_xp) * SUPERVISOR_BONUS_RATE, 1)
    per_pct = round(20.0 / n_sup, 2)
    pct_list = [per_pct for _ in sorted_lows]
    pct_diff = round(20.0 - sum(pct_list), 2)
    if pct_list and abs(pct_diff) > 0:
        pct_list[0] = round(pct_list[0] + pct_diff, 2)

    xp_list = [round(total_bonus_xp / n_sup, 1) for _ in sorted_lows]
    xp_diff = round(total_bonus_xp - sum(xp_list), 1)
    if xp_list and abs(xp_diff) > 0:
        xp_list[0] = round(xp_list[0] + xp_diff, 1)

    for low, bpct, axp in zip(sorted_lows, pct_list, xp_list):
        login = canonical_case[low]
        roles = supervisors[low]
        role_lbl = "APPROVED_AND_MERGED" if len(roles) >= 2 else next(iter(roles))
        results.append({
            "reviewer_login": login,
            "citizen_id": login_to_cid.get(low, "PENDING_CITIZEN_ID"),
            "role": role_lbl,
            "bonus_pct": bpct,
            "awarded_xp": axp,
            "status": "AWARDED_DEFECT_FREE",
            "linked_incident_ids": [],
            "reason": "Defect-free merged PR formally approved/arbitrated by human supervisor distinct from code author(s).",
        })
    return results


def _run_gh_json(args: list[str], retries: int = 3) -> Any:
    last_err = ""
    for attempt in range(retries):
        proc = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            raw = proc.stdout.strip()
            if not raw:
                return None
            return json.loads(raw)
        last_err = proc.stderr.strip() or proc.stdout.strip()
        if "rate limit" in last_err.lower() or "502" in last_err or "503" in last_err or "timeout" in last_err.lower():
            time.sleep(2 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"gh {' '.join(args[:4])} failed: {last_err[:300]}")


def ensure_bare_main_clone(repo_slug: str, cache_dir: pathlib.Path) -> tuple[pathlib.Path, str]:
    """Ensures a read-only bare blobless clone of origin's default branch (main) in cache_dir."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    safe_dir = repo_slug.replace("/", "__")
    bare_path = cache_dir / f"{safe_dir}.git"
    url = f"https://github.com/{ORG}/{repo_slug}.git"

    if not bare_path.is_dir():
        proc = subprocess.run(
            ["git", "clone", "--bare", "--filter=blob:none", "--single-branch", url, str(bare_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"git clone failed for {repo_slug}: {proc.stderr.strip()}")
    else:
        subprocess.run(
            ["git", "--git-dir", str(bare_path), "fetch", "--quiet", "origin"],
            capture_output=True,
            text=True,
            check=False,
        )

    head_ref = subprocess.run(
        ["git", "--git-dir", str(bare_path), "symbolic-ref", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip() or "main"
    return bare_path, head_ref


def parse_local_main_history(bare_path: pathlib.Path, default_branch: str) -> dict[str, Any]:
    """
    Reads `main` branch commit graph and changed filenames locally with ZERO blob fetches.
    """
    rev_all = subprocess.run(
        ["git", "--git-dir", str(bare_path), "rev-list", default_branch],
        capture_output=True,
        text=True,
        check=False,
    )
    if rev_all.returncode != 0:
        return {"reachable": set(), "first_parent": [], "files_by_sha": {}, "meta_by_sha": {}}

    reachable = {line.strip() for line in rev_all.stdout.splitlines() if line.strip()}

    # First-parent commits in chronological order (--reverse) with changed filenames
    sep = "\x1e"
    fmt = f"__CMT__%H{sep}%P{sep}%aI{sep}%cI{sep}%an{sep}%ae{sep}%s{sep}%b__ENDBODY__"
    log_fp = subprocess.run(
        ["git", "--git-dir", str(bare_path), "log", "--first-parent", "--reverse", f"--format={fmt}", "--name-only", default_branch],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    first_parent: list[dict[str, Any]] = []
    files_by_sha: dict[str, list[str]] = {}
    meta_by_sha: dict[str, dict[str, Any]] = {}

    chunks = log_fp.stdout.split("__CMT__")
    for ch in chunks:
        if not ch.strip() or "__ENDBODY__" not in ch:
            continue
        header_part, files_part = ch.split("__ENDBODY__", 1)
        fields = header_part.split(sep)
        if len(fields) < 8:
            continue
        sha, parents_s, a_iso, c_iso, aname, aemail, subj, body = fields[:8]
        sha = sha.strip()
        files = [ln.strip() for ln in files_part.splitlines() if ln.strip()]
        parents = [p for p in parents_s.strip().split() if p]
        rec = {
            "sha": sha,
            "parents": parents,
            "authored_at": a_iso.strip(),
            "committed_at": c_iso.strip(),
            "author_name": aname.strip(),
            "author_email": aemail.strip(),
            "subject": subj.strip(),
            "body": body.strip(),
            "files": files,
        }
        first_parent.append(rec)
        files_by_sha[sha] = files
        meta_by_sha[sha] = rec

    # Also build files_by_sha for ALL reachable commits (for multi-author PR commit file filtering)
    log_all = subprocess.run(
        ["git", "--git-dir", str(bare_path), "log", "--format=__SHA__%H", "--name-only", default_branch],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    cur_sha = None
    cur_files: list[str] = []
    for ln in log_all.stdout.splitlines():
        if ln.startswith("__SHA__"):
            if cur_sha and cur_sha not in files_by_sha:
                files_by_sha[cur_sha] = cur_files
            cur_sha = ln[7:].strip()
            cur_files = []
        elif ln.strip():
            cur_files.append(ln.strip())
    if cur_sha and cur_sha not in files_by_sha:
        files_by_sha[cur_sha] = cur_files

    return {
        "reachable": reachable,
        "first_parent": first_parent,
        "files_by_sha": files_by_sha,
        "meta_by_sha": meta_by_sha,
    }


PR_GRAPHQL_QUERY = """
query($owner: String!, $name: String!, $pageSize: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: MERGED, first: $pageSize, after: $cursor, orderBy: {field: CREATED_AT, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        url
        baseRefName
        mergedAt
        additions
        deletions
        changedFiles
        mergeCommit { oid }
        author { login }
        mergedBy { login }
        reviews(first: 30) {
          nodes {
            state
            submittedAt
            author { login }
          }
        }
        files(first: 40) {
          nodes {
            path
            additions
            deletions
          }
        }
        commits(first: 50) {
          totalCount
          pageInfo { hasNextPage endCursor }
          nodes {
            commit {
              oid
              messageHeadline
              messageBody
              additions
              deletions
              changedFilesIfAvailable
              authoredDate
              parents { totalCount }
              author {
                name
                email
                user { login }
              }
            }
          }
        }
      }
    }
  }
}
"""

HISTORY_GRAPHQL_QUERY = """
query($owner: String!, $name: String!, $branch: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $branch) {
      target {
        ... on Commit {
          history(first: 100, after: $cursor) {
            pageInfo { hasNextPage endCursor }
            nodes {
              oid
              additions
              deletions
              changedFilesIfAvailable
              authoredDate
              committedDate
              messageHeadline
              author {
                name
                email
                user { login }
              }
            }
          }
        }
      }
    }
  }
}
"""


def fetch_merged_prs_graphql(repo_slug: str, cache_dir: pathlib.Path | None = None) -> list[dict[str, Any]]:
    cache_file = (cache_dir / "graphql" / f"{repo_slug.replace('/', '__')}.prs.json") if cache_dir else None
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    prs: list[dict[str, Any]] = []
    cursor: str | None = None
    page_size = 15
    while True:
        data = None
        last_err: Exception | None = None
        for ps in (page_size, 8, 4, 2):
            args = [
                "api", "graphql",
                "-F", f"owner={ORG}",
                "-F", f"name={repo_slug}",
                "-F", f"pageSize={ps}",
                "-f", f"query={PR_GRAPHQL_QUERY}",
            ]
            if cursor:
                args.extend(["-F", f"cursor={cursor}"])
            try:
                data = _run_gh_json(args, retries=3)
                page_size = min(15, max(ps, 8))
                break
            except Exception as exc:
                last_err = exc
                time.sleep(1.5)
        if data is None:
            raise RuntimeError(f"GraphQL PR fetch failed for {repo_slug} at cursor={cursor}: {last_err}")
        pr_conn = (((data or {}).get("data") or {}).get("repository") or {}).get("pullRequests") or {}
        nodes = pr_conn.get("nodes") or []
        prs.extend([n for n in nodes if isinstance(n, dict)])
        page = pr_conn.get("pageInfo") or {}
        if not page.get("hasNextPage") or not page.get("endCursor"):
            break
        cursor = page["endCursor"]

    if cache_file:
        write_json(cache_file, prs)
    return prs


def fetch_main_commit_stats_graphql(repo_slug: str, default_branch: str, cache_dir: pathlib.Path | None = None) -> dict[str, dict[str, Any]]:
    """Fetches GitHub author login + additions/deletions for commits on default_branch."""
    cache_file = (cache_dir / "graphql" / f"{repo_slug.replace('/', '__')}.history.json") if cache_dir else None
    if cache_file and cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    stats: dict[str, dict[str, Any]] = {}
    cursor: str | None = None
    qualified = f"refs/heads/{default_branch}"
    while True:
        args = [
            "api", "graphql",
            "-F", f"owner={ORG}",
            "-F", f"name={repo_slug}",
            "-F", f"branch={qualified}",
            "-f", f"query={HISTORY_GRAPHQL_QUERY}",
        ]
        if cursor:
            args.extend(["-F", f"cursor={cursor}"])
        data = _run_gh_json(args, retries=4)
        hist = (((((data or {}).get("data") or {}).get("repository") or {}).get("ref") or {}).get("target") or {}).get("history") or {}
        for node in hist.get("nodes") or []:
            if not isinstance(node, dict) or not node.get("oid"):
                continue
            auth = node.get("author") or {}
            login = ((auth.get("user") or {}).get("login") or "").strip()
            stats[node["oid"]] = {
                "oid": node["oid"],
                "additions": int(node.get("additions") or 0),
                "deletions": int(node.get("deletions") or 0),
                "changed_files": int(node.get("changedFilesIfAvailable") or 0),
                "login": login,
                "author_name": str(auth.get("name") or "").strip(),
                "author_email": str(auth.get("email") or "").strip(),
            }
        page = hist.get("pageInfo") or {}
        if not page.get("hasNextPage") or not page.get("endCursor"):
            break
        cursor = page["endCursor"]

    if cache_file:
        write_json(cache_file, stats)
    return stats


def fetch_pr_extra_commits_rest(repo_slug: str, pr_number: int) -> list[dict[str, Any]]:
    """Fallback for large PRs with >100 commits."""
    try:
        items = _run_gh_json(["api", "--paginate", f"repos/{ORG}/{repo_slug}/pulls/{pr_number}/commits?per_page=100"])
        if isinstance(items, list):
            return items
    except Exception:
        pass
    return []


def fetch_commit_files_rest(repo_slug: str, sha: str, cache: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if sha in cache:
        return cache[sha]
    try:
        data = _run_gh_json(["api", f"repos/{ORG}/{repo_slug}/commits/{sha}"])
        if isinstance(data, dict):
            cache[sha] = data
            return data
    except Exception:
        pass
    return None


def resolve_author_login(
    gh_login: str | None,
    name: str | None,
    email: str | None,
    unambiguous_email_to_login: dict[str, str],
    known_logins_by_low: dict[str, str] | None = None,
) -> str | None:
    """
    Resolves a commit author to either a GitHub `@login` or deterministic `git-<handle>`.
    Returns None for bots. NEVER merges two distinct GitHub accounts.
    """
    clean_login = str(gh_login or "").strip().lstrip("@")
    if is_bot_actor(login=clean_login, name=name, email=email):
        return None
    if clean_login:
        return clean_login
    e_low = str(email or "").strip().lower()
    if e_low and e_low in unambiguous_email_to_login:
        mapped = unambiguous_email_to_login[e_low]
        if not is_bot_actor(login=mapped, name=name, email=email):
            return mapped
    if known_logins_by_low:
        # Exact case-insensitive match of email local-part (or git author name) to an existing
        # GitHub login seen in this repository (e.g. `abbasajorlou1371@gmail.com` -> `abbasajorlou1371`)
        if e_low and "@" in e_low:
            local = e_low.split("@", 1)[0]
            if "+" in local and e_low.endswith("users.noreply.github.com"):
                local = local.split("+", 1)[1]
            if local in known_logins_by_low:
                return known_logins_by_low[local]
        n_low = str(name or "").strip().lstrip("@").lower()
        if n_low in known_logins_by_low:
            return known_logins_by_low[n_low]
    return normalize_git_handle(name, email)


def build_unambiguous_email_map(
    commit_stats: dict[str, dict[str, Any]],
    prs: list[dict[str, Any]],
) -> tuple[dict[str, str], dict[str, str]]:
    """
    Maps an email -> GitHub login ONLY if that exact email resolved to strictly ONE GitHub
    account across the repository (so two accounts sharing an email are never merged).
    Also returns `known_logins_by_low` for exact-login-match resolution.
    """
    email_logins: dict[str, set[str]] = defaultdict(set)
    login_case: dict[str, str] = {}

    def _rec(email: str | None, login: str | None) -> None:
        e = str(email or "").strip().lower()
        l = str(login or "").strip().lstrip("@")
        if l and not is_bot_actor(login=l, email=e):
            login_case.setdefault(l.lower(), l)
            if e:
                email_logins[e].add(l.lower())

    for st in commit_stats.values():
        _rec(st.get("author_email"), st.get("login"))
    for pr in prs:
        _rec(None, ((pr.get("author") or {}).get("login") or ""))
        _rec(None, ((pr.get("mergedBy") or {}).get("login") or ""))
        for cn in ((pr.get("commits") or {}).get("nodes") or []):
            c = (cn or {}).get("commit") or {}
            a = c.get("author") or {}
            _rec(a.get("email"), (a.get("user") or {}).get("login"))

    email_map = {
        e: login_case[next(iter(logins))]
        for e, logins in email_logins.items()
        if len(logins) == 1
    }
    return email_map, login_case


def extract_live_credited_prs(completions_doc: dict[str, Any]) -> tuple[dict[str, set[int]], dict[str, str]]:
    credited: dict[str, set[int]] = defaultdict(set)
    login_to_cid: dict[str, str] = {}
    for c in (completions_doc or {}).get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = str(c.get("github") or "").strip().lstrip("@")
        if gh and is_valid_citizen_id(cid):
            login_to_cid[gh.lower()] = cid
        repo = re.sub(r"^WORLD-OF-METARANG/", "", str(c.get("target_repo") or ""), flags=re.I).strip().lower()
        m = re.search(r"/pull/(\d+)", str(c.get("pr_url") or ""), flags=re.I)
        if repo and m:
            credited[repo].add(int(m.group(1)))
    return credited, login_to_cid


def extract_faulty_prs_from_accountability(accountability_doc: dict[str, Any]) -> tuple[dict[tuple[str, int], list[str]], dict[tuple[str, str], list[str]]]:
    faulty_prs: dict[tuple[str, int], list[str]] = defaultdict(list)
    faulty_shas: dict[tuple[str, str], list[str]] = defaultdict(list)
    for rec in (accountability_doc or {}).get("records", []):
        inc_id = str(rec.get("incident_id") or "").strip()
        if not inc_id:
            continue
        repo = re.sub(
            r"^WORLD-OF-METARANG/",
            "",
            str(rec.get("pilot_repo") or rec.get("repository") or ""),
            flags=re.I,
        ).strip().lower()
        if not repo:
            continue
        for ic in rec.get("introducing_commits") or []:
            prn = ic.get("pr_number")
            if prn is not None:
                try:
                    faulty_prs[(repo, int(prn))].append(inc_id)
                except ValueError:
                    pass
            sha = str(ic.get("sha") or "").strip().lower()
            if sha:
                faulty_shas[(repo, sha)].append(inc_id)
        pm = rec.get("preview_miss_reviewer") or {}
        if pm.get("pr_number") is not None:
            try:
                faulty_prs[(repo, int(pm["pr_number"]))].append(inc_id)
            except ValueError:
                pass
    return faulty_prs, faulty_shas


def _iso_to_ts(iso_str: str) -> float:
    s = str(iso_str or "").strip()
    if not s:
        return 0.0
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def audit_single_repository(
    repo_entry: dict[str, Any],
    credited_prs: dict[str, set[int]],
    login_to_cid: dict[str, str],
    faulty_prs: dict[tuple[str, int], list[str]],
    faulty_shas: dict[tuple[str, str], list[str]],
    cache_dir: pathlib.Path,
) -> dict[str, Any]:
    repo_slug = str(repo_entry.get("name") or repo_entry.get("repo_slug") or "").strip()
    science_branch = str(repo_entry.get("science_branch") or "devops-cybersecurity").strip()
    repo_code = get_repo_code(repo_slug)
    repo_low = repo_slug.lower()
    live_pr_set = credited_prs.get(repo_low, set())

    bare_path, default_branch = ensure_bare_main_clone(repo_slug, cache_dir)
    local_hist = parse_local_main_history(bare_path, default_branch)
    reachable_shas: set[str] = local_hist["reachable"]
    first_parent: list[dict[str, Any]] = local_hist["first_parent"]
    files_by_sha: dict[str, list[str]] = local_hist["files_by_sha"]
    first_parent_shas = {c["sha"] for c in first_parent}

    all_merged_prs = fetch_merged_prs_graphql(repo_slug, cache_dir=cache_dir)
    commit_stats = fetch_main_commit_stats_graphql(repo_slug, default_branch, cache_dir=cache_dir)
    unambiguous_email_map, known_logins_by_low = build_unambiguous_email_map(commit_stats, all_merged_prs)

    # Filter strictly to PRs whose merge commit landed on `origin/main` first-parent
    # (or baseRefName == default_branch and reachable on main, never unmerged staging/dev).
    main_prs: list[dict[str, Any]] = []
    pr_by_merge_sha: dict[str, dict[str, Any]] = {}
    pr_by_number: dict[int, dict[str, Any]] = {}

    for pr in all_merged_prs:
        num = int(pr["number"])
        m_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        base_ref = str(pr.get("baseRefName") or "").strip()
        on_main_first_parent = bool(m_oid and m_oid in first_parent_shas)
        on_main_base = bool(m_oid and m_oid in reachable_shas and base_ref == default_branch)
        if not (on_main_first_parent or on_main_base):
            continue
        main_prs.append(pr)
        pr_by_merge_sha[m_oid] = pr
        pr_by_number[num] = pr

    # Also match first-parent commits that reference `(#N)` or `Merge pull request #N` to a main PR
    matched_fp_shas: set[str] = set(pr_by_merge_sha.keys())
    for c in first_parent:
        sha = c["sha"]
        if sha in matched_fp_shas:
            continue
        m_mpr = MERGE_PR_SUBJECT_RE.search(c["subject"])
        m_sq = PR_NUM_IN_SUBJECT_RE.search(c["subject"])
        cand_num = int(m_mpr.group(1)) if m_mpr else (int(m_sq.group(1)) if m_sq else None)
        if cand_num and cand_num in pr_by_number:
            matched_fp_shas.add(sha)

    # Pass 1: Detect reverts across main PRs and direct-push first-parent commits
    reverted_pr_numbers: dict[int, str] = {}
    reverted_commit_shas: dict[str, str] = {}
    revert_pr_numbers: set[int] = set()
    revert_commit_shas: set[str] = set()

    for pr in main_prs:
        num = int(pr["number"])
        if num in live_pr_set:
            continue
        commits_nodes = ((pr.get("commits") or {}).get("nodes") or [])
        body_concat = "\n".join(
            f"{((cn or {}).get('commit') or {}).get('messageHeadline', '')}\n{((cn or {}).get('commit') or {}).get('messageBody', '')}"
            for cn in commits_nodes
        )
        is_rev, rev_shas, rev_prs = detect_revert_target(pr.get("title") or "", body_concat)
        if is_rev:
            revert_pr_numbers.add(num)
            for rp in rev_prs:
                reverted_pr_numbers[rp] = f"PR #{num}"
            for rsha in rev_shas:
                reverted_commit_shas[rsha[:7]] = f"PR #{num}"

    for c in first_parent:
        if c["sha"] in matched_fp_shas:
            continue
        is_rev, rev_shas, rev_prs = detect_revert_target(c["subject"], c["body"])
        if is_rev:
            revert_commit_shas.add(c["sha"])
            for rp in rev_prs:
                reverted_pr_numbers[rp] = f"commit {c['sha'][:7]}"
            for rsha in rev_shas:
                reverted_commit_shas[rsha[:7]] = f"commit {c['sha'][:7]}"

    rest_commit_cache: dict[str, dict[str, Any]] = {}
    raw_work_units: list[dict[str, Any]] = []
    live_pr_supervisor_reviews: list[dict[str, Any]] = []

    # Pass 2: Process every main PR (live PRs skip historical authoring XP, but still evaluate +20% supervisor reviews)
    for pr in sorted(main_prs, key=lambda p: (str(p.get("mergedAt") or ""), int(p.get("number") or 0))):
        num = int(pr["number"])
        pr_author_login = ((pr.get("author") or {}).get("login") or "").strip()
        merged_by_login = ((pr.get("mergedBy") or {}).get("login") or "").strip()
        merge_oid = ((pr.get("mergeCommit") or {}).get("oid") or "").strip()
        pr_title = str(pr.get("title") or f"PR #{num}").strip()
        pr_url = str(pr.get("url") or f"https://github.com/{ORG}/{repo_slug}/pull/{num}").strip()
        merged_at = str(pr.get("mergedAt") or "").strip()

        # Collect PR files (effective vs ignored)
        pr_file_nodes = ((pr.get("files") or {}).get("nodes") or [])
        all_files = [str(fn.get("path") or "").strip() for fn in pr_file_nodes if isinstance(fn, dict) and fn.get("path")]
        if not all_files and merge_oid in files_by_sha:
            all_files = list(files_by_sha[merge_oid])
        eff_files_nodes = [fn for fn in pr_file_nodes if isinstance(fn, dict) and fn.get("path") and not is_ignored_path(fn["path"])]
        eff_files = [f for f in all_files if not is_ignored_path(f)]

        if eff_files_nodes:
            eff_add = sum(int(fn.get("additions") or 0) for fn in eff_files_nodes)
            eff_del = sum(int(fn.get("deletions") or 0) for fn in eff_files_nodes)
            eff_file_cnt = len(eff_files_nodes)
        else:
            raw_add = int(pr.get("additions") or 0)
            raw_del = int(pr.get("deletions") or 0)
            ratio = (len(eff_files) / max(len(all_files), 1)) if all_files else 1.0
            eff_add = int(round(raw_add * ratio))
            eff_del = int(round(raw_del * ratio))
            eff_file_cnt = len(eff_files) if all_files else int(pr.get("changedFiles") or 0)

        if num in live_pr_set:
            # Already credited in verified-completions.json for authoring XP; check distinct human supervisor review only
            _, live_base_xp = classify_tier(eff_add + eff_del, eff_file_cnt)
            live_authors_low: set[str] = set()
            if pr_author_login and not is_bot_actor(login=pr_author_login):
                live_authors_low.add(pr_author_login.lower())
            for cn in ((pr.get("commits") or {}).get("nodes") or []):
                ca = ((cn or {}).get("commit") or {}).get("author") or {}
                la = resolve_author_login((ca.get("user") or {}).get("login"), ca.get("name"), ca.get("email"), unambiguous_email_map, known_logins_by_low)
                if la:
                    live_authors_low.add(la.lower())
            approved_revs = [
                str(((rv or {}).get("author") or {}).get("login") or "").strip()
                for rv in ((pr.get("reviews") or {}).get("nodes") or [])
                if isinstance(rv, dict) and str(rv.get("state") or "").upper() == "APPROVED"
            ]
            live_sups = compute_supervisor_credits(
                repo_slug=repo_slug,
                pr_number=num,
                base_xp=live_base_xp,
                code_authors_lower=live_authors_low,
                approved_reviewers=approved_revs,
                merged_by=merged_by_login,
                faulty_prs=faulty_prs,
                login_to_cid=login_to_cid,
                reverted_net_zero=False,
            )
            for s_idx, sr in enumerate(live_sups, start=1):
                live_pr_supervisor_reviews.append({
                    "review_uid": f"SUP-{repo_code}-LIVE-PR-{num:04d}-{s_idx}",
                    "historical_task_uid": f"LIVE-PR-{repo_code}-{num:04d}",
                    "target_repo": repo_slug,
                    "science_branch": science_branch,
                    "pr_number": num,
                    "pr_url": pr_url,
                    "pr_title": pr_title,
                    "merged_at": merged_at,
                    "pr_authors": sorted(live_authors_low) if not pr_author_login else [pr_author_login],
                    "reviewer_login": sr["reviewer_login"],
                    "citizen_id": sr["citizen_id"],
                    "role": sr["role"],
                    "pr_base_xp": live_base_xp,
                    "bonus_pct": sr["bonus_pct"],
                    "awarded_xp": sr["awarded_xp"],
                    "status": sr["status"],
                    "linked_incident_ids": sr["linked_incident_ids"],
                    "reason": sr["reason"],
                })
            continue

        # Collect PR commits
        commits_conn = pr.get("commits") or {}
        commit_objs: list[dict[str, Any]] = []
        for cn in commits_conn.get("nodes") or []:
            c = (cn or {}).get("commit")
            if isinstance(c, dict) and c.get("oid"):
                commit_objs.append(c)
        if (commits_conn.get("pageInfo") or {}).get("hasNextPage"):
            # Paginate via REST for >100 commit PRs
            seen_oids = {c["oid"] for c in commit_objs}
            for rc in fetch_pr_extra_commits_rest(repo_slug, num):
                oid = rc.get("sha")
                if not oid or oid in seen_oids:
                    continue
                seen_oids.add(oid)
                cm = rc.get("commit") or {}
                msg_lines = str(cm.get("message") or "").splitlines()
                commit_objs.append({
                    "oid": oid,
                    "messageHeadline": msg_lines[0] if msg_lines else "",
                    "messageBody": "\n".join(msg_lines[1:]) if len(msg_lines) > 1 else "",
                    "additions": 0,
                    "deletions": 0,
                    "changedFilesIfAvailable": len(files_by_sha.get(oid, [])),
                    "authoredDate": (cm.get("author") or {}).get("date", ""),
                    "parents": {"totalCount": len(rc.get("parents") or [])},
                    "author": {
                        "name": (cm.get("author") or {}).get("name", ""),
                        "email": (cm.get("author") or {}).get("email", ""),
                        "user": {"login": ((rc.get("author") or {}).get("login") or "")},
                    },
                })

        # Determine human contributors & multi-author weights
        commit_author_candidates: list[tuple[dict[str, Any], list[str]]] = []
        distinct_humans: set[str] = set()
        human_case_map: dict[str, str] = {}

        for c in commit_objs:
            headline = str(c.get("messageHeadline") or "").strip()
            body = str(c.get("messageBody") or "").strip()
            p_cnt = int(((c.get("parents") or {}).get("totalCount") or 1))
            if p_cnt >= 2 and MERGE_BACK_RE.search(headline):
                continue
            auth = c.get("author") or {}
            c_login = ((auth.get("user") or {}).get("login") or "").strip()
            c_name = str(auth.get("name") or "").strip()
            c_email = str(auth.get("email") or "").strip()
            primary_actor = resolve_author_login(c_login, c_name, c_email, unambiguous_email_map, known_logins_by_low)

            actors: list[str] = []
            if primary_actor:
                actors.append(primary_actor)
            for co_name, co_email in CO_AUTHOR_RE.findall(body):
                co_actor = resolve_author_login(None, co_name.strip(), co_email.strip(), unambiguous_email_map, known_logins_by_low)
                if co_actor and co_actor.lower() not in {a.lower() for a in actors}:
                    actors.append(co_actor)

            if not actors:
                continue
            for a in actors:
                distinct_humans.add(a.lower())
                human_case_map.setdefault(a.lower(), a)
            commit_author_candidates.append((c, actors))

        # Fallback to PR author if commits had no non-merge human commit (e.g. squash-merged with empty commit list)
        if not distinct_humans:
            pr_actor = resolve_author_login(pr_author_login, None, None, unambiguous_email_map, known_logins_by_low)
            if not pr_actor:
                # Pure bot PR -> exclude completely
                continue
            distinct_humans.add(pr_actor.lower())
            human_case_map[pr_actor.lower()] = pr_actor

        # Compute exact per-contributor weights (fetching REST per-file stats ONLY for multi-author PRs!)
        is_multi_author = len(distinct_humans) > 1
        weights_by_low: dict[str, float] = defaultdict(float)
        commits_cnt_by_low: dict[str, int] = defaultdict(int)

        if is_multi_author and commit_author_candidates:
            for c, actors in commit_author_candidates:
                oid = c["oid"]
                c_files = files_by_sha.get(oid, [])
                c_add = int(c.get("additions") or 0)
                c_del = int(c.get("deletions") or 0)
                c_fc = int(c.get("changedFilesIfAvailable") or len(c_files))

                # Use exact per-file REST stats when commit touches ignored paths or lacks GraphQL stats (<= 60 commits)
                has_ignored = any(is_ignored_path(f) for f in c_files)
                if (has_ignored or (c_add == 0 and c_del == 0)) and len(commit_author_candidates) <= 60:
                    rest_c = fetch_commit_files_rest(repo_slug, oid, rest_commit_cache)
                    if rest_c and isinstance(rest_c.get("files"), list):
                        eff_rest_files = [
                            rf for rf in rest_c["files"]
                            if isinstance(rf, dict) and rf.get("filename") and not is_ignored_path(rf["filename"])
                        ]
                        c_eff_add = sum(int(rf.get("additions") or 0) for rf in eff_rest_files)
                        c_eff_del = sum(int(rf.get("deletions") or 0) for rf in eff_rest_files)
                        c_eff_fc = len(eff_rest_files)
                        w = float(c_eff_add + c_eff_del + 10 * c_eff_fc)
                    else:
                        eff_cf = [f for f in c_files if not is_ignored_path(f)]
                        ratio = (len(eff_cf) / max(len(c_files), 1)) if c_files else 1.0
                        w = float((c_add + c_del) * ratio + 10 * len(eff_cf))
                else:
                    eff_cf = [f for f in c_files if not is_ignored_path(f)]
                    ratio = (len(eff_cf) / max(len(c_files), 1)) if c_files else 1.0
                    c_eff_fc = len(eff_cf) if c_files else c_fc
                    w = float((c_add + c_del) * ratio + 10 * c_eff_fc)

                share_w = w / len(actors)
                for a in actors:
                    weights_by_low[a.lower()] += share_w
                    commits_cnt_by_low[a.lower()] += 1
        else:
            sole_low = next(iter(distinct_humans))
            weights_by_low[sole_low] = float(max(1, eff_add + eff_del + 10 * eff_file_cnt))
            commits_cnt_by_low[sole_low] = max(1, len(commit_author_candidates))

        # Prune strictly zero-weight contributors if at least one contributor has positive effective weight
        if any(w > 0.0 for w in weights_by_low.values()):
            weights_by_low = {low: w for low, w in weights_by_low.items() if w > 0.0}

        # Check revert & mass-format cap
        is_reverted = (num in revert_pr_numbers) or (num in reverted_pr_numbers) or (merge_oid[:7] in reverted_commit_shas)
        reverted_by = (
            "SELF_REVERT_PR" if num in revert_pr_numbers
            else reverted_pr_numbers.get(num) or reverted_commit_shas.get(merge_oid[:7])
        )
        commit_msgs = [str(c.get("messageHeadline") or "") for c in commit_objs]
        mass_fmt = False if is_reverted else detect_mass_format_sweep(pr_title, commit_msgs, all_files, eff_add, eff_del)
        tier, base_xp = classify_tier(eff_add + eff_del, eff_file_cnt, mass_format_capped=mass_fmt, reverted_net_zero=is_reverted)
        delivery_type = "REVERTED_NET_ZERO" if is_reverted else "MERGED_PR"
        mult = 0.0 if is_reverted else 1.0
        pool_xp = round(base_xp * mult, 1)

        # Allocate contributor shares (sum == 100.0%, sum(awarded_xp) == pool_xp)
        weights_named = {human_case_map[low]: w for low, w in weights_by_low.items()}
        allocs = allocate_proportional_shares(weights_named, pool_xp)
        contributors_list = [
            {
                "github": al["login"],
                "citizen_id": login_to_cid.get(al["login"].lower(), "PENDING_CITIZEN_ID"),
                "share_pct": al["share_pct"],
                "awarded_xp": al["awarded_xp"],
                "commits_count": commits_cnt_by_low.get(al["login"].lower(), 1),
                "effective_weight": al["effective_weight"],
            }
            for al in allocs
        ]

        # Supervisor / Human Final Code Arbiter Credit (+20%)
        code_authors_low = {c["github"].lower() for c in contributors_list}
        if pr_author_login and not is_bot_actor(login=pr_author_login):
            code_authors_low.add(pr_author_login.lower())
        approved_revs = [
            str(((rv or {}).get("author") or {}).get("login") or "").strip()
            for rv in ((pr.get("reviews") or {}).get("nodes") or [])
            if isinstance(rv, dict) and str(rv.get("state") or "").upper() == "APPROVED"
        ]
        sup_credits = compute_supervisor_credits(
            repo_slug=repo_slug,
            pr_number=num,
            base_xp=base_xp,
            code_authors_lower=code_authors_low,
            approved_reviewers=approved_revs,
            merged_by=merged_by_login,
            faulty_prs=faulty_prs,
            login_to_cid=login_to_cid,
            reverted_net_zero=is_reverted,
        )

        linked_incs = sorted(set(faulty_prs.get((repo_low, num), [])))
        cap_dom, feat_mod, title_en, title_fa = infer_capability_and_titles(
            repo_slug, pr_title, eff_files or all_files, science_branch, delivery_type, pr_number=num
        )

        raw_work_units.append({
            "sort_ts": merged_at or "1970-01-01T00:00:00Z",
            "sort_key": (merged_at or "", 0, num),
            "repo_slug": repo_slug,
            "repo_code": repo_code,
            "science_branch": science_branch,
            "capability_domain": cap_dom,
            "feature_module": feat_mod,
            "raw_title": pr_title,
            "title_en": title_en,
            "title_fa": title_fa,
            "delivery_type": delivery_type,
            "delivery_mode": "merged_pr",
            "source_pr_or_commits": {
                "pr_number": num,
                "pr_url": pr_url,
                "merge_commit_sha": merge_oid,
                "commit_shas": [c["oid"] for c in commit_objs] or ([merge_oid] if merge_oid else []),
                "commit_count": max(1, len(commit_objs)),
            },
            "completed_at_utc": merged_at,
            "key_files_touched": (eff_files or all_files)[:15],
            "loc_changed": eff_add + eff_del,
            "files_changed": eff_file_cnt,
            "tier": tier,
            "raw_base_xp": base_xp,
            "delivery_multiplier": mult,
            "effective_pool_xp": pool_xp,
            "mass_format_capped": mass_fmt,
            "reverted_net_zero": is_reverted,
            "reverted_by": reverted_by,
            "is_multi_author": len(contributors_list) > 1,
            "contributors": contributors_list,
            "supervisor_reviews": sup_credits,
            "accountability_incidents": linked_incs,
        })

    # Pass 3: Direct-push commits on `origin/main` first-parent history (excluding PR merges & bots)
    dp_commits: list[dict[str, Any]] = []
    for c in first_parent:
        sha = c["sha"]
        if sha in matched_fp_shas:
            continue
        if is_automated_commit_message(c["subject"]):
            continue
        # Skip pure merge-back commits on main
        if len(c["parents"]) >= 2 and MERGE_BACK_RE.search(c["subject"]):
            continue
        st = commit_stats.get(sha) or {}
        actor = resolve_author_login(st.get("login"), c["author_name"], c["author_email"], unambiguous_email_map, known_logins_by_low)
        if not actor:
            continue
        files = c["files"]
        eff_files = [f for f in files if not is_ignored_path(f)]
        raw_add = int(st.get("additions") or 0)
        raw_del = int(st.get("deletions") or 0)
        ratio = (len(eff_files) / max(len(files), 1)) if files else 1.0
        eff_add = int(round(raw_add * ratio))
        eff_del = int(round(raw_del * ratio))

        is_rev = (sha in revert_commit_shas) or (sha[:7] in reverted_commit_shas)
        rev_by = "SELF_REVERT_COMMIT" if sha in revert_commit_shas else reverted_commit_shas.get(sha[:7])
        dp_commits.append({
            "sha": sha,
            "actor": actor,
            "actor_low": actor.lower(),
            "committed_at": c["committed_at"] or c["authored_at"],
            "day": (c["committed_at"] or c["authored_at"])[:10],
            "ts": _iso_to_ts(c["committed_at"] or c["authored_at"]),
            "subject": c["subject"],
            "files": files,
            "eff_files": eff_files,
            "eff_add": eff_add,
            "eff_del": eff_del,
            "is_reverted": is_rev,
            "reverted_by": rev_by,
        })

    # Group consecutive direct pushes by same author on same UTC calendar day (reverts isolated)
    dp_groups: list[list[dict[str, Any]]] = []
    for item in dp_commits:
        if (
            dp_groups
            and not item["is_reverted"]
            and not dp_groups[-1][0]["is_reverted"]
            and dp_groups[-1][0]["actor_low"] == item["actor_low"]
            and dp_groups[-1][0]["day"] == item["day"]
            and abs(item["ts"] - dp_groups[-1][-1]["ts"]) <= 6 * 3600
        ):
            dp_groups[-1].append(item)
        else:
            dp_groups.append([item])

    for grp in dp_groups:
        actor = grp[0]["actor"]
        actor_low = grp[0]["actor_low"]
        is_reverted = grp[0]["is_reverted"]
        reverted_by = grp[0]["reverted_by"]
        all_files = list(dict.fromkeys(f for x in grp for f in x["files"]))
        eff_files = list(dict.fromkeys(f for x in grp for f in x["eff_files"]))
        eff_add = sum(x["eff_add"] for x in grp)
        eff_del = sum(x["eff_del"] for x in grp)
        eff_file_cnt = len(eff_files)
        shas = [x["sha"] for x in grp]
        subjects = [x["subject"] for x in grp]
        lead_title = subjects[-1] if subjects else f"Direct push ({len(shas)} commits)"
        last_iso = grp[-1]["committed_at"]
        head_sha = shas[-1]
        commit_url = f"https://github.com/{ORG}/{repo_slug}/commit/{head_sha}"

        mass_fmt = False if is_reverted else detect_mass_format_sweep(lead_title, subjects, all_files, eff_add, eff_del)
        tier, base_xp = classify_tier(eff_add + eff_del, eff_file_cnt, mass_format_capped=mass_fmt, reverted_net_zero=is_reverted)
        delivery_type = "REVERTED_NET_ZERO" if is_reverted else "DIRECT_PUSH_MAIN"
        mult = 0.0 if is_reverted else 0.5
        pool_xp = round(base_xp * mult, 1)

        linked_incs: list[str] = []
        for s in shas:
            linked_incs.extend(faulty_shas.get((repo_low, s.lower()), []))
        linked_incs = sorted(set(linked_incs))

        cap_dom, feat_mod, title_en, title_fa = infer_capability_and_titles(
            repo_slug, lead_title, eff_files or all_files, science_branch, delivery_type, pr_number=None
        )
        raw_work_units.append({
            "sort_ts": last_iso or "1970-01-01T00:00:00Z",
            "sort_key": (last_iso or "", 1, head_sha),
            "repo_slug": repo_slug,
            "repo_code": repo_code,
            "science_branch": science_branch,
            "capability_domain": cap_dom,
            "feature_module": feat_mod,
            "raw_title": lead_title,
            "title_en": title_en,
            "title_fa": title_fa,
            "delivery_type": delivery_type,
            "delivery_mode": "direct_push",
            "source_pr_or_commits": {
                "pr_number": None,
                "pr_url": commit_url,
                "merge_commit_sha": head_sha,
                "commit_shas": shas,
                "commit_count": len(shas),
            },
            "completed_at_utc": last_iso,
            "key_files_touched": (eff_files or all_files)[:15],
            "loc_changed": eff_add + eff_del,
            "files_changed": eff_file_cnt,
            "tier": tier,
            "raw_base_xp": base_xp,
            "delivery_multiplier": mult,
            "effective_pool_xp": pool_xp,
            "mass_format_capped": mass_fmt,
            "reverted_net_zero": is_reverted,
            "reverted_by": reverted_by,
            "is_multi_author": False,
            "contributors": [
                {
                    "github": actor,
                    "citizen_id": login_to_cid.get(actor_low, "PENDING_CITIZEN_ID"),
                    "share_pct": 100.0,
                    "awarded_xp": pool_xp,
                    "commits_count": len(shas),
                    "effective_weight": float(max(1, eff_add + eff_del + 10 * eff_file_cnt)),
                }
            ],
            "supervisor_reviews": [],
            "accountability_incidents": linked_incs,
        })

    # Pass 4: Assign deterministic chronological HT-<REPO_CODE>-<NNNN> IDs & emit deliverables
    raw_work_units.sort(key=lambda u: u["sort_key"])
    tasks: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []
    supervisor_reviews: list[dict[str, Any]] = []

    pr_seq = 0
    dp_seq = 0
    rev_seq = 0

    for idx, u in enumerate(raw_work_units, start=1):
        ht_uid = f"HT-{repo_code}-{idx:04d}"
        evolution_anchor = f"Evolves-From: {ht_uid}"
        src = u["source_pr_or_commits"]
        task_rec = {
            "historical_task_uid": ht_uid,
            "repo_slug": u["repo_slug"],
            "repo_code": u["repo_code"],
            "science_branch": u["science_branch"],
            "capability_domain": u["capability_domain"],
            "feature_module": u["feature_module"],
            "title_en": u["title_en"],
            "title_fa": u["title_fa"],
            "delivery_type": u["delivery_type"],
            "source_pr_or_commits": src,
            "completed_at_utc": u["completed_at_utc"],
            "key_files_touched": u["key_files_touched"],
            "loc_changed": u["loc_changed"],
            "files_changed": u["files_changed"],
            "tier": u["tier"],
            "raw_base_xp": u["raw_base_xp"],
            "delivery_multiplier": u["delivery_multiplier"],
            "effective_pool_xp": u["effective_pool_xp"],
            "mass_format_capped": u["mass_format_capped"],
            "reverted_net_zero": u["reverted_net_zero"],
            "reverted_by": u["reverted_by"],
            "is_multi_author": u["is_multi_author"],
            "contributors": u["contributors"],
            "supervisor_reviews": u["supervisor_reviews"],
            "accountability_incidents": u["accountability_incidents"],
            "evolution_ready_anchor": evolution_anchor,
        }
        tasks.append(task_rec)

        # Emit per-contributor historical-deliveries.json entries (skip REVERTED_NET_ZERO from positive deliveries)
        if not u["reverted_net_zero"]:
            if u["delivery_mode"] == "merged_pr":
                pr_seq += 1
                pr_num = src["pr_number"]
                for c_idx, c_entry in enumerate(u["contributors"], start=1):
                    suffix = f"-C{c_idx}" if len(u["contributors"]) > 1 else ""
                    share = c_entry["share_pct"]
                    pool_b = u["raw_base_xp"]
                    awd = c_entry["awarded_xp"]
                    if len(u["contributors"]) > 1:
                        en_f = f"{share:.2f}% share of {pool_b:,.0f} XP → +{awd:,.1f} XP (Multi-Author Merged PR)"
                        fa_f = f"سهم {to_persian_digits(f'{share:.2f}')}٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (PR چندنفره)"
                    else:
                        cap_tag_en = " [Mass-Format L1 Cap]" if u["mass_format_capped"] else ""
                        cap_tag_fa = " [سقف L1 فرمت انبوه]" if u["mass_format_capped"] else ""
                        en_f = f"100% of {pool_b:,.0f} XP → +{awd:,.1f} XP (Merged PR){cap_tag_en}"
                        fa_f = f"۱۰۰٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (PR مرج‌شده){cap_tag_fa}"
                    deliveries.append({
                        "delivery_uid": f"HIST-{repo_code}-PR-{pr_num:04d}{suffix}",
                        "historical_task_uid": ht_uid,
                        "evolution_ready_anchor": evolution_anchor,
                        "source_status": "Historical-Verified",
                        "target_repo": repo_slug,
                        "science_branch": science_branch,
                        "capability_domain": u["capability_domain"],
                        "feature_module": u["feature_module"],
                        "github": c_entry["github"],
                        "citizen_id": c_entry["citizen_id"],
                        "delivery_mode": "merged_pr",
                        "pr_number": pr_num,
                        "pr_url": src["pr_url"],
                        "commit_shas": src["commit_shas"],
                        "commit_count": c_entry["commits_count"],
                        "merged_at": u["completed_at_utc"],
                        "title": u["raw_title"],
                        "tier": u["tier"],
                        "loc_changed": u["loc_changed"],
                        "files_changed": u["files_changed"],
                        "pool_base_xp": pool_b,
                        "share_pct": share,
                        "is_multi_author": len(u["contributors"]) > 1,
                        "mass_format_capped": u["mass_format_capped"],
                        "base_xp": pool_b,
                        "delivery_multiplier": 1.0,
                        "awarded_xp": awd,
                        "xp_formula_en": en_f,
                        "xp_formula_fa": fa_f,
                    })
            else:
                dp_seq += 1
                c_entry = u["contributors"][0]
                pool_b = u["raw_base_xp"]
                awd = c_entry["awarded_xp"]
                cap_tag_en = " [Mass-Format L1 Cap]" if u["mass_format_capped"] else ""
                cap_tag_fa = " [سقف L1 فرمت انبوه]" if u["mass_format_capped"] else ""
                deliveries.append({
                    "delivery_uid": f"HIST-{repo_code}-DP-{dp_seq:04d}",
                    "historical_task_uid": ht_uid,
                    "evolution_ready_anchor": evolution_anchor,
                    "source_status": "Historical-Verified",
                    "target_repo": repo_slug,
                    "science_branch": science_branch,
                    "capability_domain": u["capability_domain"],
                    "feature_module": u["feature_module"],
                    "github": c_entry["github"],
                    "citizen_id": c_entry["citizen_id"],
                    "delivery_mode": "direct_push",
                    "pr_number": None,
                    "pr_url": src["pr_url"],
                    "commit_shas": src["commit_shas"],
                    "commit_count": src["commit_count"],
                    "merged_at": u["completed_at_utc"],
                    "title": u["raw_title"],
                    "tier": u["tier"],
                    "loc_changed": u["loc_changed"],
                    "files_changed": u["files_changed"],
                    "pool_base_xp": pool_b,
                    "share_pct": 100.0,
                    "is_multi_author": False,
                    "mass_format_capped": u["mass_format_capped"],
                    "base_xp": pool_b,
                    "delivery_multiplier": 0.5,
                    "awarded_xp": awd,
                    "xp_formula_en": f"50% of {pool_b:,.0f} XP → +{awd:,.1f} XP (Direct Push){cap_tag_en}",
                    "xp_formula_fa": f"۵۰٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (پوش مستقیم){cap_tag_fa}",
                })

            # Emit supervisor review records
            for s_idx, sr in enumerate(u["supervisor_reviews"], start=1):
                rev_seq += 1
                supervisor_reviews.append({
                    "review_uid": f"SUP-{repo_code}-PR-{src['pr_number']:04d}-{s_idx}",
                    "historical_task_uid": ht_uid,
                    "target_repo": repo_slug,
                    "science_branch": science_branch,
                    "pr_number": src["pr_number"],
                    "pr_url": src["pr_url"],
                    "pr_title": u["raw_title"],
                    "merged_at": u["completed_at_utc"],
                    "pr_authors": [c["github"] for c in u["contributors"]],
                    "reviewer_login": sr["reviewer_login"],
                    "citizen_id": sr["citizen_id"],
                    "role": sr["role"],
                    "pr_base_xp": u["raw_base_xp"],
                    "bonus_pct": sr["bonus_pct"],
                    "awarded_xp": sr["awarded_xp"],
                    "status": sr["status"],
                    "linked_incident_ids": sr["linked_incident_ids"],
                    "reason": sr["reason"],
                })

    supervisor_reviews.extend(live_pr_supervisor_reviews)
    supervisor_reviews.sort(key=lambda r: (str(r.get("merged_at") or ""), int(r.get("pr_number") or 0), str(r.get("review_uid") or "")))

    summary = {
        "repo_slug": repo_slug,
        "repo_code": repo_code,
        "default_branch": default_branch,
        "science_branch": science_branch,
        "main_commits_total": len(reachable_shas),
        "main_first_parent_commits": len(first_parent),
        "main_merged_prs_total": len(main_prs),
        "live_credited_prs_excluded": sorted(live_pr_set),
        "historical_tasks_count": len(tasks),
        "merged_pr_tasks": sum(1 for t in tasks if t["delivery_type"] == "MERGED_PR"),
        "direct_push_tasks": sum(1 for t in tasks if t["delivery_type"] == "DIRECT_PUSH_MAIN"),
        "reverted_net_zero_tasks": sum(1 for t in tasks if t["reverted_net_zero"]),
        "mass_format_capped_tasks": sum(1 for t in tasks if t["mass_format_capped"]),
        "multi_author_pr_tasks": sum(1 for t in tasks if t["is_multi_author"]),
        "supervisor_reviews_awarded": sum(1 for r in supervisor_reviews if r["status"] == "AWARDED_DEFECT_FREE"),
        "supervisor_reviews_denied_faulty": sum(1 for r in supervisor_reviews if r["status"] == "DENIED_FAULTY_PR"),
        "total_historical_xp": round(sum(d["awarded_xp"] for d in deliveries), 1),
        "total_supervisor_xp": round(sum(r["awarded_xp"] for r in supervisor_reviews), 1),
    }

    return {
        "summary": summary,
        "tasks": tasks,
        "deliveries": deliveries,
        "supervisor_reviews": supervisor_reviews,
    }


def validate_catalog_invariants(catalog_doc: dict[str, Any]) -> list[str]:
    """Validates core mathematical & schema invariants on the generated catalog."""
    errors: list[str] = []
    seen_uids: set[str] = set()
    for t in catalog_doc.get("tasks", []):
        uid = t.get("historical_task_uid", "")
        if not re.fullmatch(r"HT-[A-Z0-9]+-[0-9]{4,}", uid):
            errors.append(f"Invalid HT UID: {uid}")
        if uid in seen_uids:
            errors.append(f"Duplicate HT UID: {uid}")
        seen_uids.add(uid)
        if t.get("evolution_ready_anchor") != f"Evolves-From: {uid}":
            errors.append(f"Mismatched evolution_ready_anchor on {uid}")
        if t.get("reverted_net_zero"):
            if float(t.get("effective_pool_xp", 0)) != 0.0:
                errors.append(f"Reverted task {uid} has non-zero pool XP")
        if t.get("mass_format_capped") and not t.get("reverted_net_zero"):
            if t.get("tier") != "L1" or float(t.get("raw_base_xp", 0)) > 150.0:
                errors.append(f"Mass-format task {uid} exceeds L1 cap")
        contribs = t.get("contributors") or []
        if contribs:
            pct_sum = round(sum(float(c.get("share_pct", 0)) for c in contribs), 2)
            if abs(pct_sum - 100.0) > 0.02:
                errors.append(f"Share % sum != 100.0 on {uid}: {pct_sum}")
            awd_sum = round(sum(float(c.get("awarded_xp", 0)) for c in contribs), 1)
            if abs(awd_sum - float(t.get("effective_pool_xp", 0))) > 0.2:
                errors.append(f"Awarded XP sum mismatch on {uid}: {awd_sum} vs {t.get('effective_pool_xp')}")
        sups = t.get("supervisor_reviews") or []
        if sups:
            pct_sup = round(sum(float(s.get("bonus_pct", 0)) for s in sups), 2)
            if pct_sup > 20.02:
                errors.append(f"Supervisor bonus > 20% on {uid}: {pct_sup}")
            if t.get("accountability_incidents"):
                for s in sups:
                    if float(s.get("awarded_xp", 0)) != 0.0:
                        errors.append(f"Faulty PR {uid} granted non-zero supervisor bonus")
    return errors


def write_json(path: pathlib.Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def run_audit(
    repo_filter: str | None = None,
    all_active_repos: bool = False,
    cache_dir: pathlib.Path = DEFAULT_CACHE_DIR,
    write_ledgers: bool = False,
    max_workers: int = 6,
    pilot_report_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    registry = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
    completions = json.loads((ROOT / "ledger/verified-completions.json").read_text(encoding="utf-8"))
    accountability_path = ROOT / "ledger/accountability-log.json"
    accountability = json.loads(accountability_path.read_text(encoding="utf-8")) if accountability_path.exists() else {"records": []}

    credited_prs, login_to_cid = extract_live_credited_prs(completions)
    faulty_prs, faulty_shas = extract_faulty_prs_from_accountability(accountability)

    all_repos = registry.get("repositories", [])
    if repo_filter:
        clean_target = repo_filter.replace(f"{ORG}/", "").strip().lower()
        target_repos = [r for r in all_repos if str(r.get("name") or "").strip().lower() == clean_target]
        if not target_repos:
            raise SystemExit(f"Repository '{repo_filter}' not found in schema/repo-registry.json")
    elif all_active_repos:
        target_repos = [r for r in all_repos if str(r.get("migration_status") or "active").lower() != "archived"]
    else:
        raise SystemExit("Specify either --repo <slug> or --all-active-repos")

    # Verify unique repo codes
    codes_seen: dict[str, str] = {}
    for r in target_repos:
        slug = r["name"]
        code = get_repo_code(slug)
        if code in codes_seen:
            raise RuntimeError(f"Duplicate repo code {code} for {slug} and {codes_seen[code]}")
        codes_seen[code] = slug

    results_by_repo: dict[str, dict[str, Any]] = {}
    if len(target_repos) == 1 or max_workers <= 1:
        for r in target_repos:
            slug = r["name"]
            print(f"[AUDIT] Auditing {ORG}/{slug} (main-only)...", flush=True)
            results_by_repo[slug] = audit_single_repository(r, credited_prs, login_to_cid, faulty_prs, faulty_shas, cache_dir)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {
                pool.submit(audit_single_repository, r, credited_prs, login_to_cid, faulty_prs, faulty_shas, cache_dir): r["name"]
                for r in target_repos
            }
            for fut in concurrent.futures.as_completed(futs):
                slug = futs[fut]
                res = fut.result()
                results_by_repo[slug] = res
                s = res["summary"]
                print(
                    f"[AUDIT] {slug}: {s['historical_tasks_count']} HT-* "
                    f"(PR={s['merged_pr_tasks']}, DP={s['direct_push_tasks']}, Multi={s['multi_author_pr_tasks']}, "
                    f"Rev0={s['reverted_net_zero_tasks']}, L1Cap={s['mass_format_capped_tasks']}, "
                    f"Sup+20%={s['supervisor_reviews_awarded']}/{s['supervisor_reviews_denied_faulty']}denied)",
                    flush=True,
                )

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    all_tasks: list[dict[str, Any]] = []
    all_deliveries: list[dict[str, Any]] = []
    all_sup_reviews: list[dict[str, Any]] = []
    repo_summaries: dict[str, Any] = {}

    for r in target_repos:
        slug = r["name"]
        res = results_by_repo[slug]
        repo_summaries[slug] = res["summary"]
        all_tasks.extend(res["tasks"])
        all_deliveries.extend(res["deliveries"])
        all_sup_reviews.extend(res["supervisor_reviews"])

    catalog_doc = {
        "schema_version": "1.0.0",
        "task_uid": "MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS",
        "generated_at": now_iso,
        "total_repositories_audited": len(target_repos),
        "total_historical_tasks": len(all_tasks),
        "policy": {
            "scope": "origin/main strictly (unmerged staging/dev/feature branches excluded)",
            "tiers_base_xp": {k: int(v) for k, v in TIERS_BASE_XP.items()},
            "merged_pr_multiplier": 1.0,
            "direct_push_multiplier": 0.5,
            "supervisor_arbiter_bonus_pct": 20.0,
            "mass_format_tier_cap": "L1 (150 XP base)",
            "revert_policy": "REVERTED_NET_ZERO (0 XP)",
            "identity_policy": "1 Account = 1 Independent Profile (no account merging; git-<handle> fallback; bots excluded)",
            "evolution_anchor_format": "Evolves-From: HT-<REPO_CODE>-<NNNN>",
        },
        "repositories_summary": repo_summaries,
        "tasks": all_tasks,
    }

    inv_errors = validate_catalog_invariants(catalog_doc)
    if inv_errors:
        raise RuntimeError("Historical catalog invariant failures:\n" + "\n".join(inv_errors[:25]))

    excluded_prs_map = {k: sorted(v) for k, v in sorted(credited_prs.items()) if v}
    deliveries_doc = {
        "schema_version": "3.0.0",
        "task_uid": "MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS",
        "pilot_task_uid": "MR-RESUME-PILOT-01",
        "updated_at": now_iso,
        "total_repositories_indexed": len(target_repos),
        "repositories_indexed": [r["name"] for r in target_repos],
        "scoring_policy": {
            "tiers_base_xp": {k: int(v) for k, v in TIERS_BASE_XP.items()},
            "merged_pr_multiplier": 1.0,
            "direct_push_multiplier": 0.5,
            "supervisor_arbiter_bonus_pct": 20.0,
            "mass_format_tier_cap": "L1",
            "revert_policy": "REVERTED_NET_ZERO",
            "deduplication_source": "ledger/verified-completions.json",
            "excluded_bot_logins": sorted(BOT_LOGINS_EXACT),
            "excluded_already_credited_prs": excluded_prs_map,
        },
        "deliveries": all_deliveries,
    }

    supervisor_doc = {
        "schema_version": "1.0.0",
        "task_uid": "MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS",
        "updated_at": now_iso,
        "bonus_rate_pct": 20.0,
        "faulty_pr_policy": "0 XP positive bonus when PR introduced attributed fault in ledger/accountability-log.json (-33% Preview Miss applies)",
        "total_reviews_evaluated": len(all_sup_reviews),
        "total_awarded_count": sum(1 for r in all_sup_reviews if r["status"] == "AWARDED_DEFECT_FREE"),
        "total_denied_faulty_count": sum(1 for r in all_sup_reviews if r["status"] == "DENIED_FAULTY_PR"),
        "total_awarded_xp": round(sum(float(r["awarded_xp"]) for r in all_sup_reviews), 1),
        "reviews": all_sup_reviews,
    }

    if write_ledgers:
        write_json(ROOT / "ledger/historical-tasks-catalog.json", catalog_doc)
        write_json(ROOT / "ledger/historical-deliveries.json", deliveries_doc)
        write_json(ROOT / "ledger/supervisor-reviews.json", supervisor_doc)

    if pilot_report_path:
        write_json(pilot_report_path, {
            "catalog": catalog_doc,
            "deliveries_count": len(all_deliveries),
            "supervisor_reviews": supervisor_doc,
        })

    return {
        "catalog": catalog_doc,
        "deliveries": deliveries_doc,
        "supervisor_reviews": supervisor_doc,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deep origin/main historical auditor for WORLD-OF-METARANG (41 repos).")
    parser.add_argument("--repo", help="Audit a single repository slug (e.g., web-nextjs).")
    parser.add_argument("--all-active-repos", action="store_true", help="Audit all active repositories in schema/repo-registry.json.")
    parser.add_argument("--write", action="store_true", help="Write ledger/historical-tasks-catalog.json, ledger/historical-deliveries.json, and ledger/supervisor-reviews.json.")
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR), help="Scratch directory for read-only bare blobless clones.")
    parser.add_argument("--workers", type=int, default=6, help="Parallel worker threads for multi-repo audits.")
    parser.add_argument("--pilot-out", help="Optional path to dump single-repo pilot audit JSON.")
    args = parser.parse_args(argv)

    out = run_audit(
        repo_filter=args.repo,
        all_active_repos=args.all_active_repos,
        cache_dir=pathlib.Path(args.cache_dir),
        write_ledgers=args.write,
        max_workers=args.workers,
        pilot_report_path=pathlib.Path(args.pilot_out) if args.pilot_out else None,
    )
    print(json.dumps({
        "total_repositories_audited": out["catalog"]["total_repositories_audited"],
        "total_historical_tasks": out["catalog"]["total_historical_tasks"],
        "total_deliveries": len(out["deliveries"]["deliveries"]),
        "total_supervisor_reviews_awarded": out["supervisor_reviews"]["total_awarded_count"],
        "total_supervisor_reviews_denied_faulty": out["supervisor_reviews"]["total_denied_faulty_count"],
        "total_supervisor_xp": out["supervisor_reviews"]["total_awarded_xp"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
