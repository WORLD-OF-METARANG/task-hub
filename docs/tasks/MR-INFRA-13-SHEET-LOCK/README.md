# MR-INFRA-13-SHEET-LOCK — HTTP 423 Sheet-to-Discussion Lock & One-Way Sheet Mirror

## Fulfilled Mandatory Deliverables & Acceptance Criteria
1. **HTTP 423 Gate on `/api/media/publish` (`worker/src/media-discussions.js`):**
   - `handleExternalMediaPublish` checks `String(env?.ALLOW_SHEET_TO_DISCUSSION_PUBLISH || "false").toLowerCase() !== "true"` and immediately returns `HTTP 423 Locked` (`error: "SHEET_TO_DISCUSSION_PUBLISH_LOCKED"`), preventing any Google Sheet script from publishing to GitHub Discussions unless explicitly re-enabled via environment configuration.
   - Covered by unit test `handleExternalMediaPublish blocks Sheet-to-Discussion publishing with HTTP 423 Locked by default` in `worker/tests/fanout.test.mjs`.
2. **Synced Discussion Numbers/URLs & One-Way 10-Minute Sheet Mirror (`scripts/google-sheets-oneway-discussions-sync.gs`):**
   - Synced live `discussionNumber`, `discussionUrl`, and `sheetRow` in `ledger/discussions-publication-queue.json`.
   - Delivered `scripts/google-sheets-oneway-discussions-sync.gs` pulling full EN/FA prose (>570w), specialist XP, SLA status, and links every 10 minutes into `Discussions_Queue` (`A:O`, `T`) while preserving social media syndication columns (`P:S`).

## خلاصه فارسی
مسدودسازی کامل انتشار از گوگل شیت به دیسکاشن با کد `HTTP 423 Locked` در `/api/media/publish` (همراه با تست واحد)، ثبت لینک تمام دیسکاشن‌های منتشرشده در `ledger/discussions-publication-queue.json` و ارائه اسکریپت همگام‌ساز یک‌طرفه ۱۰ دقیقه‌ای `scripts/google-sheets-oneway-discussions-sync.gs` با حفظ ستون‌های `P:S` تکمیل شد.
