# کارنامه ارزیابی تخصصی — HM-2000001 | MR-PATH1-STEP4C-CONTROL-PLANE-CLOSURE-AND-DEPENDABOT-GOVERNANCE

- **مخزن:** `WORLD-OF-METARANG/ci-actions`
- **شاخه علمی:** `devsecops-automation`
- **مجری:** @hosseinqadiri (`HM-2000001`)
- **لینک PR ادغام‌شده:** https://github.com/WORLD-OF-METARANG/ci-actions/pull/45
- **تاریخ مرج:** 2026-12-22T13:36:31Z

## تفکیک ۵ شاخص KPI و امتیاز نهایی
| شاخص KPI | وزن | امتیاز (از ۱۰۰) |
| :--- | :---: | :---: |
| عبور از گیت امنیتی و استاندارد حاکمیتی | 25% | 100 |
| پوشش تست و کیفیت مهندسی (Gemini AI) | 25% | 65 |
| بهره‌وری بازبینی کد (0 دور اصلاح) | 20% | 100 |
| تحویل به‌موقع (SLA) | 15% | 100 |
| مستندسازی و Conventional Commits | 15% | 70 |
| **امتیاز وزنی کل / ضریب Q_exec / امتیاز نهایی** | **100%** | **86.8 / 1.18 / 1770 XP** |

---

<!-- METARANG-AI-REVIEW {"task_uid":"MR-PATH1-STEP4C-CONTROL-PLANE-CLOSURE-AND-DEPENDABOT-GOVERNANCE","citizen_id":"HM-2000001","head_sha":"3555ea9d28795009e0eb2b655ca7cdae87b38cee","passed":false,"quality_score_0_100":65,"kpi_docs_0_100":70,"override":false} -->
### 🤖 گزارش گیت هوشمند انطباق تسک — Gemini AI Spec Gate (⛔ BLOCKED (HARD GATE))

| شاخص ارزیابی | نتیجه |
| :--- | :---: |
| انطباق با فیلدهای الزامی تسک | **⛔ BLOCKED (HARD GATE)** |
| امتیاز کیفیت مهندسی | **65 / 100** |
| امتیاز مستندسازی و خوانایی | **70 / 100** |

**تحلیل تخصصی (قابل ثبت در کارنامه مجری):**
این درخواست ادغام (PR) اصلاحات ارزشمندی را روی reusable-ai-spec-gate.yml برای تفکیک مخازن در وظایف چندمخزنی (MULTI_REPO) و همچنین مستثنی کردن کتابخانه‌های Foundry در اسکن SAST اعمال کرده است؛ با این حال، بخش عمده‌ای از الزامات حیاتی بسته کنترل‌پین (مانند اصلاح Ledger در task-hub، سیاست‌های حکمرانی Dependabot، ادغام طوفان اعلان‌ها در bale-router و انتشار سراسری metarang-core.yml v2.5+) در این تفاوت کد (Diff) دیده نمی‌شود و نیازمند تکمیل است.

**موارد الزامی پوشش‌داده‌نشده:**
- ❌ Task-hub rebuild ledger unstaged diff fix and git pull --rebase GH006 fallback implementation missing from PR diff.
- ❌ Worker script redundant +0 XP ledger write suppression in MULTI_REPO tasks missing.
- ❌ Dependabot[bot] governance policy in reusable-pr-governance.yml and arbitration council missing.
- ❌ GitHub Bale router bot-branch storm coalescing rules missing.
- ❌ 41-repo metarang-core.yml v2.5+ caller rollout and contracts-sovereign-assets dependabot cleanup missing.