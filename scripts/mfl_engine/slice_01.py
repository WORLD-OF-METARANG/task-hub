"""Companion module slice_01 for mfl_parallel_engine.py."""
from __future__ import annotations

from typing import Any
from pathlib import Path
import json
import re
ROOT = Path(__file__).resolve().parents[2]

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
