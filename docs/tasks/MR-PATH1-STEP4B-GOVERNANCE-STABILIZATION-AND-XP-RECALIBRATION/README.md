# Task Handoff — `MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION` (`task-hub`)

## English Technical Summary

This deliverable completes **Phase 3** of **Path 1 — Step 4B** (`WORLD-OF-METARANG/task-hub#158`):

1. **Multi-Repo Discussion Edit Throttle (`worker/src/staged-publication-queue.js`):**
   - Prevents redundant Discussion GraphQL re-edits and per-sub-PR `DELIVERY:*` media broadcasts when the parent `TASK:<UID>` row is already `PUBLISHED` and `COMPLETED`, coalescing `deliveredRepos` and `prUrls` cleanly in queue metadata.
2. **Option A — Task-UID Capped Multi-Repo XP & Unique Task Counter (`worker/src/xp-notify.js`, `worker/src/index.js`, `scripts/rebuild_ledgers.py`):**
   - Enforces the bounded multi-repo XP formula across both live Worker settlement and retroactive ledger calibration:
     `TotalTaskXP = BaseScore * avg(Q_exec) * gamma_SLA * min(2.0, 1.0 + 0.05 * (N - 1))`
   - Counts live delivered tasks strictly by **unique `Task-UID`** while displaying merged PR volume transparently (`✅ <UniqueTasks> Tasks (<TotalPRs> PRs) · 📜 <HistTasks> HT-*`).
3. **Option B — Evidence-Backed `Hist-KPI` & Clean Identity Headers (`scripts/rebuild_ledgers.py`, `schema/master-sheet-contract.json`, `scripts/sheets_compiler/extended_tabs.py`):**
   - Replaces misleading `KPI: 0.0/100` across all 26 contributor cards, profiles, localized READMEs, `LEADERBOARD.md`, and `Contributors_Master` (`19` columns) with `AI-KPI: XX.X/100` (when live AI-evaluated tasks exist) or deterministic `Hist-KPI: XX.X/100` derived from verified `HT-*` PR discipline, architectural tier depth, defect-free supervisor reviews, and code-health incident history.
   - Replaces repeated `@handle` unclaimed badges with `🆔 Roster Verified · Pending Claim` (matched in `schema/citizen-roster.json`) or `🆔 Open-Source Contributor`, keeping all unclaimed profile filenames under `contributors/profiles/` untouched.
4. **Canonical Caller Hardening (`v2.5.0`):**
   - Removes `labeled` from `on.pull_request.types` in both `.github/workflows/metarang-core.yml` and `ZERO_TOUCH_CALLER_YML` (`worker/src/index.js`) while preserving `concurrency` cancellation to stop bot taxonomy label run storms.

---

<div dir="rtl">

## خلاصه فنی فارسی

این تحویل فاز ۳ از گام **Path 1 — Step 4B** (`WORLD-OF-METARANG/task-hub#158`) را در مخزن مرکزی `task-hub` تکمیل می‌کند:

1. **مهار ویرایش‌های تکراری دیسکاشن‌های چندمخزنی:** از ویرایش مجدد و صف‌بندی تکراری کارت رسانه برای هر ساب-PR پس از `COMPLETED` شدن تسک والد جلوگیری کرده و فهرست `deliveredRepos` را به‌صورت تمیز تجمیع می‌کند.
2. **گزینه A — سقف عادلانه XP چندمخزنی و شمارنده تسک یکتا (`Task-UID`):** فرمول سقف چندمخزنی (`min(2.0, 1.0 + 0.05 * (N - 1))`) در تسویه زنده ورکر و بازکالیبراسیون دفترکل اعمال شد و نمایش تسک‌ها به تفکیک تسک یکتا و تعداد PR انجام می‌شود.
3. **گزینه B — شاخص کیفیت تاریخی (`Hist-KPI`) و هدر هویتی تمیز:** عبارت گمراه‌کننده `KPI: 0.0/100` در تمام ۲۶ کارت، پروفایل، READMEهای ۷زبانه و تب `Contributors_Master` حذف و با `AI-KPI` یا `Hist-KPI` مبتنی بر شواهد جایگزین شد؛ تکرار سه‌باره `@handle` حذف و برچسب `🆔 Roster Verified · Pending Claim` / `🆔 Open-Source Contributor` بدون تغییر نام فایل پروفایل‌ها اعمال گردید.
4. **مقاوم‌سازی ورک‌فلو (`v2.5.0`):** حذف تریگر `labeled` برای توقف طوفان اجراهای موازی بات و حفظ `concurrency`.

</div>

## Local Verification Commands

```bash
npm --prefix worker test
python3 -B -m pytest -v tests/
python3 -B scripts/compile_sheets_manifest.py --check --org-root /home/antigravity/WORLD-OF-METARANG
```
