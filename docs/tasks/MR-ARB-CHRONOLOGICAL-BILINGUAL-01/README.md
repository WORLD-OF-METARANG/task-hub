# MR-ARB-CHRONOLOGICAL-BILINGUAL-01 — Chronological Append-Only Bilingual Arbitration Boxes

## فارسی — خلاصه معماری و دستاوردها
- **شناسه تسک:** `MR-ARB-CHRONOLOGICAL-BILINGUAL-01` (`WORLD-OF-METARANG/task-hub#129`)
- **متخصص مسئول:** `@hosseinqadiri` (`HM-2000001`)
- **قواعد غیرقابل نقض:**
  1. **حفظ مدل چندرباته و تایم‌لاین زمانیِ الحاقی (Append-Only · NO PATCH):** هر ربات (`world-of-metarang-governance-app[bot]`، `github-actions[bot]`، `ai-spec-gate`) باکس مستقل خود را منتشر می‌کند و هیچ نظر قبلی هرگز به صورت درجا (`PATCH`) ویرایش نمی‌شود.
  2. **گارد تکرار صرفاً روی یک SHA یکسان:** جلوگیری از ارسال تکراری وب‌هوک فقط روی کلید `(repo, pr_number, head_sha, evaluation_kind)` (هم در حافظه ایزوله و هم از طریق اسکن مارکر `METARANG-ARBITRATION-BOX` روی تایم‌لاین PR) اعمال می‌شود؛ هر کامیت جدید (`head_sha` جدید) یک باکس تازه و تاریخ‌دار در انتهای PR الحاق می‌کند.
  3. **باکس استاندارد دوزبانه (فارسی + English) برای تمامی PRها (انسانی و ربات‌ها):** شامل هدر دوزبانه وضعیت کل، SHA کوتاه، زمان UTC، شناسه `Task-UID`، جدول ۵ سطری داوران کنترل‌پلین و بخش **`🛠️ علت دقیق وتو و راهنمای رفع (فارسی + English Remediation Guide)`** هنگام وجود هرگونه رأی `VETO`.

## English — Architecture & Deliverables
- **Task-UID:** `MR-ARB-CHRONOLOGICAL-BILINGUAL-01` (`WORLD-OF-METARANG/task-hub#129`)
- **Modified Runtime Module:** [`worker/src/arbitration-council.js`](../../../worker/src/arbitration-council.js)
- **Added Regression Tests:** [`worker/test/arbitration-chronological-bilingual.test.mjs`](../../../worker/test/arbitration-chronological-bilingual.test.mjs)
- **Verification Commands:**
  ```bash
  npm --prefix worker test
  pytest -v tests/
  ```
