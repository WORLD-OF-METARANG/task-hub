# `.metarang/tasks/MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01` — مستندات ماژول مهندسی متارنگ | MetaRang Module Documentation

<!-- METARANG-TASK:MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01:START -->
## 📦 مشخصات معماری و اجرایی تسک `MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01` | Task Module Specification

- **عنوان تسک / Title:** [MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01] Resolve AUTO-052 setup-test-db composite action conflict in core-microservices#271 under GOV-DATA-14 arbitration (WAVE-01) | رفع تداخل اکشن ترکیبی AUTO-052 (setup-test-db) در core-microservices#271 تحت داوری GOV-DATA-14 (WAVE-01) | رزومه بین الملل متن باز
- **ایشوی مرجع در مرکز فرماندهی / Master Hub Issue:** [WORLD-OF-METARANG/task-hub#324](https://github.com/WORLD-OF-METARANG/task-hub/issues/324)
- **مخزن فعلی / Current Repository:** `WORLD-OF-METARANG/task-hub`
- **مخازن همکار در این تسک / Participating Repositories:** `core-microservices`, `ci-actions`, `task-hub`
- **مسیر ماژول / Target Directory:** `.metarang/tasks/MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01/`
- **علت معماری ایجاد این دایرکتوری / Architectural Rationale:**  
  ثبت شناسنامه معماری و مستندات اجرایی تسک در فضای استاندارد متارنگ بدون تداخل با درخت کدهای موجود مخزن.

### الزامات قطعی و معیارهای پذیرش (`Mandatory Spec`)
<!-- METARANG-HUB-META {"task_uid": "MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01", "epic_uid": "EP-ORG-AUDIT-00", "target_repo": "core-microservices", "shared_repos": "ci-actions, task-hub", "science_branch": "backend-distributed", "science_code": "SCI-01", "domain": "golang", "tier": "L3-advanced", "base_score": 850, "b_level": 500, "w_tech": 0.3, "w_platform": 0.2, "w_cross": 0.2, "citizen_id": "HM-2000001", "assignee": "hosseinqadiri", "template_version": "v2.3.0", "sla_due": "", "source": "github-issue"} -->

### شناسه یکتای تسک (Task UID) [Mandatory]

MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01

### شناسه اپیک مادر (Epic UID) [Mandatory]

EP-ORG-AUDIT-00

### مخزن مقصد (Target Repository) [Mandatory]

core-microservices

### شاخه علمی و سطح اجرایی (Science Branch & Tier) [Mandatory]

- **Scienc

### چک‌لیست مراحل اجرا و ارزیابی (`review:stage`)
- [ ] **Stage 1:** پیاده‌سازی اسکلت ماژول و اتصال به تایپ‌ها/قراردادهای استاندارد (`shared-contracts` / `shared-sdk`)
- [ ] **Stage 2:** تکمیل منطق اصلی، پوشش تست‌های خودکار و درخواست داوری میانی با برچسب `review:stage`
- [ ] **Stage 3:** پاس شدن ۱۰۰٪ گیت‌های امنیتی `ci-actions@v2` و تایید نهایی **Gemini 3.8 AI Spec Hard Gate**
<!-- METARANG-TASK:MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01:END -->
