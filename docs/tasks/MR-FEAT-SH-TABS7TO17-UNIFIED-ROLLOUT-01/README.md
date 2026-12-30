# MR-FEAT-SH-TABS7TO17-UNIFIED-ROLLOUT-01 — Unified Tabs 7–17 Dynamic Rollout, M09 3-Bug Patch & 41-Repo Harvester

<div dir="rtl"><strong>پویاسازی یکپارچه تب‌های ۷ تا ۱۷، رفع ۳ باگ M09، تکمیل قالب‌های Tab-14 و جمع‌آوری شکست‌های ۴۱ مخزنی در Tab-17</strong></div>

- **Modular Architecture:** `scripts/sheets_compiler/tabs7_to_17_formulas.py` (`98/122 LOC`), zero `.gs` edits, zero added shadow columns (`17` tabs).
- **Verification:** `python3 -B scripts/compile_sheets_manifest.py --check`, `node --test worker/test/sheets-modules-simulator.test.mjs`, and `pytest -v tests/`.
