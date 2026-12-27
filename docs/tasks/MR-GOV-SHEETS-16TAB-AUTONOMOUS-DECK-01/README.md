# Task Deliverable — `MR-GOV-SHEETS-16TAB-AUTONOMOUS-DECK-01`

## 1. Bilingual Technical Architecture (EN / FA)
- **EN:** Unifies all **16 live tabs** of the Master Google Sheet under `METARANG-MASTER-SHEET-16TAB-CONTRACT` (`schema/master-sheet-contract.json` `v1.4.0`) with zero tab deletions, onboarding `Template_Schema`, `Master_Task_Backlog`, and `Automations_Registry` (`AUTO-001..AUTO-085`). Rebuilds Page 1 (`Dashboard_Summary`) in a Clean Light Minimal Navy-Teal executive theme (`dashboard_theme.py`) with `"hiddenDimensionStrategy": "SHOW_ALL"` on Charts `1001..1006`, non-overlapping `1,540px` `A..H` column grid, `44px` Zone C canvas rows, and zero `aux_1..aux_5` headers. Eliminates cross-tab data/header defects (`1,676` historical authors & anchors, `390` stale `39/40` cells, `20` trailing-dot numbers, 35-col `Issues_Queue`, `SNAP-004`, AST `#Lstart-Lend` permalinks, `GAS-ERR-ED0194E6` epoch cutoff, and `236.9586` progressive burn parity) and adds zero-prompt Auto-RCA + `BOT-1001` preflight descriptors (`auto_rca_preflight.py`).
- **FA:** یکپارچه‌سازی کامل **۱۶ تب زنده** گوگل‌شیت مرکزی تحت قرارداد `METARANG-MASTER-SHEET-16TAB-CONTRACT` (`v1.4.0`) بدون حذف هیچ تبی (افزودن `Template_Schema`، `Master_Task_Backlog` و `Automations_Registry` شامل `AUTO-001..AUTO-085`). بازطراحی صفحه اول (`Dashboard_Summary`) با تم روشن مینیمال سرمه‌ای-فیروزه‌ای (`dashboard_theme.py`)، استراتژی `"SHOW_ALL"` روی هر ۶ نمودار زنده، شبکه ستونی بدون هم‌پوشانی `1,540px` و ارتفاع ردیف `44px` بوم نمودارها. رفع کامل خطاهای داده‌ای و هدرها (نویسندگان و لنگرهای `1,676` تسک تاریخی، `390` سلول قدیمی `39/40`، یکپارچه‌سازی ۳۵ ستونی `Issues_Queue`، ثبت `SNAP-004`، لینک‌های AST، فیلتر زمانی Cloud Logging و برابری سوخت رای `236.9586`) همراه با تحلیلگر پیش‌پرواز خودکار Auto-RCA و شناسه‌های دیسپچ `BOT-1001`.

## 2. Exported Schemas & Micro-Modules
- `schema/master-sheet-contract.json` (`v1.4.0`, `16` governed tabs)
- `scripts/sheets_compiler/dashboard_theme.py` (`<= 125 LOC`)
- `scripts/sheets_compiler/operational_tabs.py` (`<= 128 LOC`)
- `scripts/sheets_compiler/auto_rca_preflight.py` (`<= 120 LOC`)
- `ledger/master-task-backlog.json` & `ledger/automations-registry.json`

## 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check --offline
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q tests/
node --test worker/test/sheets-modules-simulator.test.mjs
npm --prefix worker test
```
