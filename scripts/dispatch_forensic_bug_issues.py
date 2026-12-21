#!/usr/bin/env python3
"""
Deterministic Forensic Bug-Issue Dispatcher for WORLD-OF-METARANG
(`MR-RESUME-PILOT-01` & `MR-CHRONOLOGICAL-BILINGUAL-ARBITRATION-AND-BUG-DISPATCH`).

Supports two modes:
  1. Legacy Pilot Mode (default `--manifest ledger/pilot-web-nextjs-issues-manifest.json`):
     Preserves `load_manifest()` and `dispatch_manifest()` compatibility for unit tests.
  2. Scheduled, Rate-Limit-Safe 4-Wave Organization Batch Mode (`--org-waves`):
     - Loads `ledger/org-forensic-issues-manifest.json` (205 staged bugs across 40 repos).
     - Enriches technical summaries & verification commands from `audit-engine/catalog/.../FORENSIC_DOSSIER.md`.
     - Deduplicates already-closed/verified findings (e.g., `SEC-SSO-01` / `MR-SSO-SEC-01`, `SEC-BR-01/02`, `SEC-TH-01/02/04`)
       and any already-checkpointed entries in `ledger/forensic-bug-dispatch-state.json`.
     - Atomically registers all 205 canonical `Task-UID`s into `ledger/tasks-index.json`.
     - Dispatches openable target-repo issues in 4 paced waves (`CRITICAL`, `HIGH-A`, `HIGH-B`, `MEDIUM+LOW`)
       with `4.5s` pacing, `45s` pause between waves, automatic `Retry-After` backoff on 403/429 secondary
       rate limits, native GitHub Sub-Issues API attachment to `task-hub` parent remediation trackers
       (`#77..#84`, `#131`), and per-issue state checkpointing to `ledger/forensic-bug-dispatch-state.json`.
     - Strictly preserves `MFL_CASCADE_AUTO_SPAWN_ENABLED = false`.
"""
import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys
import time

HUB_ROOT = pathlib.Path(__file__).resolve().parents[1]
ORG_ROOT = HUB_ROOT.parent
DEFAULT_MANIFEST = HUB_ROOT / "ledger" / "pilot-web-nextjs-issues-manifest.json"
ORG_MANIFEST = HUB_ROOT / "ledger" / "org-forensic-issues-manifest.json"
TASKS_INDEX_PATH = HUB_ROOT / "ledger" / "tasks-index.json"
DISPATCH_STATE_PATH = HUB_ROOT / "ledger" / "forensic-bug-dispatch-state.json"
REPO_REGISTRY_PATH = HUB_ROOT / "schema" / "repo-registry.json"

REQUIRED_ISSUE_FIELDS = (
    "finding_id",
    "task_uid",
    "severity",
    "location",
    "hub_repo",
    "sub_repo",
    "hub_title",
    "hub_body",
    "hub_labels",
    "sub_title",
    "sub_body",
    "sub_labels",
    "acceptance_criteria",
    "verification_command",
)

# Parent domain remediation trackers in WORLD-OF-METARANG/task-hub (#77..#84 + #131 for audit-engine)
PARENT_TRACKER_MAP = {
    # #77 MR-AUDIT-REM-01: 3D Marketplace & Assets
    "shop-3d-web": {"number": 77, "uid": "MR-AUDIT-REM-01", "cluster": "3D Marketplace & Assets"},
    "shop-3d-api": {"number": 77, "uid": "MR-AUDIT-REM-01", "cluster": "3D Marketplace & Assets"},
    "assets-3d-models": {"number": 77, "uid": "MR-AUDIT-REM-01", "cluster": "3D Marketplace & Assets"},
    # #78 MR-AUDIT-REM-02: Core Backend, SSO & API Security
    "sso-web": {"number": 78, "uid": "MR-AUDIT-REM-02", "cluster": "Core Backend, SSO & API Security"},
    "core-microservices": {"number": 78, "uid": "MR-AUDIT-REM-02", "cluster": "Core Backend, SSO & API Security"},
    "sso-core": {"number": 78, "uid": "MR-AUDIT-REM-02", "cluster": "Core Backend, SSO & API Security"},
    "admin-panel": {"number": 78, "uid": "MR-AUDIT-REM-02", "cluster": "Core Backend, SSO & API Security"},
    "security-http3-api": {"number": 78, "uid": "MR-AUDIT-REM-02", "cluster": "Core Backend, SSO & API Security"},
    # #79 MR-AUDIT-REM-03: DevSecOps & Git Governance
    ".github": {"number": 79, "uid": "MR-AUDIT-REM-03", "cluster": "DevSecOps & Git Governance"},
    "ci-actions": {"number": 79, "uid": "MR-AUDIT-REM-03", "cluster": "DevSecOps & Git Governance"},
    "github-bale-router": {"number": 79, "uid": "MR-AUDIT-REM-03", "cluster": "DevSecOps & Git Governance"},
    # #80 MR-AUDIT-REM-04: Knowledge Base, AI & Media
    "faqhub-web": {"number": 80, "uid": "MR-AUDIT-REM-04", "cluster": "Knowledge Base, AI & Media"},
    "faqhub-api": {"number": 80, "uid": "MR-AUDIT-REM-04", "cluster": "Knowledge Base, AI & Media"},
    "ai-mcp-server": {"number": 80, "uid": "MR-AUDIT-REM-04", "cluster": "Knowledge Base, AI & Media"},
    "ai-npc-engine": {"number": 80, "uid": "MR-AUDIT-REM-04", "cluster": "Knowledge Base, AI & Media"},
    "metarang-media": {"number": 80, "uid": "MR-AUDIT-REM-04", "cluster": "Knowledge Base, AI & Media"},
    # #81 MR-AUDIT-REM-05: Task, Algorithms & Code Graph
    "task-hub": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "repo-topology": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "core-algorithms": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "code-graph": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "shared-contracts": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "shared-sdk": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    "executive-specs": {"number": 81, "uid": "MR-AUDIT-REM-05", "cluster": "Task, Algorithms & Code Graph"},
    # #82 MR-AUDIT-REM-06: UI/UX, Frontend & i18n
    "web-nextjs": {"number": 82, "uid": "MR-AUDIT-REM-06", "cluster": "UI/UX, Frontend & i18n"},
    "app-reactjs": {"number": 82, "uid": "MR-AUDIT-REM-06", "cluster": "UI/UX, Frontend & i18n"},
    "i18n-engine": {"number": 82, "uid": "MR-AUDIT-REM-06", "cluster": "UI/UX, Frontend & i18n"},
    "ui-ux": {"number": 82, "uid": "MR-AUDIT-REM-06", "cluster": "UI/UX, Frontend & i18n"},
    # #83 MR-AUDIT-REM-07: Unity 3D World & National GIS Map
    "map-web": {"number": 83, "uid": "MR-AUDIT-REM-07", "cluster": "Unity 3D World & National GIS Map"},
    "map-api": {"number": 83, "uid": "MR-AUDIT-REM-07", "cluster": "Unity 3D World & National GIS Map"},
    "world-3d-client": {"number": 83, "uid": "MR-AUDIT-REM-07", "cluster": "Unity 3D World & National GIS Map"},
    "world-3d-server": {"number": 83, "uid": "MR-AUDIT-REM-07", "cluster": "Unity 3D World & National GIS Map"},
    "geo-maps": {"number": 83, "uid": "MR-AUDIT-REM-07", "cluster": "Unity 3D World & National GIS Map"},
    # #84 MR-AUDIT-REM-08: Web3, Blockchain & DeFi
    "token-psc": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "token-psd": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "contracts-citizen-levels": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "contracts-sovereign-assets": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "defi-uniswap-liquidity": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "blockchain-abi": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    "dao-governance": {"number": 84, "uid": "MR-AUDIT-REM-08", "cluster": "Web3, Blockchain & DeFi"},
    # #131 MR-AUDIT-REM-09: Autonomous Audit Engine & Compliance Vault
    "audit-engine": {"number": 131, "uid": "MR-AUDIT-REM-09", "cluster": "Autonomous Audit Engine & Compliance Vault"},
}

