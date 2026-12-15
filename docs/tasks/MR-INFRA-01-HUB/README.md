# [MR-INFRA-01-HUB] Task Hub V2.2 Schema, 39-Repo Active Registry & Bi-Directional Sheets Bridge
# [MR-INFRA-01-HUB] استقرار اسکیمای نسخه ۲.۲، رجیستری ۳۹ مخزن فعال و پل ارتباطی دوطرفه گوگل شیت

## 1. Overview | نمای کلی
**EN:** Wave 1 foundational infrastructure task under `EP-INFRA-00`. Upgrades `schema/repo-registry.json` across all 39 active `WORLD-OF-METARANG` repositories, formalizes multi-repository fan-out scoring modes (`ATOMIC_SINGLE_OWNER` 70/30 split and `SPLIT_PER_REPO`) in `schema/scoring-matrix.json`, and adds the authenticated `doPost(e)` reverse webhook handler in `apps-script/Code.gs` for automated GitHub-to-Sheets lifecycle synchronization.

**FA:** تسک بنیادین موج اول از اپیک زیرساخت `EP-INFRA-00`. این بسته فایل `schema/repo-registry.json` را برای هر ۳۹ مخزن فعال سازمان `WORLD-OF-METARANG` به وضعیت `active` ارتقا می‌دهد، قوانین امتیازدهی تسک‌های مشترک چندمخزنی (`ATOMIC_SINGLE_OWNER` با قفل ۷۰/۳۰ و `SPLIT_PER_REPO`) را در `schema/scoring-matrix.json` تثبیت می‌کند و وب‌هوک برگشتی امن `doPost(e)` را به `apps-script/Code.gs` می‌افزاید تا وضعیت‌های واگذاری، تأخیر، پیشرفت مخازن و تکمیل نهایی به‌صورت خودکار به گوگل شیت بازگردند.

## 2. Acceptance Criteria | معیارهای پذیرش قابل‌سنجش
- All 39 repositories in `schema/repo-registry.json` validate with `migration_status: "active"` and explicit `governance_mode`.
- `schema/scoring-matrix.json` defines `fanout_modes` (`SINGLE_REPO`, `ATOMIC_SINGLE_OWNER`, `SPLIT_PER_REPO`) and `webhook_lifecycle_states`.
- `apps-script/Code.gs` enforces the `DRAFT` publication lock and parses authenticated reverse webhook callbacks via `doPost(e)` with automatic dependency cascade unlocking.

## 3. Security Requirements | الزامات امنیتی
- Strict `WORKER_API_KEY` verification on `doPost(e)` before mutating any Google Sheet row.
- Preservation of `DRAFT` hold status even when upstream prerequisites reach `COMPLETED`.
