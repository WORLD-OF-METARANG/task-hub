# Task Handoff: `MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01` (`WORLD-OF-METARANG/task-hub`)

- **Task-UID:** `MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#122`
- **Peer Sub-Issue:** `WORLD-OF-METARANG/github-bale-router#26`

## English Summary
1. **Post-Reset Bale Media Card Retry Recovery (`worker/src/staged-publication-queue.js`):**
   - Decoupled `bale_notified: true | false` from `status: "PUBLISHED"` on publication queue items.
   - If GitHub Discussion creation succeeds during a Bale/KV 429 outage window and Bale dispatch fails, the next 10-minute cron tick automatically retries ONLY the missing Bale media card via `BALE_ROUTER.notifyMediaPackage` without creating a duplicate GitHub Discussion.
2. **Dynamic `N`-Repo Prose & Top-Level Epic Phrasing (`worker/src/staged-publication-queue.js`, `worker/src/media-discussions.js`):**
   - Replaced hardcoded `39-repository`, `40-repository`, `۳۹ مخزن`, and `زیست‌بوم چهل مخزنی` strings with the live active repository count resolved from `schema/repo-registry.json`.
   - Rendered clean top-level Epic phrasing (`Top-level Epic` / `اپیک کلان`) whenever `task_uid === epic_uid`.

## شرح فارسی
- تفکیک وضعیت ارسال کارت رسانه به بله (`bale_notified`) از وضعیت انتشار دیسکاشن (`status: "PUBLISHED"`) جهت بازیابی خودکار کارت‌های ازدست‌رفته پس از ریست سهمیه بدون ساخت دیسکاشن تکراری.
- جایگزینی اعداد ثابت ۳۹ و ۴۰ مخزن در متن‌های تولیدی با شمارش پویا از `schema/repo-registry.json` و اصلاح نگارش اپیک‌های کلان در حالت `task_uid === epic_uid`.

## Local Verification
```bash
npm --prefix worker test
python3 -B -m unittest discover -s tests -p "test_*.py" -v
```
