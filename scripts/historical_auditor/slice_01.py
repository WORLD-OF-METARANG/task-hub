"""Companion module slice_01 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

import json
import os
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]

ORG = "WORLD-OF-METARANG"

DEFAULT_CACHE_DIR = pathlib.Path(os.environ.get("MR_HIST_CACHE_DIR", "/tmp/mr-hist-cache"))

TIERS_BASE_XP: dict[str, float] = {
    "L1": 150.0,
    "L2": 350.0,
    "L3": 700.0,
    "L4": 1200.0,
}

SUPERVISOR_BONUS_RATE = 0.20

def _load_repo_codes() -> dict[str, str]:
    fp = ROOT / "schema" / "repo-domain-metadata.json"
    return dict(json.loads(fp.read_text(encoding="utf-8")).get("repo_short_codes", {})) if fp.is_file() else {}

REPO_CODES: dict[str, str] = _load_repo_codes()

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
    "bot@metarang.com",
    "jules@",
    "codex@",
    "noreply@github.com",
)

BOT_NAMES_EXACT = {
    "cursor agent",
    "cursor",
    "cursoragent",
    "github",
    "github actions",
    "dependabot",
    "actions-user",
    "claude",
    "copilot",
    "github copilot",
    "google labs jules",
    "semantic-release-bot",
    "metarang catalog bot",
}