# Verified already-closed findings on main (pre-checked against live repos & tests)
ALREADY_CLOSED_FINDINGS = {
    "MR-FIX-SSOCOR-SEC-SSO-01": {
        "closed_by_uid": "MR-SSO-SEC-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/sso-core/issues/55",
        "reason": "MySQL dumps purged & OAuth keys rotation tracked/closed via MR-SSO-SEC-01 (sso-core#55)",
    },
    "MR-FIX-GITHUB-SEC-BR-01": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/github-bale-router/issues/15",
        "reason": "GET /?test=1 locked behind authenticated Bearer token in worker.js:417 (github-bale-router#15)",
    },
    "MR-FIX-GITHUB-SEC-BR-02": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/github-bale-router/issues/15",
        "reason": "GITHUB_WEBHOOK_SECRET fail-closed 503 guard implemented in worker.js:470-474 (github-bale-router#15)",
    },
    "MR-FIX-GITHUB-GAP-BR-XP-BALE-01": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/github-bale-router/issues/15",
        "reason": "BaleRouterRPC.notifyXpAward & signed POST /api/xp-award delivered (github-bale-router#15)",
    },
    "MR-FIX-TASKHU-SEC-TH-01": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/102",
        "reason": "verifyGithubSignature() hardened fail-closed in worker/src/index.js:234 (task-hub#102)",
    },
    "MR-FIX-TASKHU-SEC-TH-02": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/102",
        "reason": "verifyApiKey() & HMAC constant-time comparison verified in worker/tests/xp-notify.test.mjs (task-hub#102)",
    },
    "MR-FIX-TASKHU-SEC-TH-04": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/102",
        "reason": "audit-engine registry parity & all-40-repos sentinel exclusion fixed in worker/src/index.js:1811 (task-hub#102)",
    },
    "MR-FIX-TASKHU-GAP-TH-XP-BALE-01": {
        "closed_by_uid": "MR-XP-BALE-NOTIFY-01",
        "closed_issue_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/102",
        "reason": "11-field XP Bale notification pipeline delivered & tested in task-hub#102",
    },
}

REPO_DOMAIN_LABEL_MAP = {
    "core-microservices": "golang",
    "sso-core": "golang",
    "world-3d-server": "golang",
    "admin-panel": "laravel",
    "faqhub-api": "laravel",
    "map-api": "laravel",
    "shop-3d-api": "laravel",
    "web-nextjs": "nextjs",
    "faqhub-web": "nextjs",
    "map-web": "nextjs",
    "shop-3d-web": "nextjs",
    "sso-web": "nextjs",
    "app-reactjs": "react",
    "ui-ux": "ui-ux",
    "i18n-engine": "ui-ux",
    "world-3d-client": "unity",
    "assets-3d-models": "3d-assets",
    "geo-maps": "gis",
    "token-psc": "blockchain",
    "token-psd": "blockchain",
    "contracts-citizen-levels": "blockchain",
    "contracts-sovereign-assets": "blockchain",
    "defi-uniswap-liquidity": "blockchain",
    "blockchain-abi": "blockchain",
    "dao-governance": "blockchain",
    "ai-mcp-server": "ai-mcp",
    "ai-npc-engine": "ai-mcp",
    "code-graph": "ai-mcp",
    "metarang-media": "ai-mcp",
    "multiverse-foundation": "ai-mcp",
    ".github": "devops",
    "ci-actions": "devops",
    "github-bale-router": "devops",
    "security-http3-api": "devops",
    "audit-engine": "devops",
    "task-hub": "devops",
    "repo-topology": "devops",
    "core-algorithms": "devops",
    "shared-contracts": "devops",
    "shared-sdk": "devops",
    "executive-specs": "devops",
}

