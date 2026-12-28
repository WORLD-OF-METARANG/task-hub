"""Companion module slice_04 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

import pathlib
import re
from historical_auditor.slice_02 import IGNORED_PATH_PREFIXES, IGNORED_SUFFIXES, LOCKFILE_BASENAMES, MASS_FORMAT_KEYWORDS_RE, REVERT_HEADLINE_RE, REVERT_PR_RE, REVERT_SHA_RE
from historical_auditor.slice_03 import FORMAT_CONFIG_FILES, FUNCTIONAL_KEYWORDS_RE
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
