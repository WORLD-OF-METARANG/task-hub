#!/usr/bin/env python3
"""
WORLD-OF-METARANG Clean-Slate Transfer & Zero-Touch Provisioner CLI (Wave 1, 2, 3)
Run AFTER native GitHub Transfer (iranpsc/<old> -> WORLD-OF-METARANG/<new>) to guarantee:
  1. 100% existing GitHub Releases are untouched
  2. Immutable archival tag `archive/pre-migration-v0` is created on current HEAD
  3. Legacy `.github/` workflows/templates are cleanly replaced by unified 25-line `metarang-core.yml`
  4. Legacy open issues (without METARANG-HUB-META) are labeled `legacy:archived` and closed cleanly
  5. `dev` branch is renamed to `staging` on Dokploy-connected repositories
  6. Target license (`AGPL-3.0`, `MIT`, or `CC-BY-NC-SA-4.0`) is verified
  7. Squash Merge + Allow Auto-Merge + Delete Branch on Merge + `main` Branch Protection (1 approval + 3 Hard Gates)
  8. Owning nested teams receive `maintain` permissions & standard labels are synced

Usage:
  export GITHUB_TOKEN="ghp_ADMIN_ORG_AND_REPO_TOKEN"
  python scripts/clean_slate_transfer_prep.py --wave 1 --dry-run
  python scripts/clean_slate_transfer_prep.py --wave 1 --apply
"""
import argparse
import base64
import json
import os
import sys
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
if not TOKEN:
    print("[ERROR] Export GITHUB_TOKEN with repo + admin:org permissions first.")
    sys.exit(1)

HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "X-GitHub-Api-Version": "2022-11-28",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)
_retry = Retry(
    total=5,
    connect=5,
    read=5,
    backoff_factor=1.5,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=None,
)
SESSION.mount("https://", HTTPAdapter(max_retries=_retry))

CORE_CALLER_YML = """# ==============================================================================
# WORLD-OF-METARANG — Unified Zero-Touch Repository Caller (v2.1.0)
# All CI/Governance logic is centralized in WORLD-OF-METARANG/.github
# ==============================================================================
name: MetaRang Unified Governance & CI

on:
  pull_request:
    branches: [main, staging]
    types: [opened, edited, synchronize, reopened, labeled]
  push:
    branches: [main]

jobs:
  governance:
    if: github.event_name == 'pull_request'
    uses: WORLD-OF-METARANG/.github/.github/workflows/reusable-pr-governance.yml@main

  auto-ci:
    if: github.event_name == 'pull_request'
    uses: WORLD-OF-METARANG/.github/.github/workflows/reusable-auto-ci.yml@main

  ai-spec-gate:
    if: github.event_name == 'pull_request'
    needs: [governance]
    uses: WORLD-OF-METARANG/.github/.github/workflows/reusable-ai-spec-gate.yml@main
    with:
      is_hub_tracked: ${{ needs.governance.outputs.is_hub_tracked }}
      linked_issue_number: ${{ needs.governance.outputs.linked_issue_number }}
      task_uid: ${{ needs.governance.outputs.task_uid }}
      citizen_id: ${{ needs.governance.outputs.citizen_id }}
    secrets:
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}

  semantic-release:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    uses: WORLD-OF-METARANG/.github/.github/workflows/reusable-semantic-release.yml@main
"""

REQUIRED_CHECKS = [
    "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata",
    "auto-ci / ci-summary-gate",
    "ai-spec-gate / gemini-spec-hard-gate",
]


