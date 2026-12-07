#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WORLD-OF-METARANG Zero-UI Repository Manager (Git Bash CLI)
- Creates new repos (task-hub) via GitHub REST API with full metadata
- Transfers all 29 legacy repos from iranpsc -> WORLD-OF-METARANG with short slugs
  while preserving 100% of Releases, tags, history, and permanent GitHub redirects
- Automatically sets clean Descriptions, Homepage URLs, SEO Topics, Merge Rules & Owning Teams

Usage:
  export GITHUB_TOKEN="ghp_ADMIN_ORG_AND_REPO_TOKEN"
  python scripts/org_repo_manager.py --create-hub
  python scripts/org_repo_manager.py --transfer --wave 1 --dry-run
  python scripts/org_repo_manager.py --transfer --wave 1 --apply
  python scripts/org_repo_manager.py --transfer --all --apply
  python scripts/org_repo_manager.py --sync-metadata --apply
"""
import argparse
import json
import os
import re
import sys
import time
import requests

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ORG = "WORLD-OF-METARANG"
LEGACY_ORG = "iranpsc"
TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

if not TOKEN:
    print("[ERROR] ابتدا توکن دارای دسترسی repo و admin:org را ست کنید: export GITHUB_TOKEN=\"ghp_...\"")
    sys.exit(1)

HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "X-GitHub-Api-Version": "2022-11-28",
}

# لینک Homepage رسمی هر مخزن (پیش‌فرض: https://metarang.com)
HOMEPAGE_MAP = {
    "task-hub": "https://metarang.com",
    "web-nextjs": "https://metarang.com",
    "app-reactjs": "https://metarang.com",
    "sso-core": "https://accounts.irpsc.com",
    "sso-web": "https://accounts.irpsc.com",
    "shop-3d-api": "https://model3d.ir",
    "shop-3d-web": "https://model3d.ir",
    "faqhub-api": "https://faqhub.ir",
    "faqhub-web": "https://faqhub.ir",
    "map-api": "https://map.irpsc.com",
    "map-web": "https://map.irpsc.com",
    "ai-mcp-server": "https://mcp.metarang.com/mcp",
}

# اصلاح توضیحات مخازنی که در نسخه قدیمی مغایرت یا کاراکتر newline داشتند
DESC_OVERRIDES = {
    "faqhub-web": "Modern RTL-friendly Next.js 15 & React 19 Q&A frontend for MetaRang FaqHub with OAuth login and level-based moderation.",
    "faqhub-api": "Laravel 13 & PHP 8.4 backend API for MetaRang FaqHub featuring Q&A management, tagging, voting, moderation, and citizen-level verification.",
    "assets-3d-models": "Official open-source 3D assets repository for MetaRang (GLB/KTX2 with automated validation) under CC BY-NC-SA 4.0 Dual-License policy.",
}

LAYER_TOPICS = {
    "frontend": ["metarang", "metaverse", "open-source", "frontend", "react", "nextjs", "typescript"],
    "backend": ["metarang", "metaverse", "open-source", "backend", "microservices", "golang", "laravel"],
    "blockchain": ["metarang", "metaverse", "open-source", "blockchain", "solidity", "foundry", "web3"],
    "3d-unity": ["metarang", "metaverse", "open-source", "unity6", "3d", "webgl", "spatial-web"],
    "ai": ["metarang", "metaverse", "open-source", "ai", "mcp", "llm", "agents"],
    "gis": ["metarang", "metaverse", "open-source", "gis", "geojson", "maplibre", "vector-tiles"],
    "ui-ux": ["metarang", "metaverse", "open-source", "design-system", "ui-ux", "figma", "rtl"],
    "security": ["metarang", "metaverse", "open-source", "security", "devsecops", "red-team", "ci-cd"],
}


def clean_desc(text, max_len=340):
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(s) > max_len:
        s = s[: max_len - 3].rstrip() + "..."
    return s


def apply_metadata(repo_name, description, homepage, topics, owning_teams, apply=False):
    base = f"https://api.github.com/repos/{ORG}/{repo_name}"
    desc = clean_desc(description)
    print(f"    -> Metadata | homepage={homepage} | topics={len(topics)} | teams={owning_teams}")
    if not apply:
        return

    # 1. Description, Homepage & Standard Merge Settings
    r = requests.patch(
        base,
        headers=HEADERS,
        json={
            "description": desc,
            "homepage": homepage,
            "has_issues": True,
            "has_projects": True,
            "allow_squash_merge": True,
            "allow_merge_commit": False,
            "allow_rebase_merge": False,
            "allow_auto_merge": True,
            "delete_branch_on_merge": True,
        },
        timeout=30,
    )
    if r.status_code != 200:
        print(f"    [WARN] PATCH metadata failed ({r.status_code}): {r.text[:200]}")

    # 2. Topics (SEO)
    tr = requests.put(f"{base}/topics", headers=HEADERS, json={"names": topics[:20]}, timeout=30)
    if tr.status_code != 200:
        print(f"    [WARN] PUT topics failed ({tr.status_code}): {tr.text[:200]}")

    # 3. Owning Teams
    for team_slug in owning_teams:
        tm = requests.put(
            f"https://api.github.com/orgs/{ORG}/teams/{team_slug}/repos/{ORG}/{repo_name}",
            headers=HEADERS,
            json={"permission": "maintain"},
            timeout=30,
        )
        if tm.status_code not in (200, 204):
            print(f"    [WARN] Team `{team_slug}` assign HTTP {tm.status_code}")


def create_task_hub():
    repo_name = "task-hub"
    base = f"https://api.github.com/repos/{ORG}/{repo_name}"
    check = requests.get(base, headers=HEADERS, timeout=30)
    desc = "Central Open-Source Task Hub, Template Archive, 7 Scientific Domains, KPI Scoring & Automated International Resume Ledger for WORLD-OF-METARANG."
    topics = ["metarang", "metaverse", "open-source", "task-hub", "governance", "automation", "international-resume"]

    if check.status_code == 200:
        print(f"[EXISTS] {ORG}/{repo_name} از قبل وجود دارد؛ در حال همگام‌سازی متادیتا...")
    else:
        r = requests.post(
            f"https://api.github.com/orgs/{ORG}/repos",
            headers=HEADERS,
            json={
                "name": repo_name,
                "description": desc,
                "homepage": "https://metarang.com",
                "private": False,
                "has_issues": True,
                "allow_squash_merge": True,
                "allow_merge_commit": False,
                "allow_rebase_merge": False,
                "allow_auto_merge": True,
                "delete_branch_on_merge": True,
            },
            timeout=30,
        )
        if r.status_code not in (200, 201):
            print(f"[ERROR] ساخت task-hub ناموفق بود (HTTP {r.status_code}): {r.text}")
            sys.exit(1)
        print(f"[CREATED] {r.json()['html_url']}")

    apply_metadata(repo_name, desc, "https://metarang.com", topics, ["core-architects", "git-management"], apply=True)
    print(f"[DONE] مخزن {ORG}/{repo_name} با موفقیت ساخته و تنظیم شد. اکنون دستور git push -u origin main را بزنید.")


def wait_for_repo(repo_name, timeout_s=60):
    url = f"https://api.github.com/repos/{ORG}/{repo_name}"
    start = time.time()
    while time.time() - start < timeout_s:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return True
        time.sleep(3)
    return False


def transfer_and_configure(targets, do_transfer=True, apply=False):
    mode = "APPLY" if apply else "DRY-RUN"
    print(f"\n=== WORLD-OF-METARANG Zero-UI Manager ({mode}) | Count: {len(targets)} ===")

    for idx, repo in enumerate(targets, start=1):
        old_name = repo["legacy_name"]
        new_name = repo["name"]
        desc = DESC_OVERRIDES.get(new_name, repo.get("description", ""))
        homepage = HOMEPAGE_MAP.get(new_name, "https://metarang.com")
        topics = LAYER_TOPICS.get(repo.get("layer", ""), ["metarang", "metaverse", "open-source"])
        teams = repo.get("owning_teams", [])

        print(f"\n[{idx}/{len(targets)}] {LEGACY_ORG}/{old_name}  ==>  {ORG}/{new_name} (Wave {repo['wave']})")

        exists_new = requests.get(f"https://api.github.com/repos/{ORG}/{new_name}", headers=HEADERS, timeout=20).status_code == 200
        if exists_new:
            print(f"    -> [ALREADY IN {ORG}] در حال همگام‌سازی توضیحات، لینک و تیم‌ها...")
            apply_metadata(new_name, desc, homepage, topics, teams, apply=apply)
            continue

        if not do_transfer:
            print(f"    -> [SKIP] مخزن هنوز در {ORG} نیست (حالت --sync-metadata).")
            continue

        exists_old = requests.get(f"https://api.github.com/repos/{LEGACY_ORG}/{old_name}", headers=HEADERS, timeout=20).status_code == 200
        if not exists_old:
            print(f"    -> [WARN] مخزن {LEGACY_ORG}/{old_name} پیدا نشد؛ بررسی نام/دسترسی لازم است.")
            continue

        print(f"    -> Transfer API: POST /repos/{LEGACY_ORG}/{old_name}/transfer (new_owner={ORG}, new_name={new_name})")
        if not apply:
            apply_metadata(new_name, desc, homepage, topics, teams, apply=False)
            continue

        tr = requests.post(
            f"https://api.github.com/repos/{LEGACY_ORG}/{old_name}/transfer",
            headers=HEADERS,
            json={"new_owner": ORG, "new_name": new_name},
            timeout=30,
        )
        if tr.status_code not in (200, 201, 202):
            print(f"    -> [ERROR] خطا در انتقال (HTTP {tr.status_code}): {tr.text[:250]}")
            continue

        print("    -> در انتظار تکمیل انتقال در سرور گیت‌هاب (حفظ ۱۰۰٪ Releases)...")
        if wait_for_repo(new_name, timeout_s=60):
            print(f"    -> [TRANSFERRED] https://github.com/{ORG}/{new_name}")
            apply_metadata(new_name, desc, homepage, topics, teams, apply=True)
        else:
            print(f"    -> [TIMEOUT] انتقال هنوز در صف گیت‌هاب است؛ چند دقیقه بعد --sync-metadata --apply را اجرا کنید.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--create-hub", action="store_true", help="Create WORLD-OF-METARANG/task-hub via API")
    parser.add_argument("--transfer", action="store_true", help="Transfer repos from iranpsc with short slugs")
    parser.add_argument("--sync-metadata", action="store_true", help="Only update descriptions, links, topics & teams")
    parser.add_argument("--wave", type=int, choices=[1, 2, 3], help="Filter by migration wave")
    parser.add_argument("--all", action="store_true", help="Process all 29 repos")
    parser.add_argument("--repo", type=str, help="Process a single repo by new slug (e.g. ui-ux)")
    parser.add_argument("--apply", action="store_true", help="Apply real mutations on GitHub")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    args = parser.parse_args()

    if args.create_hub:
        create_task_hub()
        return

    if not (args.transfer or args.sync_metadata):
        parser.print_help()
        sys.exit(0)

    registry = json.load(open("schema/repo-registry.json", encoding="utf-8"))
    targets = registry["repositories"]
    if args.wave:
        targets = [r for r in targets if r["wave"] == args.wave]
    elif args.repo:
        targets = [r for r in targets if r["name"] == args.repo]
    elif not args.all:
        print("[ERROR] یکی از پارامترهای --wave 1/2/3 ، --repo <name> یا --all را مشخص کنید.")
        sys.exit(1)

    transfer_and_configure(targets, do_transfer=args.transfer, apply=args.apply)


if __name__ == "__main__":
    main()
