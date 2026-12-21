# MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS — Task Handoff

## English Summary

This deliverable completes a deep, strictly `origin/main`-only historical audit across all **41 `WORLD-OF-METARANG` repositories** (validated first via Stage A deep pilot on `WORLD-OF-METARANG/web-nextjs`, then executed across all remaining 40 repositories in Stage B), migrating the contributor portfolio architecture to flat 1-account-1-profile Markdown files and adding the 7th Google Sheet tab (`Contributors_Master`).

### Key Deliverables
- **Deep `main`-Only Auditor (`scripts/deep_historical_tasks_auditor.py`) & Schema (`schema/historical-tasks-catalog.schema.json`):**
  - Strictly audits code landed on each repository's default branch (`main`), excluding unmerged `staging`/`dev`/feature branches and deduplicating against `ledger/verified-completions.json`.
  - Neutralizes reverted PRs/commits (`REVERTED_NET_ZERO`, `0 XP`) and caps automated mass-formatting/lint/whitespace sweeps strictly at `L1` (`150 XP` base).
  - Assigns deterministic chronological Historical Task IDs (`HT-<REPO_CODE>-<NNNN>`) with inferred `capability_domain`, `feature_module`, bilingual summaries, and `evolution_ready_anchor` (`Evolves-From: HT-*`) in `ledger/historical-tasks-catalog.json` (`1,555` tasks across `41/41` repositories).
  - Computes proportional multi-author PR attribution (`share_pct` summing to `100.0%`) excluding bots, merge-back commits, and lockfiles/vendored paths.
  - Awards `+20%` Supervisor & Final Human Code Arbiter Credit (`ledger/supervisor-reviews.json`) for defect-free merged PRs approved/merged by human supervisors distinct from the PR's code author(s), while strictly denying bonus (`0 XP`) on faulty PRs logged in `ledger/accountability-log.json`.
- **Flat 1-Account-1-Profile Architecture (`contributors/profiles/`):**
  - Eliminated `contributors/profiles/unclaimed/` completely; all claimed (`HM-*.md`) and unclaimed (`<github_login>.md` / `git-<handle>.md`) profiles live flat in `contributors/profiles/` with zero account merging.
  - Upgraded auto-claim migration across `scripts/rebuild_ledgers.py`, `worker/src/index.js`, `worker/src/xp-notify.js`, and `worker/src/accountability-appeals.js` to migrate flat `<login>.md` into `HM-XXXXXXX.md` and bind `ledger/supervisor-reviews.json`.
- **7-Language `task-hub` Front-Page Display & 7th Google Sheet Tab (`Contributors_Master`):**
  - Unified all-contributor leaderboard published across `README.md` and all 6 translations (`docs/i18n/README.{fa,ar,ru,zh,tr,ja}.md`) with monotonic `METARANG-DOC-REV` stamps.
  - Emits `ledger/contributors-xp.json` and `ledger/contributors-master-sheet.json` (15 columns) and upgrades `scripts/google-sheets-oneway-discussions-sync.gs` (`syncContributorsMasterTab()` called inside `syncAllMasterTabsOneWay()`).

### Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
npm --prefix worker test
```

---

## خلاصه فارسی

این تحویل‌دادنی، بازرسی عمیق و انحصاری شاخه `main` را در تمامی **۴۱ مخزن سازمان `WORLD-OF-METARANG`** (ابتدا به‌صورت پایلوت عمیق روی `web-nextjs` و سپس تعمیم کامل به ۴۰ مخزن دیگر) تکمیل کرده و معماری پروفایل‌ها، کاتالوگ تسک‌های تاریخی (`HT-*`)، نمای ۷زبانه `task-hub` و تب هفتم گوگل شیت (`Contributors_Master`) را یکپارچه می‌سازد.

### دستاوردهای کلیدی
- **موتور بازرسی عمیق `main`-only (`scripts/deep_historical_tasks_auditor.py`):** استخراج انحصاری کدهای ادغام‌شده روی `origin/main` با حذف تداخل با `verified-completions.json`، خنثی‌سازی کامیت‌های Revert (`REVERTED_NET_ZERO`, `0 XP`)، اعمال سقف `L1` (`150 XP`) برای تغییرات فرمت انبوه، ثبت `۱,۵۵۵` تسک تاریخی `HT-<REPO_CODE>-<NNNN>` با لنگر `Evolves-From: HT-*`، تقسیم نسبی مشارکت چندنفره (`share_pct` با مجموع ۱۰۰٪) و ثبت امتیاز `+20%` داوری سرپرست برای PRهای بدون خطا (و `0 XP` برای PRهای دارای خطا در `accountability-log.json`).
- **معماری مسطح ۱-حساب-۱-پروفایل (`contributors/profiles/`):** حذف کامل پوشه `contributors/profiles/unclaimed/`، انتقال تمام پروفایل‌های Unclaimed به مسیر مسطح `contributors/profiles/<login>.md` بدون ادغام هیچ دو حسابی، و ارتقای Auto-Claim در Python و Cloudflare Worker.
- **صفحه اول ۷زبانه و تب هفتم گوگل شیت (`Contributors_Master`):** همگام‌سازی جدول کامل تمامی ۲۶ مشارکت‌کننده در `README.md` و هر ۶ ترجمه `docs/i18n/README.{fa,ar,ru,zh,tr,ja}.md` همراه با انتشار `ledger/contributors-xp.json`، `ledger/contributors-master-sheet.json` و ارتقای `scripts/google-sheets-oneway-discussions-sync.gs`.
