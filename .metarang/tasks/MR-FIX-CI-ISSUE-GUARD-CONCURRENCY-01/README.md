# `.metarang/tasks/MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01` — مستندات ماژول مهندسی متارنگ | MetaRang Module Documentation

<!-- METARANG-TASK:MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01:START -->
## 📦 مشخصات معماری و اجرایی تسک `MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01` | Task Module Specification

- **عنوان تسک / Title:** [MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01] Isolate metarang-core.yml concurrency group by github.event.issue.number to prevent Issue Guard burst superseding | ایزوله‌سازی کلید هم‌زمانی metarang-core.yml بر اساس شماره ایشو برای جلوگیری از حذف اجرای Issue Guard در ثبت رگباری | رزومه بین الملل متن باز
- **ایشوی مرجع در مرکز فرماندهی / Master Hub Issue:** [WORLD-OF-METARANG/task-hub#321](https://github.com/WORLD-OF-METARANG/task-hub/issues/321)
- **مخزن فعلی / Current Repository:** `WORLD-OF-METARANG/task-hub`
- **مخازن همکار در این تسک / Participating Repositories:** `ci-actions`, `task-hub`
- **مسیر ماژول / Target Directory:** `.metarang/tasks/MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01/`
- **علت معماری ایجاد این دایرکتوری / Architectural Rationale:**  
  ثبت شناسنامه معماری و مستندات اجرایی تسک در فضای استاندارد متارنگ بدون تداخل با درخت کدهای موجود مخزن.

### الزامات قطعی و معیارهای پذیرش (`Mandatory Spec`)
<!-- METARANG-HUB-META {"task_uid": "MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01", "epic_uid": "EP-INFRA-00", "target_repo": "ci-actions", "shared_repos": "task-hub", "science_branch": "devops-cybersecurity", "science_code": "SCI-07", "domain": "devops", "tier": "L3-advanced", "base_score": 800, "b_level": 500, "w_tech": 0.25, "w_platform": 0.2, "w_cross": 0.15, "citizen_id": "HM-2000001", "assignee": "hosseinqadiri", "template_version": "v2.3.0", "sla_due": "", "source": "github-issue"} -->

### شناسه یکتای تسک (Task UID) [Mandatory]

MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01

### شناسه اپیک مادر (Epic UID) [Mandatory]

EP-INFRA-00

### مخزن مقصد (Target Repository) [Mandatory]

ci-actions

### شاخه علمی و سطح اجرایی (Science Branch & Tier) [Mandatory]

- **Science-Branch:** `SCI-07` (`devops-cyberse

### چک‌لیست مراحل اجرا و ارزیابی (`review:stage`)
- [ ] **Stage 1:** پیاده‌سازی اسکلت ماژول و اتصال به تایپ‌ها/قراردادهای استاندارد (`shared-contracts` / `shared-sdk`)
- [ ] **Stage 2:** تکمیل منطق اصلی، پوشش تست‌های خودکار و درخواست داوری میانی با برچسب `review:stage`
- [ ] **Stage 3:** پاس شدن ۱۰۰٪ گیت‌های امنیتی `ci-actions@v2` و تایید نهایی **Gemini 3.8 AI Spec Hard Gate**
<!-- METARANG-TASK:MR-FIX-CI-ISSUE-GUARD-CONCURRENCY-01:END -->
