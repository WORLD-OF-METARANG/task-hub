# MR-INFRA-13-SHEET-LOCK — Sheet-to-Discussion Publish Lock (`HTTP 423`) & Immutable Row-Pinned One-Way Mirror

## English Summary
- **Repository:** `WORLD-OF-METARANG/task-hub`
- **Deliverables:** Locked `/api/media/publish` with `HTTP 423 Locked`, pinned deterministic `sheetRow` coordinates (`Rows 2..27` for live discussions `#03..#31` and `Rows 28+` for queued items) in `ledger/discussions-publication-queue.json`, and provided `scripts/google-sheets-oneway-discussions-sync.gs`.

## خلاصه فارسی
مسدودسازی انتشار معکوس از گوگل شیت به دیسکاشن (`HTTP 423 Locked`)، تثبیت شماره سطرهای جدول `Discussions_Queue` و ارائه همگام‌ساز یک‌طرفه ۱۰ دقیقه‌ای برای تیم تولید محتوا انجام و تست شد.
