# Task Handoff — `MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01` (`WORLD-OF-METARANG/task-hub`)

- **Task-UID:** `MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01`
- **Master Hub Issue:** https://github.com/WORLD-OF-METARANG/task-hub/issues/124
- **Sub-Issues:** `WORLD-OF-METARANG/github-bale-router#28`, `WORLD-OF-METARANG/ci-actions#22`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## English Summary
- Enriched `dispatchMediaCardToBale` in `worker/src/staged-publication-queue.js` with full 3-block rich card metadata (`lifecycle_stage`, `sla_status`, `total_prose_words`, normalized title, sheet row coordinates) so synchronous RPC dispatch matches the authoritative formatter in `github-bale-router` and pairs cleanly with `bale_notified: false` cron retry recovery.
- Added `formatCleanEntityRef` & `sanitizeHashEntityRefs` in `worker/src/staged-publication-queue.js` and updated `worker/src/media-discussions.js` so PR/Issue titles render as `task-hub (PR-123)` / `task-hub (Issue-122)` without ever collapsing into `task-hub123`.
- Eliminated remaining hardcoded `چهل مخزنی` / `۳۹ مخزنی` / `40-repository` / `39-repository` strings in Python prose generators (`scripts/sync_master_sheets_ledgers.py`, `scripts/synthesize_deep_engineering_discussions.py`) using live active counts from `schema/repo-registry.json`.
- Enhanced `arbiter:audit-engine` in `worker/src/arbitration-council.js` to VETO non-docs bugfix PRs (`bug` label, `fix/` branch, or `fix(...)` title) modifying runtime code without adding or updating a regression test file.
- Added comprehensive JS & Python regression tests in `worker/test/media-dedup-and-regression-guard.test.mjs` and `tests/test_mr_media_dedup_and_regression_guard_01.py`.

## خلاصه فارسی
- بدنه ارسالی `dispatchMediaCardToBale` در `worker/src/staged-publication-queue.js` با متادیتای کامل کارت ۳-بلوکی و مرحله چرخه حیات (`OPEN_TASK` / `COMPLETED`) تکمیل شد.
- ارجاع‌های PR و Issue به قالب تمیز `task-hub (PR-123)` و `task-hub (Issue-122)` اصلاح گردید و تمامی عبارات ثابت `چهل مخزنی` و `۳۹ مخزنی` در مولدهای پایتون با شمارش پویا از `schema/repo-registry.json` جایگزین شدند.
- داور `arbiter:audit-engine` در `worker/src/arbitration-council.js` برای الزام تست رگرسیون در PRهای رفع باگ ارتقا یافت و تست‌های واحد کامل JS و Python اضافه گردید.

## Local Verification
```bash
npm --prefix worker test
python3 -B -m unittest discover -s tests -p "test_*.py" -v
```
