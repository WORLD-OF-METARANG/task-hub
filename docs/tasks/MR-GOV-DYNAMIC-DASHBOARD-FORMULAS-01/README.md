# `MR-GOV-DYNAMIC-DASHBOARD-FORMULAS-01` — Reactive 15-Tab `Dashboard_Summary` Formula Deck & Live Wave Solver

## 1. Architectural Summary (EN)
- **`scripts/sheets_compiler/dashboard_formulas.py`:** Declarative registry of parenthesis-balanced, `=IFERROR(...)`-wrapped Google Sheets cross-tab formulas binding Page 1 (`Dashboard_Summary`) Zone A & Zone D (`SCI-01..SCI-08`) dynamically to all 15 sibling tabs (`Remediation_Waves`, `Inquiry_Prompt_Bench`, `DAO_Prompt_Votes`, `Discussions_Queue`, `Repo_Registry`, `Issues_Queue`, `Repo_Readmes_Master`, `Org_Audit_Snapshots`, `Contributors_Master`, `Forensic_Bugs_Tracker`, `Historical_Tasks_Catalog`, `Core_Algorithms_Registry`, `Template_Schema`, `Master_Task_Backlog`, `Automations_Registry`).
- **`scripts/sheets_compiler/dashboard_charts.py`:** Hardened `AUD-04` read-only internal formula allowlist in `sanitize_sheet_cell` (blocking `IMPORT*`, `WEBSERVICE`, `HYPERLINK`, `GOOGLEFINANCE`, `CMD`, `DDE`, and `http(s)://`) while preserving all 6 `SHOW_ALL` charts (`1001..1006`) and numeric Tier-2 statistical feeders.
- **`scripts/sheets_compiler/remediation_waves_tab.py`:** Content-addressed `--record-env` open-PR readiness scanner (`HTTPSConnection("api.github.com")`, zero network calls during `--check`) transitioning wave targets deterministically across `AWAITING_PR -> PR_OPEN_CI_RUNNING -> READY_TO_MERGE -> STAGED_ON_STAGING -> MERGED`.

## ۲. خلاصه معماری و تحویل‌دادنی‌ها (FA)
<div dir="rtl">

- **داشبورد واکنشی ۱۵ تب (`dashboard_formulas.py` و `dashboard_charts.py`):** تبدیل مقادیر ایستا در صفحه اول (`Dashboard_Summary`) به فرمول‌های زنده و ایمن `=IFERROR(...)` متصل به هر ۱۵ تب هم‌ردیف، همراه با لیست سفید امنیتی `AUD-04` برای مسدودسازی تزریق فرمول و حفظ کامل ۶ نمودار آماری (`1001..1006`).
- **ردیاب زنده PRهای موج اصلاحی (`remediation_waves_tab.py`):** پایش خودکار PRهای باز در حالت `--record-env` بدون فراخوانی شبکه در `--check` و به‌روزرسانی وضعیت آمادگی ادغام (`AWAITING_PR` تا `READY_TO_MERGE` و `MERGED`).

</div>

## 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check --offline
node --test worker/test/sheets-modules-simulator.test.mjs
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/test_dynamic_dashboard_and_wave_solver.py
```
