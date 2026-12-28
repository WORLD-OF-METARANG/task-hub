"""Companion module slice_10 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

import pathlib
import subprocess
def compute_patch_id_for_commit(bare_path: pathlib.Path, sha: str) -> str | None:
    """Computes stable `git patch-id --stable` for a commit when checking squash/rebase landings."""
    show = subprocess.run(
        ["git", "--git-dir", str(bare_path), "show", "--format=", "--patch", sha],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    if show.returncode != 0 or not show.stdout.strip():
        return None
    pid = subprocess.run(
        ["git", "patch-id", "--stable"],
        input=show.stdout,
        capture_output=True,
        text=True,
        check=False,
    )
    if pid.returncode != 0 or not pid.stdout.strip():
        return None
    first = pid.stdout.strip().splitlines()[0].split()
    return first[0] if first else None

def get_merge_commit_branch_shas(bare_path: pathlib.Path, merge_sha: str) -> set[str]:
    """
    Returns commit SHAs introduced by the second parent of a merge commit (`M^1..M^2`).
    Used to map history-rewritten PR merge commits (e.g. after `git filter-repo`) to their
    rewritten branch commits so Pass 3 never double-counts them as direct pushes.
    """
    proc = subprocess.run(
        ["git", "--git-dir", str(bare_path), "rev-list", f"{merge_sha}^1..{merge_sha}^2"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return set()
    return {ln.strip() for ln in proc.stdout.splitlines() if ln.strip()}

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
        headRefName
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
              committer {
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
