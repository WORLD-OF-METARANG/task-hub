# MR-KV-SHIELD-01 — Zero-KV Routine Webhook & Cron Idle Shield (`task-hub/worker`)

## English Summary
- **Webhook Zero-KV Short-Circuit (`worker/src/index.js`):** Routine non-merging GitHub webhooks (`check_run`, `check_suite`, `workflow_job`, `status`, unmerged `push`, non-success `workflow_run`, etc.) are short-circuited in isolate memory using a bounded `globalThis.__METARANG_TASK_HUB_STATE` ring buffer (256 entries), guaranteeing `0` KV writes/lists, `0` GitHub API reads, and `0` downstream `BALE_ROUTER` calls.
- **Media Event Guard:** `handleMediaWebhookEvent` is only invoked for media-relevant webhook event types (`star`, `discussion`, `discussion_comment`, `release`, `issues`), preventing 4 redundant GitHub API reads per ignored webhook.
- **Cron Idle Digest & ETag Cache (`worker/src/staged-publication-queue.js`, `worker/src/media-discussions.js`):** `processNextQueuedDiscussionTick` checks `If-None-Match` ETag / blob SHA against isolate memory (`__METARANG_QUEUE_CRON_CACHE`) and short-circuits idle ticks cleanly. `runMediaCronTick` compares the snapshot digest before calling `updateDiscussion`, eliminating 96 daily spurious `discussion.edited` webhook deliveries.

## خلاصه فارسی
- **کوتاه‌سازی وب‌هوک‌های روتین در حافظه Isolate:** رویدادهای غیرمرج مانند `check_run`، `status`، `push` و `workflow_run` ناموفق بدون هیچ‌گونه نوشتن یا خواندن KV و بدون فراخوانی API گیت‌هاب یا روتر بله، در حلقه حافظه `globalThis` مهار می‌شوند.
- **کش وضعیت بیکاری کران ۱۰ دقیقه‌ای:** تابع `processNextQueuedDiscussionTick` با ETag/SHA وضعیت خالی‌بودن صف را کش می‌کند و `runMediaCronTick` پیش از ویرایش دیسکاشن‌های زنده، تغییر هش اسنپ‌شات را بررسی می‌کند تا از ارسال ۹۶ وب‌هوک تکراری روزانه جلوگیری شود.

## Local Verification
```bash
npm --prefix worker test
```
