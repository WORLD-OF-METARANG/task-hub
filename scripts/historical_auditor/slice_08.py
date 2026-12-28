"""Companion module slice_08 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
import json
import pathlib
import subprocess
import time
from historical_auditor.slice_01 import ORG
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
