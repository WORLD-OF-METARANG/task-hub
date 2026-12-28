"""Companion module slice_09 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from collections import defaultdict
import pathlib
import subprocess
from historical_auditor.slice_02 import MERGE_PR_SUBJECT_RE, PR_NUM_IN_SUBJECT_RE
def parse_local_main_history(bare_path: pathlib.Path, default_branch: str) -> dict[str, Any]:
    """
    Reads FULL `origin/main` branch commit graph (all reachable ancestry, not just
    `--first-parent`) and changed filenames locally with ZERO blob fetches.
    """
    rev_all = subprocess.run(
        ["git", "--git-dir", str(bare_path), "rev-list", default_branch],
        capture_output=True,
        text=True,
        check=False,
    )
    if rev_all.returncode != 0:
        return {
            "reachable": set(),
            "first_parent_shas": set(),
            "first_parent": [],
            "all_commits": [],
            "files_by_sha": {},
            "meta_by_sha": {},
            "pr_ref_shas": {},
        }

    reachable = {line.strip() for line in rev_all.stdout.splitlines() if line.strip()}

    rev_fp = subprocess.run(
        ["git", "--git-dir", str(bare_path), "rev-list", "--first-parent", default_branch],
        capture_output=True,
        text=True,
        check=False,
    )
    first_parent_shas = {line.strip() for line in rev_fp.stdout.splitlines() if line.strip()}

    # ALL reachable commits on origin/main in chronological/topological order with changed filenames
    sep = "\x1e"
    fmt = f"__CMT__%H{sep}%P{sep}%aI{sep}%cI{sep}%an{sep}%ae{sep}%cn{sep}%ce{sep}%s{sep}%b__ENDBODY__"
    log_all = subprocess.run(
        ["git", "--git-dir", str(bare_path), "log", "--reverse", f"--format={fmt}", "--name-only", default_branch],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    all_commits: list[dict[str, Any]] = []
    first_parent: list[dict[str, Any]] = []
    files_by_sha: dict[str, list[str]] = {}
    meta_by_sha: dict[str, dict[str, Any]] = {}
    pr_ref_shas: dict[int, list[str]] = defaultdict(list)

    chunks = log_all.stdout.split("__CMT__")
    for ch in chunks:
        if not ch.strip() or "__ENDBODY__" not in ch:
            continue
        header_part, files_part = ch.split("__ENDBODY__", 1)
        fields = header_part.split(sep)
        if len(fields) < 10:
            continue
        sha, parents_s, a_iso, c_iso, aname, aemail, cname, cemail, subj, body = fields[:10]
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
            "committer_name": cname.strip(),
            "committer_email": cemail.strip(),
            "subject": subj.strip(),
            "body": body.strip(),
            "files": files,
            "is_first_parent": sha in first_parent_shas,
        }
        all_commits.append(rec)
        if sha in first_parent_shas:
            first_parent.append(rec)
        files_by_sha[sha] = files
        meta_by_sha[sha] = rec

        m_mpr = MERGE_PR_SUBJECT_RE.search(rec["subject"])
        m_sq = PR_NUM_IN_SUBJECT_RE.search(rec["subject"])
        ref_num = int(m_mpr.group(1)) if m_mpr else (int(m_sq.group(1)) if m_sq else None)
        if ref_num is not None:
            pr_ref_shas[ref_num].append(sha)

    return {
        "reachable": reachable,
        "first_parent_shas": first_parent_shas,
        "first_parent": first_parent,
        "all_commits": all_commits,
        "files_by_sha": files_by_sha,
        "meta_by_sha": meta_by_sha,
        "pr_ref_shas": dict(pr_ref_shas),
    }