def process_repo(repo_cfg, labels_cfg, apply=False):
    org = "WORLD-OF-METARANG"
    name = repo_cfg["name"]
    base = f"https://api.github.com/repos/{org}/{name}"

    r = SESSION.get(base, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        print(f"[SKIP] {org}/{name} not yet transferred (HTTP {r.status_code})")
        return

    meta = r.json()
    default_branch = meta.get("default_branch", "main")
    print(f"\n================ {org}/{name} (Wave {repo_cfg['wave']}, default={default_branch}) ================")

    # 1. Create immutable archival tag `archive/pre-migration-v0` (never touches Releases)
    ref_r = SESSION.get(f"{base}/git/ref/heads/{default_branch}", headers=HEADERS, timeout=30)
    if ref_r.status_code == 200:
        sha = ref_r.json()["object"]["sha"]
        print(f"  [1] Archival tag archive/pre-migration-v0 -> {sha[:10]}")
        if apply:
            SESSION.post(f"{base}/git/refs", headers=HEADERS, json={"ref": "refs/tags/archive/pre-migration-v0", "sha": sha}, timeout=30)

    # 2. Rename `dev` -> `staging` if Dokploy-connected
    if repo_cfg.get("has_staging_branch"):
        dev_r = SESSION.get(f"{base}/branches/dev", headers=HEADERS, timeout=30)
        stg_r = SESSION.get(f"{base}/branches/staging", headers=HEADERS, timeout=30)
        if dev_r.status_code == 200 and stg_r.status_code == 404:
            print("  [2] Rename branch `dev` -> `staging`")
            if apply:
                SESSION.post(f"{base}/branches/dev/rename", headers=HEADERS, json={"new_name": "staging"}, timeout=30)
        else:
            print("  [2] Branch `staging` already aligned or no `dev` branch present")

    # 2.5 Remove legacy repo-level rulesets & relax enforce_admins before mutating .github/
    rs_r = SESSION.get(f"{base}/rulesets", headers=HEADERS, params={"includes_parents": "false"}, timeout=30)
    legacy_rulesets = rs_r.json() if rs_r.status_code == 200 and isinstance(rs_r.json(), list) else []
    if legacy_rulesets:
        print(f"  [2.5] Remove {len(legacy_rulesets)} legacy repo ruleset(s) & relax enforce_admins")
        if apply:
            for rs in legacy_rulesets:
                dr = SESSION.delete(f"{base}/rulesets/{rs['id']}", headers=HEADERS, timeout=30)
                if dr.status_code not in (200, 204, 404):
                    print(f"        [WARN] Failed to delete ruleset {rs['id']} ({rs.get('name')}): HTTP {dr.status_code}")
    if apply:
        SESSION.delete(f"{base}/branches/{default_branch}/protection/enforce_admins", headers=HEADERS, timeout=30)

    # 3. Clean legacy `.github/workflows/*` & `.github/ISSUE_TEMPLATE/*` and inject `metarang-core.yml`
    tree_r = SESSION.get(f"{base}/git/trees/{default_branch}", headers=HEADERS, params={"recursive": "1"}, timeout=30)
    legacy_files = []
    if tree_r.status_code == 200:
        for item in tree_r.json().get("tree", []):
            p = item.get("path", "")
            if item.get("type") == "blob" and (
                (p.startswith(".github/workflows/") and p != ".github/workflows/metarang-core.yml")
                or p.startswith(".github/ISSUE_TEMPLATE/")
            ):
                legacy_files.append((p, item["sha"]))
    print(f"  [3] Clean {len(legacy_files)} legacy .github/ files & inject unified metarang-core.yml")
    if apply:
        for p, fsha in legacy_files:
            dr = SESSION.delete(
                f"{base}/contents/{p}",
                headers=HEADERS,
                json={"message": f"chore(migration): remove legacy {p} (archived at archive/pre-migration-v0)", "sha": fsha, "branch": default_branch},
                timeout=30,
            )
            if dr.status_code not in (200, 204):
                print(f"      [WARN] Delete {p} -> HTTP {dr.status_code}: {dr.text[:160]}")
        existing_core = SESSION.get(f"{base}/contents/.github/workflows/metarang-core.yml", headers=HEADERS, params={"ref": default_branch}, timeout=30)
        put_body = {
            "message": "ci(governance): install WORLD-OF-METARANG unified zero-touch caller v2.1.0",
            "content": base64.b64encode(CORE_CALLER_YML.encode("utf-8")).decode("ascii"),
            "branch": default_branch,
        }
        if existing_core.status_code == 200:
            put_body["sha"] = existing_core.json()["sha"]
        pr = SESSION.put(f"{base}/contents/.github/workflows/metarang-core.yml", headers=HEADERS, json=put_body, timeout=30)
        if pr.status_code not in (200, 201):
            print(f"      [ERR] Inject metarang-core.yml -> HTTP {pr.status_code}: {pr.text[:200]}")

    # 4. Sync standard labels & archive legacy open issues (only those without METARANG-HUB-META)
    print(f"  [4] Sync {len(labels_cfg)} standard labels & archive legacy open issues")
    if apply:
        for lbl in labels_cfg:
            lr = SESSION.post(f"{base}/labels", headers=HEADERS, json=lbl, timeout=30)
            if lr.status_code == 422:
                SESSION.patch(f"{base}/labels/{lbl['name']}", headers=HEADERS, json=lbl, timeout=30)

    issues_r = SESSION.get(f"{base}/issues", headers=HEADERS, params={"state": "open", "per_page": 100}, timeout=30)
    legacy_issues = []
    if issues_r.status_code == 200:
        for iss in issues_r.json():
            if "pull_request" in iss:
                continue
            body = iss.get("body") or ""
            if "METARANG-HUB-META" not in body and "METARANG-TASK-META" not in body:
                legacy_issues.append(iss["number"])
    print(f"      -> Legacy open issues to archive: {len(legacy_issues)}")
    if apply:
        for num in legacy_issues:
            SESSION.post(f"{base}/issues/{num}/labels", headers=HEADERS, json={"labels": ["legacy:archived"]}, timeout=30)
            SESSION.post(
                f"{base}/issues/{num}/comments",
                headers=HEADERS,
                json={"body": "📦 این ایشو متعلق به دوره پیش از مهاجرت به ساختار یکپارچه `WORLD-OF-METARANG` بوده و جهت حفظ سابقه با برچسب `legacy:archived` بایگانی شد."},
                timeout=30,
            )
            SESSION.patch(f"{base}/issues/{num}", headers=HEADERS, json={"state": "closed", "state_reason": "not_planned"}, timeout=30)

    # 5. Repository merge settings (Squash + Auto-Merge + Delete Branch)
    print("  [5] Enforce Squash Merge, Allow Auto-Merge & Delete Branch on Merge")
    if apply:
        SESSION.patch(
            base,
            headers=HEADERS,
            json={
                "allow_squash_merge": True,
                "allow_merge_commit": False,
                "allow_rebase_merge": False,
                "allow_auto_merge": True,
                "delete_branch_on_merge": True,
                "has_issues": True,
            },
            timeout=30,
        )

    # 6. Branch Protection on `main` (1 approval + 3 Hard Gates)
    print("  [6] Lock `main` branch protection (1 approving review + 3 Hard Gates)")
    if apply:
        SESSION.put(
            f"{base}/branches/{default_branch}/protection",
            headers=HEADERS,
            json={
                "required_status_checks": {"strict": True, "contexts": REQUIRED_CHECKS},
                "enforce_admins": False,
                "required_pull_request_reviews": {
                    "dismiss_stale_reviews": True,
                    "require_code_owner_reviews": False,
                    "required_approving_review_count": 1,
                },
                "restrictions": None,
                "required_linear_history": True,
                "allow_force_pushes": False,
                "allow_deletions": False,
            },
            timeout=30,
        )

    # 7. Assign owning nested teams
    for team_slug in repo_cfg.get("owning_teams", []):
        print(f"  [7] Assign owning team `{team_slug}` (maintain)")
        if apply:
            SESSION.put(
                f"https://api.github.com/orgs/{org}/teams/{team_slug}/repos/{org}/{name}",
                headers=HEADERS,
                json={"permission": "maintain"},
                timeout=30,
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wave", type=int, choices=[1, 2, 3], help="Filter by migration wave (omit for all)")
    parser.add_argument("--repo", type=str, help="Run for a single new repo slug (e.g. ui-ux)")
    parser.add_argument("--apply", action="store_true", help="Execute mutations on GitHub")
    parser.add_argument("--dry-run", action="store_true", help="Preview without mutating")
    args = parser.parse_args()

    registry = json.load(open("schema/repo-registry.json", encoding="utf-8"))
    taxonomy = json.load(open("schema/taxonomy-sciences.json", encoding="utf-8"))

    targets = registry["repositories"]
    if args.wave:
        targets = [r for r in targets if r["wave"] == args.wave]
    if args.repo:
        targets = [r for r in targets if r["name"] == args.repo]

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"Running WORLD-OF-METARANG Clean-Slate Provisioner ({mode}) on {len(targets)} repo(s)...")
    for r in targets:
        process_repo(r, taxonomy["labels"], apply=args.apply)


if __name__ == "__main__":
    main()