SEVERITY_FA_LABEL = {
    "CRITICAL": "بحرانی (CRITICAL)",
    "HIGH": "بالا (HIGH)",
    "MEDIUM": "متوسط (MEDIUM)",
    "LOW": "کم (LOW)",
}


def load_manifest(path):
    p = pathlib.Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    issues = data.get("issues", [])
    if not isinstance(issues, list) or not issues:
        raise ValueError(f"Manifest {p} contains no issues.")
    for idx, item in enumerate(issues):
        missing = [k for k in REQUIRED_ISSUE_FIELDS if k not in item]
        if missing:
            raise ValueError(f"Issue #{idx} missing required fields: {missing}")
        if "METARANG-HUB-META" not in item["hub_body"]:
            raise ValueError(f"Issue {item['task_uid']} hub_body missing METARANG-HUB-META header.")
    return data


def _gh_api_post(endpoint, fields):
    cmd = ["gh", "api", "-X", "POST", endpoint, "-H", "Accept: application/vnd.github+json"]
    for key, val in fields:
        if isinstance(val, int):
            cmd.extend(["-F", f"{key}={val}"])
        else:
            cmd.extend(["-f", f"{key}={val}"])
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"gh api POST {endpoint} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def _gh_api_post_json_with_retry(endpoint, payload, max_retries=5):
    """POST JSON payload to GitHub REST API with automatic 403/429 secondary rate-limit Retry-After backoff."""
    for attempt in range(1, max_retries + 1):
        cmd = [
            "gh",
            "api",
            "-i",
            "-X",
            "POST",
            endpoint,
            "-H",
            "Accept: application/vnd.github+json",
            "--input",
            "-",
        ]
        proc = subprocess.run(cmd, input=json.dumps(payload), text=True, capture_output=True)
        raw = proc.stdout or ""
        if proc.returncode == 0:
            # Separate HTTP headers from JSON body
            parts = raw.split("\r\n\r\n", 1)
            if len(parts) < 2:
                parts = raw.split("\n\n", 1)
            body_text = parts[1] if len(parts) == 2 else raw
            return json.loads(body_text)

        combined = f"{proc.stderr}\n{raw}"
        is_rate_limited = any(
            tok in combined.lower()
            for tok in ("rate limit", "secondary rate", "http 429", "http/2 429", "http 403", "abuse detection")
        )
        # Handle benign already-attached sub-issue 422 gracefully
        if "sub_issues" in endpoint and ("already" in combined.lower() or "422" in combined):
            return {"already_attached": True}

        if is_rate_limited and attempt < max_retries:
            retry_after = 60 * attempt
            m = re.search(r"retry-after:\s*(\d+)", combined, re.IGNORECASE)
            if m:
                retry_after = max(int(m.group(1)) + 5, 30)
            print(
                f"[RATE-LIMIT] POST {endpoint} attempt {attempt}/{max_retries}; sleeping {retry_after}s...",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(retry_after)
            continue

        raise RuntimeError(f"gh api POST {endpoint} failed (attempt {attempt}): {proc.stderr.strip()[:400]}")


def dispatch_manifest(manifest, execute=False, api_post_fn=None):
    """Backward-compatible pilot dispatcher used by tests/test_mr_resume_pilot_01.py."""
    post = api_post_fn or _gh_api_post
    results = []
    for item in manifest["issues"]:
        entry = {
            "finding_id": item["finding_id"],
            "task_uid": item["task_uid"],
            "severity": item["severity"],
            "hub_repo": item["hub_repo"],
            "sub_repo": item["sub_repo"],
            "location": item["location"],
            "attributed_author": item.get("attributed_author", ""),
            "preview_miss_label": item.get("preview_miss_label", ""),
            "mode": "execute" if execute else "dry_run",
        }
        if not execute:
            entry["status"] = "DRY_RUN_STAGED"
            results.append(entry)
            continue

        hub_fields = [
            ("title", item["hub_title"]),
            ("body", item["hub_body"]),
        ]
        for lbl in item["hub_labels"]:
            hub_fields.append(("labels[]", lbl))
        hub_res = post(f"repos/{item['hub_repo']}/issues", hub_fields)

        sub_body = (
            f"### 🔗 Parent Hub Issue: {hub_res['html_url']}\n\n"
            + item["sub_body"]
        )
        sub_fields = [
            ("title", item["sub_title"]),
            ("body", sub_body),
        ]
        for lbl in item["sub_labels"]:
            sub_fields.append(("labels[]", lbl))
        sub_res = post(f"repos/{item['sub_repo']}/issues", sub_fields)

        post(
            f"repos/{item['hub_repo']}/issues/{hub_res['number']}/sub_issues",
            [("sub_issue_id", int(sub_res["id"]))],
        )

        entry["status"] = "CREATED_AND_ATTACHED"
        entry["hub_issue_number"] = hub_res["number"]
        entry["hub_issue_url"] = hub_res["html_url"]
        entry["sub_issue_number"] = sub_res["number"]
        entry["sub_issue_url"] = sub_res["html_url"]
        results.append(entry)

    return {
        "ok": True,
        "mode": "execute" if execute else "dry_run",
        "target_repo": manifest.get("target_repo"),
        "count": len(results),
        "results": results,
    }


def extract_dossier_finding_detail(item):
    """Extract rich English technical summary & verification command from audit-engine dossier or GEMINI.md."""
    fid = item["finding_id"]
    summary_en = str(item.get("summary_en") or "").strip()
    if len(summary_en) <= 20 or summary_en == fid:
        dref = str(item.get("dossier_ref") or "").replace("WORLD-OF-METARANG/", "", 1)
        dossier_path = ORG_ROOT / dref if dref else None
        if dossier_path and dossier_path.is_file():
            txt = dossier_path.read_text(encoding="utf-8")
            patterns = [
                rf"\*\*{re.escape(fid)}\s*\([^)]+\)\*\*\s*[—–-]\s*`[^`]+`:\s*(.+)",
                rf"\|\s*\*\*{re.escape(fid)}\*\*\s*\|[^|]+\|[^|]+\|\s*([^|]+)\|",
                rf"`{re.escape(fid)}`[^:\n]*:\s*(.+)",
            ]
            for pat in patterns:
                m = re.search(pat, txt)
                if m:
                    summary_en = m.group(1).strip().rstrip("|").strip()
                    break

    if not summary_en or summary_en == fid:
        summary_en = f"Remediate forensic audit finding {fid} at {item.get('location', 'repository baseline')}"

    verification_cmd = str(item.get("verification_command") or "").strip()
    if not verification_cmd:
        repo_slug = item.get("target_repo") or item["sub_repo"].replace("WORLD-OF-METARANG/", "")
        gemini_path = ORG_ROOT / repo_slug / "GEMINI.md"
        if gemini_path.is_file():
            gtxt = gemini_path.read_text(encoding="utf-8")
            m = re.search(r"Mandatory Local Verification Commands?:\*\*.*?```bash\s*(.*?)```", gtxt, re.DOTALL | re.IGNORECASE)
            if m:
                verification_cmd = " && ".join(ln.strip() for ln in m.group(1).strip().splitlines() if ln.strip())
    if not verification_cmd:
        verification_cmd = "Run repository test suite, linter, and `ci-actions@v2` Zero-Override security gates."

    return summary_en, verification_cmd


CANONICAL_DOSSIER_CATEGORY_BY_REPO = {
    ".github": "devops-cybersecurity",
    "admin-panel": "frontend-engineering",
    "ai-mcp-server": "ai-mcp-graph",
    "ai-npc-engine": "ai-mcp-graph",
    "app-reactjs": "frontend-engineering",
    "assets-3d-models": "3d-spatial-unity",
    "audit-engine": "devops-cybersecurity",
    "blockchain-abi": "blockchain-cryptography",
    "ci-actions": "devops-cybersecurity",
    "code-graph": "ai-mcp-graph",
    "contracts-citizen-levels": "blockchain-cryptography",
    "contracts-sovereign-assets": "blockchain-cryptography",
    "core-algorithms": "architecture-topology",
    "core-microservices": "backend-distributed",
    "dao-governance": "blockchain-cryptography",
    "defi-uniswap-liquidity": "blockchain-cryptography",
    "executive-specs": "architecture-topology",
    "faqhub-api": "backend-distributed",
    "faqhub-web": "frontend-engineering",
    "geo-maps": "3d-spatial-unity",
    "github-bale-router": "devops-cybersecurity",
    "i18n-engine": "ui-ux-design-systems",
    "map-api": "3d-spatial-unity",
    "map-web": "3d-spatial-unity",
    "metarang-media": "ai-mcp-graph",
    "multiverse-foundation": "ai-mcp-graph",
    "repo-topology": "architecture-topology",
    "security-http3-api": "devops-cybersecurity",
    "shared-contracts": "architecture-topology",
    "shared-sdk": "frontend-engineering",
    "shop-3d-api": "backend-distributed",
    "shop-3d-web": "frontend-engineering",
    "sso-core": "backend-distributed",
    "sso-web": "frontend-engineering",
    "task-hub": "architecture-topology",
    "token-psc": "blockchain-cryptography",
    "token-psd": "blockchain-cryptography",
    "ui-ux": "ui-ux-design-systems",
    "web-nextjs": "frontend-engineering",
    "world-3d-client": "3d-spatial-unity",
    "world-3d-server": "3d-spatial-unity",
}

AUDIT_ENGINE_BLOB_BASE = "https://github.com/WORLD-OF-METARANG/audit-engine/blob/main"
DOSSIER_URL_INDEX_PATH = ORG_ROOT / "audit-engine" / "catalog" / "dossier-url-index.json"
FILE_ANCHOR_RE = re.compile(
    r"(?<![A-Za-z0-9_/:.-])([A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*\.[A-Za-z0-9]+):(\d+(?:-\d+)?(?:\s*,\s*\d+(?:-\d+)?)*)"
)


def load_canonical_dossier_index(index_path=DOSSIER_URL_INDEX_PATH):
    """Load verified 41-repo dossier URL map from audit-engine/catalog/dossier-url-index.json with built-in fallback."""
    url_map = {
        slug: f"{AUDIT_ENGINE_BLOB_BASE}/catalog/{cat}/{slug}/FORENSIC_DOSSIER.md"
        for slug, cat in CANONICAL_DOSSIER_CATEGORY_BY_REPO.items()
    }
    p = pathlib.Path(index_path)
    if p.is_file():
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            for slug, rec in (doc.get("repositories") or {}).items():
                if rec.get("dossier_url"):
                    url_map[slug] = rec["dossier_url"]
        except Exception:
            pass
    return url_map


def resolve_clickable_dossier_url(repo_slug, raw_ref="", index_path=DOSSIER_URL_INDEX_PATH):
    clean_repo = str(repo_slug or "").replace("WORLD-OF-METARANG/", "").strip()
    url_map = load_canonical_dossier_index(index_path)
    if clean_repo in url_map:
        return url_map[clean_repo]
    m = re.search(r"catalog/([a-z0-9-]+)/([A-Za-z0-9._-]+)/FORENSIC_DOSSIER\.md", str(raw_ref or ""))
    if m:
        return f"{AUDIT_ENGINE_BLOB_BASE}/catalog/{m.group(1)}/{m.group(2)}/FORENSIC_DOSSIER.md"
    return f"{AUDIT_ENGINE_BLOB_BASE}/catalog/devops-cybersecurity/{clean_repo or 'audit-engine'}/FORENSIC_DOSSIER.md"


def format_source_anchor_links(repo_slug, location_str, branch="main"):
    """Format `file:line` anchor with clickable GitHub blob `#L<start>-L<end>` links."""
    clean_repo = str(repo_slug or "").replace("WORLD-OF-METARANG/", "").strip()
    loc = str(location_str or "").strip()
    if not clean_repo or not loc or "https://github.com/WORLD-OF-METARANG/" in loc:
        return f"`{loc}`" if loc else "`See Forensic Dossier`"

    links = []
    seen = set()
    for m in FILE_ANCHOR_RE.finditer(loc):
        fpath = m.group(1).lstrip("/")
        if ".." in fpath:
            continue
        ranges = [r.strip() for r in m.group(2).split(",") if r.strip()]
        for rng in ranges:
            if "-" in rng:
                s, e = rng.split("-", 1)
                frag = f"#L{int(s)}-L{int(e)}"
            else:
                frag = f"#L{int(rng)}"
            url = f"https://github.com/WORLD-OF-METARANG/{clean_repo}/blob/{branch}/{fpath}{frag}"
            if url not in seen:
                seen.add(url)
                links.append(f"[`{fpath}:{rng}`]({url})")
    if not links:
        return f"`{loc}`"
    return f"`{loc}` — " + " · ".join(links[:4])


def build_bilingual_target_issue(item, parent_info):
    """Construct standardized bilingual title, canonical labels, and rich FA+EN Markdown body."""
    uid = item["task_uid"]
    fid = item["finding_id"]
    repo_slug = item.get("target_repo") or item["sub_repo"].replace("WORLD-OF-METARANG/", "")
    severity = str(item.get("severity", "MEDIUM")).upper()
    sev_fa = SEVERITY_FA_LABEL.get(severity, severity)
    tier = item.get("tier") or ("L4-architect" if severity == "CRITICAL" else "L3-advanced" if severity == "HIGH" else "L2-standard")
    domain = item.get("domain") or REPO_DOMAIN_LABEL_MAP.get(repo_slug, "devops")
    base_score = int(item.get("base_score") or (1000 if severity == "CRITICAL" else 700 if severity == "HIGH" else 350 if severity == "MEDIUM" else 150))
    location = item.get("location") or "See Forensic Dossier"
    dossier_url = resolve_clickable_dossier_url(repo_slug, item.get("dossier_ref") or "")
    clickable_anchor = format_source_anchor_links(repo_slug, location)

    summary_en, verification_cmd = extract_dossier_finding_detail(item)
    summary_fa = str(item.get("summary_fa") or "").strip()

    # Concise English headline (<= 95 chars)
    en_short = summary_en.split(";")[0].split(".")[0].strip()
    if len(en_short) > 90:
        en_short = en_short[:87].rstrip() + "..."

    # Persian title segment
    raw_hub_title = str(item.get("hub_title") or "")
    fa_title = ""
    if raw_hub_title and raw_hub_title.startswith(f"[{uid}]"):
        mid = raw_hub_title[len(f"[{uid}]"):].split("|")[0].strip()
        if mid and mid != f"{fid} ({repo_slug})":
            fa_title = mid
    if not fa_title:
        fa_title = f"رفع یافته ممیزی {fid} ({sev_fa}) در {repo_slug}"
    if len(fa_title) > 90:
        fa_title = fa_title[:87].rstrip() + "..."

    title = f"[{uid}] {fa_title} / {en_short} | رزومه بین الملل متن باز"
    if len(title) > 250:
        title = title[:247].rstrip() + "..."

    # Canonical taxonomy labels
    labels = [
        "bug",
        f"domain:{domain}",
        f"tier:{tier}",
        "track:open-source",
        "tech:aligned",
        "stage:dispatched",
    ]
    if fid.startswith("SEC-"):
        labels.append("security")

    # Accountability block
    incident_ids = item.get("incident_ids") or []
    personal_penalty = bool(item.get("personal_penalty_applicable"))
    blame_cls = item.get("blame_classification") or ("ATTRIBUTED_PR" if personal_penalty else "PRE_MIGRATION_BASELINE")
    attributed_author = item.get("attributed_author") or blame_cls
    penalty_label = item.get("author_xp_penalty_label") or "None"

    if personal_penalty:
        acc_fa = (
            f"- **شناسه رخداد (Incident IDs):** `{', '.join(incident_ids) if incident_ids else 'LOGGED'}`\n"
            f"- **نویسنده منتسب:** {attributed_author} (`{penalty_label}`)\n"
            f"- **قانون بخشودگی ۷۵٪ خودترمیمی (`75% Self-Remediated`):** در صورتی که نویسنده اصلی این باگ شخصاً PR رفع خطا را همراه با تست رگرسیون ارسال و با موفقیت ادغام کند، **۷۵٪ جریمه XP کسرشده به صورت خودکار بخشیده و به تراز رزومه بازگردانده می‌شود**."
        )
        acc_en = (
            f"- **Incident Reference:** `{', '.join(incident_ids) if incident_ids else 'LOGGED'}` · **Attributed Author:** {attributed_author} (`{penalty_label}`)\n"
            f"- **75% Self-Remediated Penalty Forgiveness:** If the attributed author personally opens and merges the verified fix PR with regression tests, **75% of the accountability XP penalty is automatically forgiven**."
        )
    else:
        acc_fa = (
            f"- **طبقه‌بندی پاسخگویی:** `{blame_cls}` ({attributed_author})\n"
            f"- **وضعیت جریمه فردی:** بدون کسر امتیاز فردی (`{penalty_label}`) — پاداش کامل امتیاز پایه (`+{base_score} XP`) به متخصصی که باگ را رفع و تست رگرسیون آن را ادغام کند تعلق می‌گیرد."
        )
        acc_en = (
            f"- **Accountability Classification:** `{blame_cls}` ({attributed_author}) — **No personal XP penalty** (`{penalty_label}`). Full base reward (`+{base_score} XP`) is awarded upon verified merge."
        )

    if not summary_fa:
        summary_fa = (
            f"یافته ممیزی `{fid}` با شدت **{sev_fa}** در مسیر {clickable_anchor} شناسایی شده است. "
            f"جزئیات فنی و شواهد کامل در [پرونده جرم‌شناسی `FORENSIC_DOSSIER.md`]({dossier_url}) ثبت شده و رفع ریشه‌ای آن به همراه تست رگرسیون خودکار الزامی است."
        )

    acceptance = item.get("acceptance_criteria") or [
        f"Resolve root cause of `{fid}` at `{location}` without introducing scanner bypasses (Zero-Override).",
        "Add or update deterministic regression tests covering the bug path (enforced by `arbiter:audit-engine` rule `AUD-04`).",
        f"Reference `Task-UID: {uid}` and `Closes WORLD-OF-METARANG/{repo_slug}#<issue>` with DCO sign-off (`git commit -s`) and valid `Citizen-ID`.",
    ]
    ac_md = "\n".join(f"- [ ] {ac}" for ac in acceptance)

    meta_header = {
        "task_uid": uid,
        "epic_uid": item.get("epic_uid") or "EP-ORG-AUDIT-00",
        "finding_id": fid,
        "incident_ids": incident_ids,
        "parent_hub_issue": parent_info["number"],
        "parent_hub_uid": parent_info["uid"],
        "target_repo": repo_slug,
        "severity": severity,
        "domain": domain,
        "tier": tier,
        "base_score": base_score,
        "blame_classification": blame_cls,
        "template_version": "v2.3.0",
        "audit_version": "AUDIT-v2026.12.19-R3",
    }

    body = "\n".join([
        f"<!-- METARANG-HUB-META {json.dumps(meta_header, ensure_ascii=False)} -->",
        "",
        f"### 🔗 ایشوی مادر در مرکز فرماندهی | Parent Remediation Tracker",
        f"- **Parent Hub Issue:** https://github.com/WORLD-OF-METARANG/task-hub/issues/{parent_info['number']} (`{parent_info['uid']}` — {parent_info['cluster']})",
        f"- **Master Audit Epic:** https://github.com/WORLD-OF-METARANG/task-hub/issues/74 (`EP-ORG-AUDIT-00`)",
        f"- **Task-UID:** `{uid}` · **Finding ID:** `{fid}` · **Severity:** `{severity}` · **Tier:** `{tier}` · **Base Score:** `{base_score} XP`",
        f"- **Forensic Anchor (`file:line`):** {clickable_anchor}",
        f"- **Forensic Dossier:** {dossier_url}",
        "",
        "---",
        "",
        "### 🇮🇷 شرح فنی خطا و ریشه‌یابی (فارسی)",
        summary_fa,
        "",
        "### 🇬🇧 Technical Root Cause (English)",
        summary_en,
        "",
        "---",
        "",
        "### ⚖️ وضعیت پاسخگویی و پاداش | Accountability & Forgiveness Notice",
        acc_fa,
        "",
        acc_en,
        "",
        "---",
        "",
        "### 🛡️ الزام قطعی تست رگرسیون و گیت داوری (`arbiter:audit-engine` · `AUD-04`)",
        "- **فارسی:** هر PR رفع باگ که کد اجرایی را تغییر می‌دهد **موظف است حداقل یک تست رگرسیون قطعی** (`*test*`, `*spec*`, `tests/**`, `__tests__/**`) اضافه یا به‌روزرسانی کند؛ در غیر این صورت `arbiter:audit-engine` به صورت خودکار رأی `VETO` صادر و ادغام را متوقف می‌کند.",
        "- **English:** Every bugfix PR modifying runtime code **MUST add or update deterministic regression tests** covering the fixed defect. Missing regression tests trigger an automatic `VETO` (`AUD-04`) from `arbiter:audit-engine`.",
        "",
        "### ✅ معیارهای پذیرش | Acceptance Criteria",
        ac_md,
        "",
        "### 🧪 دستورات راستی‌آزمایی محلی | Mandatory Verification Commands",
        "```bash",
        verification_cmd,
        "```",
    ])

    return {
        "title": title,
        "body": body,
        "labels": labels,
        "parent_hub_issue": parent_info["number"],
        "parent_hub_uid": parent_info["uid"],
        "domain": domain,
        "tier": tier,
        "base_score": base_score,
        "summary_en": summary_en,
    }


def assign_four_waves(openable_items):
    """Partition openable bugs into 4 deterministic waves: CRITICAL, HIGH-A, HIGH-B, MEDIUM+LOW."""
    critical = [it for it in openable_items if str(it.get("severity", "")).upper() == "CRITICAL"]
    high = [it for it in openable_items if str(it.get("severity", "")).upper() == "HIGH"]
    med_low = [it for it in openable_items if str(it.get("severity", "")).upper() in ("MEDIUM", "LOW")]
    # Catch any unexpected severities safely into Wave 4
    other = [it for it in openable_items if str(it.get("severity", "")).upper() not in ("CRITICAL", "HIGH", "MEDIUM", "LOW")]

    high_mid = len(high) // 2
    return [
        {"wave": 1, "name": "Wave 1 — CRITICAL", "items": critical},
        {"wave": 2, "name": "Wave 2 — HIGH (Part A)", "items": high[:high_mid]},
        {"wave": 3, "name": "Wave 3 — HIGH (Part B)", "items": high[high_mid:]},
        {"wave": 4, "name": "Wave 4 — MEDIUM & LOW", "items": med_low + other},
    ]


def load_or_init_state(state_path):
    p = pathlib.Path(state_path)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0.0",
        "audit_version": "AUDIT-v2026.12.19-R3",
        "mfl_cascade_auto_spawn_enabled": False,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {},
        "dispatched": {},
    }


