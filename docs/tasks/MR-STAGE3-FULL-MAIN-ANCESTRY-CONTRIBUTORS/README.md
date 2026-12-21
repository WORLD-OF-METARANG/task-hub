# Task Handoff — `MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS` (`WORLD-OF-METARANG/task-hub`)

- **Task-UID:** `MR-STAGE3-FULL-MAIN-ANCESTRY-CONTRIBUTORS`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Master Hub Issue:** `Closes WORLD-OF-METARANG/task-hub#143`

## English — Architectural Deliverables
1. **Full `origin/main` Ancestry & GitFlow `feature -> dev -> main` Recovery (`scripts/deep_historical_tasks_auditor.py`):**
   - Replaced `--first-parent`-only commit parsing with full `git rev-list origin/main` ancestry (`parse_local_main_history`), capturing `committer` fields, `Co-authored-by:` trailers, `headRefName`, and `PR` subject references (`pr_ref_shas`).
   - Added deterministic `classify_landed_prs()` recovering merged PRs across four verified mechanisms:
     1. `DIRECT_ANCESTRY` / `GITFLOW_ANCESTRY` (`merge_commit_sha` in full `origin/main` ancestry regardless of `baseRefName`, e.g., `dev`, `develop`, `develop2`, `development`, `release/*`),
     2. `REWRITTEN_SHA_REF` / `GITFLOW_REWRITTEN_REF` (`Merge pull request #N` / `(#N)` in `origin/main` after `git filter-repo` history rewrites such as `sso-core`),
     3. `SQUASH_PROMOTED_UMBRELLA` / `SQUASH_PROMOTED_COMMIT` (underlying `feature -> dev` PR commits contained in a landed `dev -> main` umbrella PR),
     4. `PATCH_ID_MATCH` (`git patch-id --stable` fallback).
   - Strictly excludes unmerged `dev`/`staging` PRs (e.g., `world-3d-client` PRs `#13`/`#14` by `@benyamindeveloper` whose commits have not landed on `origin/main`), reverse `main -> dev` sync PRs (`is_reverse_sync_pr`), and non-main PRs covered exclusively by live-credited umbrella PRs (`verified-completions.json`).
   - Added `deduplicate_umbrella_pr_commits()` enforcing **zero double-counting** on umbrella promotion PRs: underlying `feature -> dev` PRs receive `100%` specialist authoring credit (proportional `share_pct` on multi-author PRs, `+20%` defect-free supervisor review credit), already-credited commit SHAs are excluded from the umbrella PR's authoring LOC, and distinct umbrella release mergers receive `+20%` supervisor integration credit + net-new direct commits only.
   - Fixed `>50`-commit multi-author PR hydration (`hydrate_pr_commits` using `--slurp` REST pagination + GraphQL `commit_stats`) so trailing commits (e.g., `@SiyamakSaadatpour`'s 48 commits on 68-commit `world-3d-client` PR #1) receive full weight instead of zero.
2. **41-Repository Programmatic Completeness Reconciliation & Ledger Rebuild:**
   - Added `reconcile_repo_contributors()` and `verify_rest_author_is_placeholder_bot()` cross-checking every active repository dynamically from `schema/repo-registry.json` against `GET /repos/WORLD-OF-METARANG/{repo}/contributors?anon=1` and full `git rev-list origin/main` ancestry.
   - Achieved `41/41` `COMPLETE` reconciliation (`0` missing human `origin/main` contributors across all 41 repositories; bot & `GitHub Actions <your-email@example.com>` placeholder-email artifact `renoschubert` on `shop-3d-api` transparently documented in `bot_or_placeholder_excluded`).
   - Rebuilt `ledger/historical-tasks-catalog.json` (`1,676` `HT-*` tasks), `ledger/historical-deliveries.json` (`1,688` deliveries), `ledger/supervisor-reviews.json` (`214` defect-free reviews, `+22,710.0 XP`), `ledger/contributors-xp.json`, `ledger/contributors-master-sheet.json`, `contributors/LEADERBOARD.md`, all `26` flat profiles in `contributors/profiles/`, and all `7/7` localized `README.md` files.
3. **Regression Test Suite (`tests/test_full_main_ancestry_contributors.py`):**
   - Covers second-parent GitFlow `feature -> dev -> main` recovery, unmerged `dev`/`staging` exclusion, reverse-sync exclusion, umbrella-PR zero double-counting deduplication, `>50`-commit hydration, `Co-authored-by:` / distinct human `committer` resolution, placeholder-email bot filtering, and live `41/41` ledger + flat profile completeness assertions.

<div dir="rtl">

## فارسی — خلاصه تحویل مهندسی
۱. **بازیابی کامل شجره `origin/main` و جریان GitFlow (`scripts/deep_historical_tasks_auditor.py`):**
   - جایگزینی پیمایش محدود `--first-parent` با کل شجره دسترس‌پذیر `git rev-list origin/main`، استخراج `Co-authored-by:`، تمایز `author` و `committer` و بازیابی PRهای `feature -> dev/develop/release/* -> main` که واقعاً روی `origin/main` نشسته‌اند (شامل PRهای بازنویسی‌شده با `git filter-repo` در `sso-core` و PRهای Squash-Promoted مانند `geo-maps#14` و `web-nextjs`).
   - حذف کامل شمارش مضاعف روی PRهای چتری (`Develop to main` / `Dev`): امتیاز ۱۰۰٪ نویسندگی به PRهای زیرین تخصیص داده شده، SHAهای ثبت‌شده از LOC PR چتری حذف می‌گردد و سرپرست ادغام‌کننده صرفاً پاداش `+20%` داوری و کامیت‌های خالص جدید را دریافت می‌کند. کارهای ادغام‌نشده در `dev`/`staging` (مانند PRهای `#13` و `#14` در `world-3d-client`) همچنان خارج از دفترکل `main` باقی می‌مانند.
۲. **تطبیق کامل ۴۱ مخزن و بازسازی دفترکل‌ها و پروفایل‌های تخت:**
   - تطبیق برنامه‌نویسی‌شده تمامی ۴۱ مخزن با `GET /contributors?anon=1` و شجره کامل `origin/main` با نتیجه `41/41 COMPLETE` (`0` مشارکت‌کننده انسانی ازقلم‌افتاده) و بازسازی کامل `contributors/profiles/` (تخت، تک‌حسابی بدون ادغام اکانت‌ها)، `contributors/LEADERBOARD.md`، `README.md` هفت‌زبانه و `ledger/contributors-master-sheet.json`.
۳. **تست‌های رگرسیون خودکار (`tests/test_full_main_ancestry_contributors.py`):**
   - پوشش کامل بازیابی GitFlow، عدم شمارش مضاعف PRهای چتری، هیدراتاسیون PRهای بیش از ۵۰ کامیت و تضمین عدم حذف هیچ مشارکت‌کننده انسانی `origin/main`.

</div>

## Local Verification Commands
```bash
python3 -B -m py_compile scripts/deep_historical_tasks_auditor.py
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/
npm --prefix worker test
```
