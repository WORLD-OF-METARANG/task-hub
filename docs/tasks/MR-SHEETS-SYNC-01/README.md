# MR-SHEETS-SYNC-01 — Validated 6-Tab Google Apps Script Mirror Sync (`DiscussionsMirror.gs` Parity)

## English Summary

This task synchronizes `scripts/google-sheets-oneway-discussions-sync.gs` in `WORLD-OF-METARANG/task-hub` with the live validated `DiscussionsMirror.gs` behavior across all 6 governance master sheet tabs while leaving `worker/**` completely untouched:

1. **Owner-Only Governance Guards & Strict 6-Column Content Lock:**
   - Enforces `getAuthorizedOwnerEmail_()` (`qzparadise.ir@gmail.com`) and `assertGovernanceOwnerOnly_()` across all mutating sync, lock, trigger, and secret-migration functions.
   - Moves `WORKER_API_KEY` into owner-scoped `PropertiesService.getUserProperties()` via `getOwnerPrivateWorkerKey_()` and `migrateWorkerKeyToOwnerUserProperties()`, removing any shared `ScriptProperties` copy.
   - Implements `applyStrictSixColumnContentLock()` locking `Discussions_Queue` (`A:O`, `V`, header row) while keeping ONLY `P2:U` (6 human social syndication URL columns) editable.
   - Implements `installTenMinuteOneWayMirrorTrigger()` scheduling `syncAllMasterTabsOneWay` every 10 minutes.
2. **`Issues_Queue` Normalization, DataValidation Coercion & Formula Preservation:**
   - Strips any `domain:` prefix in `Issues_Queue` column `J` (`domain`) to strictly match the 11 allowed validation values (`ui-ux`, `nextjs`, `react`, `golang`, `laravel`, `unity`, `3d-assets`, `blockchain`, `ai-mcp`, `gis`, `devops`).
   - Formats `target_repo` canonically as `WORLD-OF-METARANG/<slug>`.
   - Coerces values safely against cell `DataValidation` rules and automatically expands legacy 39-repo dropdown lists when adding `audit-engine` (`WORLD-OF-METARANG/audit-engine`).
   - Preserves existing spreadsheet formulas (`getFormulas()`) in both `Issues_Queue` and `Dashboard_Summary`.
3. **Exact Header Alignment Across Governance Tabs:**
   - `Repo_Registry` (11 cols `A..K`): `repo_id, org_name, repo_slug, full_name, domain_category, primary_stack, governance_mode, ci_actions_version, issue_guard_status, status, schema_version`.
   - `Repo_Readmes_Master` (14 cols `A..N`): `repo_id` in col `A` and `repo_slug` in col `B` through `synced_at_utc` in col `N`.
   - `Org_Audit_Snapshots` (12 cols `A..L`): `SNAP-00X`, `audit_version`, `executed_at_utc`, `total_repositories`, `total_layer_checks`, `org_mean_readiness_pct`, `operational_flows_health_pct`, `composite_org_health_pct`, `forensic_dossiers_staged`, `readme_7lang_progress`, `k6_perf_module_status`, and `notes`.

### Exported Entrypoints
- `syncAllMasterTabsOneWay()`
- `syncDiscussionsFromGitHubOneWay()`
- `syncRepoRegistryAndDashboard()`
- `syncIssuesQueueFromGitHub()`
- `syncRepoReadmesMasterFromAudit()`
- `syncOrgAuditSnapshots()`
- `migrateWorkerKeyToOwnerUserProperties()`
- `applyStrictSixColumnContentLock()`
- `installTenMinuteOneWayMirrorTrigger()`

### Local Verification Commands
```bash
node --check scripts/google-sheets-oneway-discussions-sync.gs
python3 -m unittest discover -s tests -v
```

---

## خلاصه فارسی

این تسک فایل `scripts/google-sheets-oneway-discussions-sync.gs` در مخزن `WORLD-OF-METARANG/task-hub` را به‌طور کامل با نسخه عملیاتی و اعتبارسنجی‌شده `DiscussionsMirror.gs` روی هر ۶ تب شیت مرکزی همگام‌سازی می‌کند (بدون هیچ‌گونه تغییر در پوشه `worker/**`):

1. **گاردهای دسترسی مالک و قفل دقیق ۶ ستون رسانه:**
   - اعمال کنترل مالکیت (`getAuthorizedOwnerEmail_()` = `qzparadise.ir@gmail.com` و `assertGovernanceOwnerOnly_()`)، انتقال امن کلید `WORKER_API_KEY` به `UserProperties` خصوصی مالک (`getOwnerPrivateWorkerKey_()` و `migrateWorkerKeyToOwnerUserProperties()`)، قفل‌گذاری کامل تب `Discussions_Queue` با باز گذاشتن صرفاً بازه `P2:U` (`applyStrictSixColumnContentLock`) و نصب تریگر ۱۰ دقیقه‌ای روی `syncAllMasterTabsOneWay` (`installTenMinuteOneWayMirrorTrigger`).
2. **نرمال‌سازی `Issues_Queue`، انطباق `DataValidation` و حفظ فرمول‌ها:**
   - حذف پیشوند `domain:` در ستون `J` برای انطباق دقیق با ۱۱ مقدار مجاز (`ui-ux, nextjs, react, golang, laravel, unity, 3d-assets, blockchain, ai-mcp, gis, devops`)، فرمت‌دهی `target_repo` به صورت `WORLD-OF-METARANG/<slug>`، تطبیق ایمن مقادیر با قوانین `DataValidation` (از جمله توسعه خودکار لیست ۳۹ مخزنی هنگام افزودن `audit-engine`) و حفظ کامل فرمول‌های موجود در `Issues_Queue` و `Dashboard_Summary`.
3. **تراز دقیق ستون‌های تب‌های حاکمیتی:**
   - تراز ۱۱ ستون `Repo_Registry` (`A..K`)، ۱۴ ستون `Repo_Readmes_Master` (`A..N` با `repo_id` در ستون A و `repo_slug` در ستون B) و ۱۲ ستون `Org_Audit_Snapshots` (`A..L` با `SNAP-00X`، `executed_at_utc`، `total_layer_checks`، `org_mean_readiness_pct`، `k6_perf_module_status` و `notes`).
