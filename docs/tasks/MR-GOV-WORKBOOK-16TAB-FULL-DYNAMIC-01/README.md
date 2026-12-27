# `MR-GOV-WORKBOOK-16TAB-FULL-DYNAMIC-01` — 16-Tab Full-Workbook Reactive Google Sheets Formulas

## 1. Architecture (EN)
- **Task-UID / Epic:** `MR-GOV-WORKBOOK-16TAB-FULL-DYNAMIC-01` (`EP-ORG-AUDIT-00`, `WORLD-OF-METARANG/task-hub#225`, `Citizen-ID: HM-2000001`)
- **Zero-Regex `AUD-04` `SEALED_CONSTANT_FROZENSET`:** `scripts/sheets_compiler/workbook_tab_formulas.py`, `dashboard_formulas.py`, `dashboard_feeder_formulas.py`, `dashboard_charts.py`, and `inquiry_prompt_tab.py` construct `2,500+` live Google Sheets formulas across all `13` computable tabs (`Tabs 1..11, 15, 16`) purely from integer row indices and constant sheet/column literals (`0` regex validators), keeping `Tabs 12, 13, 14` as pure raw fact/schema ledgers.
- **`matrix_merger.py` Precedence & `46025` Fix:** Compiler-emitted `=...` formulas take precedence over stale shifted formulas in `preserve_formulas` & `UPSERT_BY_KEY`; `Remediation_Waves!B` enforces `TEXT` `numberFormat` before `RAW` `"1/3"` writes plus `ARRAYFORMULA(IF(ISNUMBER(...),TEXT(...,"m/d"),...))` guards in `Inquiry_Prompt_Bench`.
- **Multi-Wave DAO Tally (`152` Units) & `AUTO-001` Parity:** `DAO_Prompt_Votes` retains both `GOV-WAVE-01` (`#15`, `+76`) and `WAVE-01` (`#13`, `+76`) with live `Col L` formulas; `Automations_Registry!B` derives `status_class` live from `Col L` (`AUTO-001` -> `IMPLEMENTED_NEEDS_FIX`).

## ۲. معماری فنی (FA)
- **پویاسازی کامل ۱۳ تب محاسباتی از ۱۶ تب شیت مادر (`AUD-04` بدون رجکس):** بیش از `2,500` سلول محاسباتی در ۱۳ تب عملیاتی با فرمول‌های زنده Google Sheets مبتنی بر اندیس عددی و `SEALED_CONSTANT_FROZENSET` جایگزین شد (تب‌های ۱۲، ۱۳ و ۱۴ به‌عنوان دفاتر داده خام حفظ شدند).
- **رفع باگ تاریخ `46025`، حفظ آرای چندموجی DAO (`152` واحد) و هم‌ترازی `AUTO-001`:** قالب `TEXT` روی ستون `Remediation_Waves!B`، ارتقای اولویت فرمول کامپایلر در `matrix_merger.py`، حفظ هم‌زمان آرای `GOV-WAVE-01` و `WAVE-01` و فرمول زنده `status_class` در `Automations_Registry` پیاده‌سازی شد.

## 3. Verification Commands
```bash
python3 -B scripts/compile_sheets_manifest.py --offline
python3 -B scripts/compile_sheets_manifest.py --check --offline
node --test worker/test/sheets-modules-simulator.test.mjs
PYTHONDONTWRITEBYTECODE=1 pytest -q tests/test_full_sheet_dynamic_formulas_and_charts.py
```
