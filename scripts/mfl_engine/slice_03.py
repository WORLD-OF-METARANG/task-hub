"""Companion module slice_03 for mfl_parallel_engine.py."""
from __future__ import annotations

from typing import Any
import json
import subprocess
from mfl_engine.slice_01 import ORG_BASE, _MFL_BUCKETS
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
