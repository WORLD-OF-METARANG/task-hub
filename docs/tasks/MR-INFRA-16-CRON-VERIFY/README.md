# MR-INFRA-16-CRON-VERIFY — >1MB Git Blob Queue Loader, 26-Row Sheet Alignment & 10-Min Cron Fix

## Fulfilled Mandatory Deliverables & Acceptance Criteria
1. **Aligned 26 Live Discussions (`#03`..`#31`) to Sheet Rows `2..27` (`ledger/discussions-publication-queue.json`):**
   - Placed all 26 live discussions at `sheetRow` `2..27` (`#31` = Row `27`) and staged the next queued discussion (`#32`) at Row `28`.
2. **Resolved GitHub >1MB `/contents/` API Truncation & Missing `ghFetch` Helper (`worker/src/index.js` & `worker/src/staged-publication-queue.js`):**
   - Upgraded `getRepoFile` to fetch via `/git/blobs/${data.sha}` whenever `data.content` is omitted (`encoding: "none"`, file > 1 MB), optimized `utf8ToBase64` with 32KB chunking, added `ghFetch` to `MEDIA_HELPERS`, and verified end-to-end tick execution in `worker/tests/fanout.test.mjs`.

## خلاصه فارسی
هم‌ترازسازی کامل ۲۶ دیسکاشن زنده با سطرهای ۲ تا ۲۷ شیت مرکزی و رفع محدودیت ۱ مگابایتی API گیت‌هاب از طریق Git Blob API به همراه افزودن `ghFetch` به `MEDIA_HELPERS` تکمیل و تست شد.
