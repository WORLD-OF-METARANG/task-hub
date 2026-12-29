# Task Handoff — `MR-FEAT-SH-STAGE1-ALGO18-DYNWAVES-DEDUP`

<div dir="rtl"><strong>مستند تحویل تسک</strong> — ارتقای مرحله ۱ تب ۱۳ (<code>Core_Algorithms_Registry</code>) به ۱۸ ستون زنده (<code>A..R</code>) با <code>FORMULATEXT</code> و پایش کانون بهینه‌سازی <code>🔥 P0_HOTSPOT</code>، پویاسازی فرمولی ستون‌های <code>B</code> و <code>C</code> تب ۲ (<code>Remediation_Waves</code>)، حذف رکوردهای تکراری تب ۱۱ (<code>Forensic_Bugs_Tracker</code>) و ثبت درس‌آموخته‌های <code>INC-28..29</code> / <code>FAIL-016..017</code>.</div>

## Deliverables & Verification
- **Tab 13 (`Core_Algorithms_Registry`, 18 Cols `A..R`):** Synced online with `WORLD-OF-METARANG/core-algorithms` (`87` algorithms: `63 CODE_AST` + `22 SHEET_CELL_FORMULA` + `2 HYBRID_DUAL_LOCKED`), live `=IFERROR(FORMULATEXT(...),"CODE_AST_ONLY")`, `usage_share_pct`, `optimization_focus`, `Row 2` monitor (`A2:R2`), and Page-1 `B2/N2` reflection.
- **Tab 2 (`Remediation_Waves`, Dynamic Cols `B` & `C`):** Live `USER_ENTERED` `MERGE_SEQ` (`COUNTIF`) and 5-tab `PRIORITY_SCORE` (`LET(...)` bounded by `INC-24`).
- **Tab 11 Deduplication & `INC-28..29`:** Primary-key deduplication + trailing range clear in `matrix_merger.py` & `push_master_sheet_gcp.py`, unique-key parity assertion in `bot1002_parity_engine.py`, PR gate harvesting in `failure_harvester.py`, and `FAIL-016..017` logged in Tab 17.
- **Verification:** `node --test worker/test/sheets-modules-simulator.test.mjs` && `npm --prefix worker test` && `PYTHONDONTWRITEBYTECODE=1 pytest -v tests/`