def save_state_atomic(state_path, state):
    p = pathlib.Path(state_path)
    state["updated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    counts = {"CREATED_AND_ATTACHED": 0, "SKIPPED_ALREADY_CLOSED": 0, "FAILED": 0}
    by_wave = {"1": 0, "2": 0, "3": 0, "4": 0}
    by_sev = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for rec in state["dispatched"].values():
        st = rec.get("status", "")
        counts[st] = counts.get(st, 0) + 1
        if st == "CREATED_AND_ATTACHED":
            w = str(rec.get("wave", ""))
            if w in by_wave:
                by_wave[w] += 1
            sv = str(rec.get("severity", "")).upper()
            if sv in by_sev:
                by_sev[sv] += 1
    state["summary"] = {
        "total_manifest_items": 205,
        "status_counts": counts,
        "created_by_wave": by_wave,
        "created_by_severity": by_sev,
    }
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


def sync_tasks_index_with_manifest(manifest_path=ORG_MANIFEST, tasks_index_path=TASKS_INDEX_PATH, state=None):
    """Atomically register all 205 canonical Task-UIDs into ledger/tasks-index.json."""
    manifest = json.loads(pathlib.Path(manifest_path).read_text(encoding="utf-8"))
    ti_path = pathlib.Path(tasks_index_path)
    tasks_doc = json.loads(ti_path.read_text(encoding="utf-8"))
    reg = json.loads(REPO_REGISTRY_PATH.read_text(encoding="utf-8"))
    branch_by_repo = {
        (r.get("name") or r.get("repo_slug")): r.get("science_branch", "devops-cybersecurity")
        for r in reg.get("repositories", [])
    }

    existing_by_uid = {t["task_uid"]: idx for idx, t in enumerate(tasks_doc.get("tasks", []))}
    dispatched_map = (state or {}).get("dispatched", {})
    added = 0
    updated = 0

    for item in manifest["issues"]:
        uid = item["task_uid"]
        repo_slug = item.get("target_repo") or item["sub_repo"].replace("WORLD-OF-METARANG/", "")
        parent_info = PARENT_TRACKER_MAP[repo_slug]
        disp = dispatched_map.get(uid, {})
        is_closed = uid in ALREADY_CLOSED_FINDINGS or disp.get("status") == "SKIPPED_ALREADY_CLOSED"
        stage = "completed" if is_closed else ("dispatched" if disp.get("status") == "CREATED_AND_ATTACHED" else "scheduled")

        entry = {
            "task_uid": uid,
            "epic_uid": item.get("epic_uid") or "EP-ORG-AUDIT-00",
            "finding_id": item["finding_id"],
            "severity": item["severity"],
            "target_repo": repo_slug,
            "science_branch": item.get("science_branch") or branch_by_repo.get(repo_slug, "devops-cybersecurity"),
            "tier": item.get("tier") or "L3-advanced",
            "base_score": int(item.get("base_score") or 500),
            "template_version": "v2.3.0",
            "stage": stage,
            "parent_hub_issue": parent_info["number"],
            "parent_hub_uid": parent_info["uid"],
            "depends_on": [parent_info["uid"]],
        }
        if disp.get("sub_issue_url"):
            entry["sub_issue_url"] = disp["sub_issue_url"]
            entry["sub_issue_number"] = disp["sub_issue_number"]
        elif uid in ALREADY_CLOSED_FINDINGS:
            entry["closed_by_uid"] = ALREADY_CLOSED_FINDINGS[uid]["closed_by_uid"]
            entry["closed_issue_url"] = ALREADY_CLOSED_FINDINGS[uid]["closed_issue_url"]

        if uid in existing_by_uid:
            tasks_doc["tasks"][existing_by_uid[uid]].update(entry)
            updated += 1
        else:
            tasks_doc["tasks"].append(entry)
            existing_by_uid[uid] = len(tasks_doc["tasks"]) - 1
            added += 1

    tasks_doc["updated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tmp = ti_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(tasks_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(ti_path)
    return {"total_tasks": len(tasks_doc["tasks"]), "added": added, "updated": updated}


def run_org_4wave_dispatch(
    manifest_path=ORG_MANIFEST,
    state_path=DISPATCH_STATE_PATH,
    execute=False,
    pace_seconds=4.5,
    wave_pause_seconds=45.0,
    only_wave=None,
    sync_index=True,
):
    manifest = json.loads(pathlib.Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("mfl_cascade_auto_spawn_enabled") is True:
        raise RuntimeError("Safety guard tripped: mfl_cascade_auto_spawn_enabled MUST remain false!")

    state = load_or_init_state(state_path)
    all_items = manifest["issues"]

    # Step 1: Record already-closed items cleanly
    openable = []
    for item in all_items:
        uid = item["task_uid"]
        repo_slug = item.get("target_repo") or item["sub_repo"].replace("WORLD-OF-METARANG/", "")
        parent_info = PARENT_TRACKER_MAP[repo_slug]
        if uid in ALREADY_CLOSED_FINDINGS:
            closed_info = ALREADY_CLOSED_FINDINGS[uid]
            state["dispatched"][uid] = {
                "task_uid": uid,
                "finding_id": item["finding_id"],
                "severity": item["severity"],
                "target_repo": repo_slug,
                "parent_hub_issue": parent_info["number"],
                "status": "SKIPPED_ALREADY_CLOSED",
                "closed_by_uid": closed_info["closed_by_uid"],
                "closed_issue_url": closed_info["closed_issue_url"],
                "reason": closed_info["reason"],
            }
        else:
            openable.append(item)

    waves = assign_four_waves(openable)
    if execute:
        save_state_atomic(state_path, state)

    print(
        f"=== WORLD-OF-METARANG 4-Wave Forensic Bug Dispatcher [{'EXECUTE' if execute else 'DRY-RUN'}] ===\n"
        f"Total Manifest: {len(all_items)} | Already-Closed Skipped: {len(all_items) - len(openable)} | Openable: {len(openable)}",
        flush=True,
    )
    for w in waves:
        print(f"  - {w['name']}: {len(w['items'])} issues", flush=True)

    created_this_run = 0
    skipped_checkpoint = 0

    for w_idx, w in enumerate(waves):
        if only_wave is not None and w["wave"] != only_wave:
            continue
        print(f"\n>>> Starting {w['name']} ({len(w['items'])} issues) <<<", flush=True)
        for pos, item in enumerate(w["items"], start=1):
            uid = item["task_uid"]
            repo_slug = item.get("target_repo") or item["sub_repo"].replace("WORLD-OF-METARANG/", "")
            parent_info = PARENT_TRACKER_MAP[repo_slug]

            existing_rec = state["dispatched"].get(uid)
            if existing_rec and existing_rec.get("status") == "CREATED_AND_ATTACHED":
                skipped_checkpoint += 1
                continue

            built = build_bilingual_target_issue(item, parent_info)
            if not execute:
                if pos <= 2:
                    print(f"  [DRY-RUN W{w['wave']}] {uid} -> {repo_slug} (parent #{parent_info['number']}): {built['title'][:110]}")
                continue

            try:
                created = _gh_api_post_json_with_retry(
                    f"repos/WORLD-OF-METARANG/{repo_slug}/issues",
                    {
                        "title": built["title"],
                        "body": built["body"],
                        "labels": built["labels"],
                    },
                )
                sub_id = int(created["id"])
                sub_num = int(created["number"])
                sub_url = created["html_url"]

                attach_res = _gh_api_post_json_with_retry(
                    f"repos/WORLD-OF-METARANG/task-hub/issues/{parent_info['number']}/sub_issues",
                    {"sub_issue_id": sub_id},
                )

                state["dispatched"][uid] = {
                    "task_uid": uid,
                    "finding_id": item["finding_id"],
                    "severity": item["severity"],
                    "wave": w["wave"],
                    "target_repo": repo_slug,
                    "parent_hub_issue": parent_info["number"],
                    "parent_hub_uid": parent_info["uid"],
                    "sub_issue_id": sub_id,
                    "sub_issue_number": sub_num,
                    "sub_issue_url": sub_url,
                    "sub_issue_attached": True,
                    "attach_note": "already_attached" if attach_res.get("already_attached") else "attached",
                    "status": "CREATED_AND_ATTACHED",
                    "dispatched_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                save_state_atomic(state_path, state)
                created_this_run += 1
                print(
                    f"  [W{w['wave']} {pos}/{len(w['items'])}] CREATED {uid} -> {repo_slug}#{sub_num} (attached to task-hub#{parent_info['number']})",
                    flush=True,
                )
                if pos < len(w["items"]) and pace_seconds > 0:
                    time.sleep(pace_seconds)
            except Exception as exc:
                state["dispatched"][uid] = {
                    "task_uid": uid,
                    "finding_id": item["finding_id"],
                    "severity": item["severity"],
                    "wave": w["wave"],
                    "target_repo": repo_slug,
                    "parent_hub_issue": parent_info["number"],
                    "status": "FAILED",
                    "error": str(exc)[:400],
                    "failed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                save_state_atomic(state_path, state)
                print(f"  [ERROR W{w['wave']}] {uid} -> {repo_slug}: {exc}", file=sys.stderr, flush=True)
                time.sleep(max(pace_seconds, 10.0))

        # Pause between waves if executing and more waves follow
        if execute and only_wave is None and w_idx < len(waves) - 1 and wave_pause_seconds > 0:
            print(f"=== Completed {w['name']}. Pausing {wave_pause_seconds:.0f}s before next wave... ===", flush=True)
            time.sleep(wave_pause_seconds)

    index_res = None
    if sync_index and execute:
        index_res = sync_tasks_index_with_manifest(manifest_path=manifest_path, state=state)
        print(f"Synced ledger/tasks-index.json: {index_res}", flush=True)

    return {
        "ok": True,
        "mode": "execute" if execute else "dry_run",
        "created_this_run": created_this_run,
        "skipped_checkpoint": skipped_checkpoint,
        "summary": state.get("summary", {}),
        "tasks_index_sync": index_res,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dispatch staged forensic bug issues (dry-run by default).")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to staged issue manifest JSON.")
    parser.add_argument("--org-waves", action="store_true", help="Run 4-wave paced organization batch distribution.")
    parser.add_argument("--state", default=str(DISPATCH_STATE_PATH), help="Checkpoint state JSON path for --org-waves.")
    parser.add_argument("--pace-seconds", type=float, default=4.5, help="Delay between created issues (default: 4.5s).")
    parser.add_argument("--wave-pause-seconds", type=float, default=45.0, help="Delay between waves (default: 45s).")
    parser.add_argument("--only-wave", type=int, choices=[1, 2, 3, 4], default=None, help="Execute only a specific wave (1..4).")
    parser.add_argument("--sync-tasks-index-only", action="store_true", help="Only atomically sync all 205 Task-UIDs into ledger/tasks-index.json.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate and preview staged issues without GitHub writes (default).")
    mode.add_argument("--execute", action="store_true", help="Create issues and attach via Sub-Issues API.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if args.sync_tasks_index_only:
        manifest_p = ORG_MANIFEST if args.manifest == str(DEFAULT_MANIFEST) else pathlib.Path(args.manifest)
        state = load_or_init_state(args.state)
        res = sync_tasks_index_with_manifest(manifest_path=manifest_p, state=state)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.org_waves:
        manifest_p = ORG_MANIFEST if args.manifest == str(DEFAULT_MANIFEST) else pathlib.Path(args.manifest)
        summary = run_org_4wave_dispatch(
            manifest_path=manifest_p,
            state_path=args.state,
            execute=bool(args.execute),
            pace_seconds=args.pace_seconds,
            wave_pause_seconds=args.wave_pause_seconds,
            only_wave=args.only_wave,
        )
        if args.json:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    manifest = load_manifest(args.manifest)
    execute = bool(args.execute)
    summary = dispatch_manifest(manifest, execute=execute)

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(f"=== Forensic Bug-Issue Dispatcher [{summary['mode'].upper()}] — {summary['target_repo']} ({summary['count']} issues) ===")
        for r in summary["results"]:
            print(f"  - [{r['severity']:8s}] {r['finding_id']:10s} | {r['task_uid']:34s} | {r['status']} | {r['location']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
