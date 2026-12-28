"""Companion module slice_02 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

import re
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
    r"^Merge\s+(?:remote-tracking\s+)?branch\s+['\"]?(?:origin/)?(?:main|master|develop|develop2|development|dev|staging)['\"]?",
    re.IGNORECASE,
)

REVERSE_SYNC_TITLE_RE = re.compile(
    r"^(?:Merge\s+(?:main|master)\s+(?:into|to)\s+|chore:\s*(?:sync|merge)\s+(?:latest\s+)?(?:main|master)\s+into\s+)",
    re.IGNORECASE,
)

UMBRELLA_HEAD_BRANCH_RE = re.compile(
    r"^(?:dev|develop|develop2|development|staging|release/.+)$",
    re.IGNORECASE,
)

MASS_FORMAT_KEYWORDS_RE = re.compile(
    r"\b(prettier|eslint|format(?:ting|ted)?|reformat(?:ting|ted)?|lint[- ]?fix|crlf|lf\s+line|line[- ]?ending|"
    r"whitespace|indent(?:ation)?|code[- ]?style|beautify|auto[- ]?format|gofmt|rustfmt|php-cs-fixer|"
    r"style[- ]?fix|formatting\s+only|tabs?\s+to\s+spaces?|spaces?\s+to\s+tabs?|eol\s+norm)\b",
    re.IGNORECASE,
)
