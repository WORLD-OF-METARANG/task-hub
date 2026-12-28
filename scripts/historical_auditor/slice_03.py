"""Companion module slice_03 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
import re
from historical_auditor.slice_01 import BOT_EMAIL_MARKERS, BOT_LOGINS_EXACT, BOT_NAMES_EXACT, REPO_CODES
from historical_auditor.slice_02 import AUTOMATED_COMMIT_PATTERNS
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
    return bool(VALID_CITIZEN_ID_RE.fullmatch(s)) and s.upper() != "HM-0000000"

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
