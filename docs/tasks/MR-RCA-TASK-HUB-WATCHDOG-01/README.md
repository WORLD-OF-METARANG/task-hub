# Task Deliverable Handoff — `MR-RCA-TASK-HUB-WATCHDOG-01`

- **Task-UID:** `MR-RCA-TASK-HUB-WATCHDOG-01`
- **Hub Issue:** `WORLD-OF-METARANG/task-hub#204`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Governance Law:** `GOV-BUGFIRST-16` · `GOV-RCA-12` (`AUD-04`) · `AE-MOD-01`

## 1. Root Cause & Architecture Summary (English)
1. **`sync-master-google-sheet.yml` (`51920704733`, `51921055813`):** Step 6 synced all `10/10` Google Sheets tabs cleanly (`ok: true`), while Step 7 hit repeated JSON rebase conflicts on `ledger/sheets/{dashboard_summary,discussions_queue,manifest}.json` when concurrent `main` commits landed during the Sheets API window. Fixed via workflow-root `permissions: {}`, `task-hub-master-google-sheet-sync` non-canceling concurrency, `git fetch origin main && git rebase origin/main` with conflict-free manifest rebuild on `origin/main`, idempotent `--force-with-lease` fallback PR reuse (`chore/auto-sync-master-google-sheet`), bounded HTTP `429`/`5xx` exponential backoff in `sheets_compiler/gcp_auth.py`, and fail-closed non-zero exit status in `push_master_sheet_gcp.py`.
2. **`rca-comment-to-milestone.yml` (`51891929294`):** Hardened with workflow-root `permissions: {}`, job-scoped permissions, `task-hub-rca-milestone-triage` non-canceling concurrency, bounded `git fetch origin main && git rebase origin/main` conflict-free ledger persistence, idempotent `--force-with-lease` fallback PR reuse (`chore/auto-rca-triage-ledger`), and bounded HTTP `429`/`5xx` backoff in `rca_engine/github_client.py`.
3. **`worker/package-lock.json` Security:** Upgraded `wrangler` from `^3.109.0` to `^4.177.0`, eliminating all `8` (`1` moderate, `7` high) transitive advisories prior to `ci-actions@v2` cutover.

## ۲. خلاصه ریشه‌یابی و معماری اصلاحات (فارسی)
۱. **رفع خطای کانفلیکت گیت در `sync-master-google-sheet.yml`:** در اجراهای `51920704733` و `51921055813` همگام‌سازی هر ۱۰ تب گوگل‌شیت با موفقیت کامل (`10/10 SYNCED`) انجام می‌شد، اما گام هفتم هنگام `git pull --rebase` روی فایل‌های تولیدی `ledger/sheets/*.json` دچار تعارض ادغام می‌شد. با اعمال `permissions: {}` در ریشه، صف غیرلغوشونده `task-hub-master-google-sheet-sync`، بازتولید بدون تعارض مانیفست روی `origin/main`، پوش ایمن `--force-with-lease` و بازگشت خطای Fail-Closed در `push_master_sheet_gcp.py` به همراه Backoff نمایی روی خطاهای `429`/`5xx` پایدارسازی شد.
۲. **سخت‌سازی `rca-comment-to-milestone.yml` و قفل امنیتی `worker`:** اعمال دسترسی کمینه در سطح Job، گروه هم‌زمانی `task-hub-rca-milestone-triage`، حلقه Rebase امن پیش از PR جایگزین و ارتقای `wrangler` به نسخه `^4.177.0` جهت صفر کردن تمامی ۸ هشدار امنیتی `npm audit`.

## 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q tests/
npm audit --package-lock-only --prefix worker --audit-level=moderate
npm --prefix worker ci && npm --prefix worker test
```
