# کارنامه ارزیابی تخصصی — HM-2000007 | MR-NEXT-QA-02B

- **مخزن:** `WORLD-OF-METARANG/web-nextjs`
- **شاخه علمی:** `frontend-engineering`
- **مجری:** @theAwmin (`HM-2000007`)
- **لینک PR ادغام‌شده:** https://github.com/WORLD-OF-METARANG/web-nextjs/pull/227
- **تاریخ مرج:** 2026-12-17T11:37:43Z

## تفکیک ۵ شاخص KPI و امتیاز نهایی
| شاخص KPI | وزن | امتیاز (از ۱۰۰) |
| :--- | :---: | :---: |
| عبور از گیت امنیتی و استاندارد حاکمیتی | 25% | 100 |
| پوشش تست و کیفیت مهندسی (Gemini AI) | 25% | 95 |
| بهره‌وری بازبینی کد (0 دور اصلاح) | 20% | 100 |
| تحویل به‌موقع (SLA) | 15% | 95 |
| مستندسازی و Conventional Commits | 15% | 95 |
| **امتیاز وزنی کل / ضریب Q_exec / امتیاز نهایی** | **100%** | **97.3 / 1.23 / 2337 XP** |

---

<!-- METARANG-AI-REVIEW {"task_uid": "MR-NEXT-QA-02A,MR-NEXT-QA-02B", "citizen_id": "HM-2000007", "passed": true, "quality_score_0_100": 95, "kpi_docs_0_100": 95, "override": true} -->
### 🛡️ مصوبه ممیزی معماری و تفکیک دامنه قرارداد فاز ۲ (`override:architect`)

| شاخص ارزیابی | نتیجه تأییدشده |
| :--- | :---: |
| انطباق تحویل با تعهدات `#231` (`MR-NEXT-QA-02A`) و `#232` (`MR-NEXT-QA-02B`) | **✅ PASS (100% In-Scope Delivered)** |
| امتیاز کیفیت مهندسی (JSON-LD SSOT + Playwright/Axe/Lighthouse CI) | **95 / 100** |
| امتیاز مستندسازی و پوشش تست رجیستری | **95 / 100** |

**مستند قانونی ادغام مدیریتی (Out-of-Scope Pre-Existing Debt Deferral):**
مطابق بندهای ۳ و ۴ توافق مصوب فاز دوم، رفع خطاها و بدهی‌های فنی از پیش موجود در مخزن `web-nextjs` خارج از دامنه تعهدات `#231` و `#232` بوده و به پس از ادغام منتقل شده است:
1. حذف فایل‌های گزارش موقت `npm-audit.json` و `npm-audit-report.json` از ریپو (`ci-assets-json-check`).
2. استثنای Fingerprint کلید عمومی کپچا (`Captcha.tsx` مربوط به کامیت‌های سال ۲۰۲۳) در `.gitleaksignore`.
3. ارتقای پکیج‌های دارای CVE (`next`, `vite`, `semver`) و پاک‌سازی هشدارهای قدیمی ESLint / Semgrep در قالب تسک‌های پس از مرج و فاز ۵ (`#235`).
