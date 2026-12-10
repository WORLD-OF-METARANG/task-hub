# E2E Governance & Scoring Verification (E2E-TEST-01)

این فایل صرفاً جهت آزمون سرتاسری (End-to-End) چرخه حاکمیتی و امتیازدهی خودکار سازمان `WORLD-OF-METARANG` ایجاد شده و پس از اتمام آزمون پاک‌سازی می‌شود.

## گیت‌های حاکمیتی فعال
1. **`governance-gate`:** اعتبارسنجی Conventional Commits، شناسه شهروندی (`Citizen-ID`)، تعهدنامه‌های حقوقی `DCO Sign-Off` و `License Agreement` و اتصال بین‌مخزنی تسک.
2. **`ci-summary-gate`:** اجرای تست‌های خودکار پشته فنی مخزن.
3. **`gemini-spec-hard-gate`:** ارزیابی تطابق کد با الزامات قطعی (`mandatory_spec`) تسک `E2E-TEST-01` و تولید خروجی JSON شاخص‌های KPI (`quality_score_0_100` و `kpi_docs_0_100`).
