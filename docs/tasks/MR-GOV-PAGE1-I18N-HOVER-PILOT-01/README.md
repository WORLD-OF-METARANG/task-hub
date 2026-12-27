# MR-GOV-PAGE1-I18N-HOVER-PILOT-01 — Isolated Page-1 (`Dashboard_Summary`) Sticky `🇮🇷 IR / 🌐 EN` Language Capsule & Hover `Cell Notes` Pilot

## 1. Architecture & Non-Interference Summary (EN)
- **Scope Isolation:** Exclusively upgrades Page 1 (`Dashboard_Summary`) with zero mutations to Tabs `2..16`, `.github/workflows/*.yml`, `worker/**`, `scripts/sheets-modules/*.gs`, `schema/master-sheet-contract.json`, or `scripts/compile_sheets_manifest.py`.
- **Sticky `H1` Language Capsule & Single-Cell Unlock:** Adds `["🇮🇷 IR", "🌐 EN"]` `ONE_OF_LIST` validation on frozen `Dashboard_Summary!H1` (`🌐 UI_LANG / زبان` in `G1`), preserves live `H1` selection across GCP syncs in `compute_tab_matrix`, and unlocks only `[0..1, 7..8)` via idempotent `updateProtectedRange` (`unprotectedRanges`).
- **Sealed Bilingual Formulas (`AUD-04`):** Wraps Zone A `Col C` notes, Zone B `Col H` notes, Zone D `Col B` science branch titles, and section banner subtitles in balanced `=IF($H$1="🇮🇷 IR", <fa_expr>, <en_expr>)` formulas registered in `SEALED_FORMULAS` (zero regex validators, preserving all live cross-tab formulas and `Charts 1001..1006` numeric `FEEDER_*` series).
- **6-Line Educational & Data-Lineage Hover Notes:** Clears `A1:H145` notes (`fields: "note"`) and attaches coordinate-mapped 6-line hover notes (`📘`, `💡`, `🧪`, `🔹×3`) without touching `userEnteredValue` or `userEnteredFormat`.

## ۲. خلاصه معماری و عدم تداخل (FA)
- **ایزولاسیون کامل صفحه ۱:** پیاده‌سازی کپسول چسبان تغییر زبان (`🇮🇷 IR` / `🌐 EN`) در سلول منجمد `Dashboard_Summary!H1` و یادداشت‌های آموزشی ۶ خطی هاور (`fields: "note"`) منحصراً در صفحه اول بدون هیچ تغییری در تب‌های ۲ تا ۱۶، ورکر، گردش‌کارها یا ماژول‌های Apps Script.
- **فرمول‌های دوزبانه مهروموم‌شده و قفل تک‌سلولی:** حفظ کامل کلیدهای ماشینی ستون `A`، فرمول‌های عددی ستون `B` و سری‌های عددی نمودارهای `1001..1006` (`SHOW_ALL`)، همراه با بازگشایی انحصاری سلول `H1` در `unprotectedRanges` و قفل ۷ شرط سلامت در `tests/test_page1_i18n_and_hover_notes_lock.py`.

## 3. Local Verification Commands
```bash
python3 -B scripts/compile_sheets_manifest.py --check --offline
python3 -B scripts/push_master_sheet_gcp.py --dry-run
node --test worker/test/sheets-modules-simulator.test.mjs
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/test_page1_i18n_and_hover_notes_lock.py
```
