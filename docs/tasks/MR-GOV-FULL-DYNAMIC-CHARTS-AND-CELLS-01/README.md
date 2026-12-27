# `MR-GOV-FULL-DYNAMIC-CHARTS-AND-CELLS-01` — Full Dynamic 6-Chart Feeders & Reactive `Inquiry_Prompt_Bench`

## 1. Architecture (EN)
- **Task-UID / Epic:** `MR-GOV-FULL-DYNAMIC-CHARTS-AND-CELLS-01` (`EP-ORG-AUDIT-00`, `WORLD-OF-METARANG/task-hub#223`)
- **Zero-Regex `AUD-04` Sealed Allowlist:** `scripts/sheets_compiler/dashboard_feeder_formulas.py`, `dashboard_formulas.py`, `dashboard_charts.py`, and `inquiry_prompt_tab.py` construct `403` `Dashboard_Summary` and `24` `Inquiry_Prompt_Bench` Google Sheets formulas purely from integer row indices and constant sheet/column literals, registering every emitted formula in `_SEALED_FORMULAS: frozenset[str]` (`O(1)` membership in `sanitize_sheet_cell`, zero regex).
- **Dynamic 6-Chart Feeders (`1001..1006`) & Zones A/B/D:** All numeric cells across `FEEDER_BETA_POSTERIORS`, `FEEDER_MARKOV_LIFECYCLE`, `FEEDER_DAG_CASCADE`, `FEEDER_BURNDOWN_FAN`, `FEEDER_SHANNON_ENTROPY`, and `FEEDER_ZSCORE_CONTROL`, plus Zone A computable values/notes (`COUNTUNIQUE`/`COUNTUNIQUEIFS`), Zone B KPI columns (`B,D,E,F,G`), and Zone D `SCI-01..08` columns (`C..H`) recalculate live in Google Sheets with `hiddenDimensionStrategy: "SHOW_ALL"`.
- **Reactive `Inquiry_Prompt_Bench` (`B1`):** `Col F` (`F4:F15`) and the 24h DAO Tally Card (`A21:H22`) recalculate live against `Remediation_Waves` and `DAO_Prompt_Votes` via `USER_ENTERED` `values:batchUpdate`.

## ۲. معماری فنی (FA)
- **حذف کامل سلول‌های محاسباتی ایستا (`AUD-04` بدون رجکس):** تمامی `403` فرمول `Dashboard_Summary` (شامل ۶ جدول تغذیه‌کننده نمودارهای `1001..1006` و نواحی A/B/D) و `24` فرمول `Inquiry_Prompt_Bench` (`F4:F15` و کارت رأی‌گیری ۲۴ساعته DAO حساس به `B1`) به‌صورت قطعی از اندیس‌های عددی ساخته شده و صرفاً با عضویت `O(1)` در `_SEALED_FORMULAS` اعتبارسنجی می‌شوند.

## 3. Verification Commands
```bash
python3 -B scripts/compile_sheets_manifest.py --offline
python3 -B scripts/compile_sheets_manifest.py --check --offline
node --test worker/test/sheets-modules-simulator.test.mjs
PYTHONDONTWRITEBYTECODE=1 pytest -q tests/test_full_sheet_dynamic_formulas_and_charts.py
```
