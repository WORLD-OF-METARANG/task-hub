# MR-GOV-OPS-HARDEN-01 — Governance & Ops Hardening (`1010` User-Agent, 40-Repo Science Branches, Auto-Taxonomy & Master Sheets Sync)

## English Summary

This package hardens `WORLD-OF-METARANG/task-hub` across three critical operational planes prior to `stage6-backend`:

1. **Fix 2 — Cloudflare `HTTP 403 / 1010` User-Agent & 40-Repo Science-Branch Parity:**
   - Added explicit `User-Agent: MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)` header to `scripts/rebuild_ledgers.py` (`post_signed_xp_award_callback`) and `worker/src/xp-notify.js` (`dispatchXpAwardNotification` HTTP fallback).
   - Audited all 40 active repositories in `schema/repo-registry.json` and completed all 18 canonical Persian + English science-branch definitions across `worker/src/xp-notify.js` (`SCIENCE_BRANCH_LABELS`) and `scripts/rebuild_ledgers.py` (`CANONICAL_BRANCH_TITLES`).
   - Updated `worker/src/index.js` (`pull_request.closed` and `issues.closed`) so target repository canonical `science_branch` from `repo-registry.json` takes precedence over a multi-repo parent task's hub branch — fixing `shared-sdk#5` (`MR-README-01-WAVE1`) to resolve accurately to `shared-client-runtime-sdk` instead of erroneously falling back to `devsecops-automation`.
2. **Fix 3 — Automated Taxonomy Label Inference + Full Backfill (`task-hub#74`..latest):**
   - Added deterministic `worker/src/taxonomy-labels.js` wired into `handleHubIssueSync` (`issues.opened` / `issues.edited`) and matching Python helper `scripts/enforce_issue_taxonomy_labels.py` (also wired into `.github/workflows/validate-task-schema.yml`).
   - Auto-creates missing `target:<repo_slug>` labels with consistent org hex colors and applies canonical `domain:*`, `target:*`, `tier:L1..L4`, `track:open-source`, `tech:aligned`, `stage:*`, and `cross:dual-repo` / `cross:multi-repo` / `epic:cross-repo` labels.
   - Retroactively backfilled 100% of `task-hub` issues `#74`..`#104`.
3. **Fix 4 — Google Sheets Master Sync (`Discussions_Queue` & 5 Sibling Tabs, 40-Repo Parity):**
   - Replaced generic boilerplate prose in `worker/src/staged-publication-queue.js` (`buildAutoLongformBilingualProse`) and added `syncCompletedTaskToDiscussionsQueue` so merged PRs automatically transition `TASK:<UID>` rows (and live GitHub Discussions) from `[OPEN TASK]` to `[COMPLETED]` with real specialist `HM-2000001 (@hosseinqadiri)`, awarded XP, and merged PR links while keeping >351 pure prose words per language.
   - Added `scripts/sync_master_sheets_ledgers.py` and upgraded `scripts/google-sheets-oneway-discussions-sync.gs` preserving the locked 22-column `Discussions_Queue` schema (`SHEET_PUBLISH_LOCKED`, social URLs in columns `P..U` intact) while achieving full 40-repo parity across `Repo_Registry`, `Dashboard_Summary`, `Issues_Queue`, `Repo_Readmes_Master` (`shared-sdk` `7/7 SYNCED` under `AUDIT-v2026.12.19-R3`), and `Org_Audit_Snapshots`.

### Local Verification Commands
```bash
python3 -m unittest discover -s tests -v
npm --prefix worker test
```

---

## خلاصه فارسی

این بسته اصلاحی در مخزن `WORLD-OF-METARANG/task-hub` سه محور حیاتی زیرساختی و حاکمیتی را پیش از ورود به `stage6-backend` تثبیت می‌کند:

1. **رفع خطای `HTTP 403 / 1010` کلودفلر و تکمیل نگاشت شاخه‌های علمی ۴۰ مخزن:** افزودن هدر صریح `User-Agent: MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)` در `scripts/rebuild_ledgers.py` و `worker/src/xp-notify.js`، تکمیل تمامی ۱۸ شاخه علمی فارسی+انگلیسی در رجیستری و اولویت‌دهی به شاخه واقعی مخزن هدف روی مرج PRها (رفع باگ `shared-sdk#5` به `shared-client-runtime-sdk`).
2. **برچسب‌گذاری خودکار تاکسونومی و Backfill کامل (`#74` تا جدیدترین):** پیاده‌سازی موتور قطعی `worker/src/taxonomy-labels.js` و `scripts/enforce_issue_taxonomy_labels.py` برای درج خودکار برچسب‌های کامل تاکسونومی و ایجاد لیبل‌های مفقود `target:<repo>` با رنگ استاندارد سازمان، همراه با Backfill کامل تمامی ایشوهای `#74` تا `#104`.
3. **بازنگری و همگام‌سازی شیت مرکزی ۴۰ مخزن و دیسکاشن‌ها:** جایگزینی متون کلیشه‌ای `Discussions_Queue` با خلاصه‌های مهندسی دوزبانه مبتنی بر شواهد واقعی تسک، همگام‌سازی چرخه `[OPEN TASK]` به `[COMPLETED]` با امتیاز واقعی و لینک PR ادغام‌شده، و پوشش کامل ۴۰ مخزن (از جمله `REPO-040` `audit-engine` و وضعیت `7/7 SYNCED` برای `shared-sdk` تحت `AUDIT-v2026.12.19-R3`) با حفظ کامل قفل ۲۲ ستونی (`SHEET_PUBLISH_LOCKED`) و ستون‌های انسانی `P..U`.
