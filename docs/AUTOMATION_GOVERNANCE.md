# 🛡️ سند زنده حاکمیت تمام‌اتوماسیون WORLD-OF-METARANG (`v2.1.0`)

این سند نقشه کامل جریان خودکار مدیریت مخازن، گیت‌های مسدودکننده (Hard Gates)، دسترسی‌های GitHub App و چرخه صدور رزومه بین‌المللی متن‌باز است.

## ۱. گیت‌های مسدودکننده مرج (Hard Gates روی برنچ `main`)
1. **گیت حاکمیت PR (`reusable-pr-governance.yml`):** عنوان Conventional Commits، شناسه معتبر `Citizen-ID: HM-xxxxxxx` و تیک DCO/License.
2. **گیت تست ۱۰۰٪ استک (`reusable-auto-ci.yml`):** تشخیص خودکار و اجرای کامل تست‌های Node/Next/React، Go (`-race`)، Laravel/PHP، Foundry/Solidity، Python و اعتبارسنجی JSON/GeoJSON.
3. **گیت انطباق هوشمند (`reusable-ai-spec-gate.yml`):** ارزیابی تطابق Diff کد با تمامی فیلدهای **الزامی (`mandatory`)** ایشو توسط Gemini 2.5 Flash (توقف مرج در صورت نقص + ثبت گزارش تخصصی).
4. **تأیید انسانی:** حداقل **۱ تأیید (Approving Review)** از تیم مالک مخزن + ادغام انحصاری به‌صورت **Squash & Merge**.

## ۲. چرخه بدون دخالت انسانی (Zero-Touch Lifecycle)
- **ساخت یا انتقال مخزن جدید:** ربات `WORLD-OF-METARANG Governance App` در کمتر از ۱۰ ثانیه فایل `metarang-core.yml` را تزریق کرده و تنظیمات `Squash`، `Auto-Merge` و قفل `main` را فعال می‌کند.
- **به‌روزرسانی تمپلیت از گوگل شیت:** Worker نسخه قبلی را در `schema/templates-archive/` بایگانی می‌کند، `Conflict Guard` را اجرا می‌کند و یک PR دارای `automation:auto-merge` باز می‌کند تا پس از پاس شدن Dry-Run CI خودکار روی `main` ادغام شود.
- **بخش کارنامه و رزومه:** پس از مرج PR، Worker ضریب `Q_exec` را از ۵ شاخص KPI محاسبه کرده، کارنامه AI را در `contributors/evaluations/<HM-ID>/<TASK_UID>.md` ذخیره و رزومه فرد را بازسازی می‌کند.
