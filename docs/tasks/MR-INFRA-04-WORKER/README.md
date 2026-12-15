# [MR-INFRA-04-WORKER] Automated 39-Repo Sub-Issue Fan-Out Engine & BaleRouterRPC Integration
# [MR-INFRA-04-WORKER] موتور توزیع خودکار ساب‌ایشوها از شیت به ۳۹ مخزن و اتصال RPC اعلان‌ها در `task-hub`

## 1. Summary | خلاصه تغییرات
- **EN:** Extracted and hardened the 39-repo fan-out engine (`worker/src/fanout-utils.js` & `worker/src/index.js` v2.4.0) with org-prefix slug normalization, `NONE` filtering, automatic `ALL-39-REPOS` expansion from `schema/repo-registry.json`, duplicate sub-issue idempotency, full `METARANG-HUB-META` preservation, `progress_ratio` (`0/N`) ledger & Sheets synchronization (`apps-script/Code.gs`), Zero-Override `ZERO_TOUCH_CALLER_YML` alignment, and direct `BaleRouterRPC.notifySubIssueFanout` delivery.
- **FA:** ارتقای موتور توزیع ساب‌ایشوها در `worker/src/index.js` (`v2.4.0`) و `worker/src/fanout-utils.js` با نرمال‌سازی اسلاگ مخازن، فیلتر `NONE`، بازگشایی خودکار `ALL-39-REPOS` از روی رجیستری ۳۹ مخزن، جلوگیری از ایجاد ساب‌ایشوی تکراری، تزریق متادیتای کامل `METARANG-HUB-META`، ثبت `progress_ratio` در دفتر کل و گوگل شیت (`Code.gs`) و فراخوانی RPC روتر بله (`notifySubIssueFanout`).

## 2. Verification | اعتبارسنجی
- `node --test worker/tests/fanout.test.mjs` -> 100% PASS.
