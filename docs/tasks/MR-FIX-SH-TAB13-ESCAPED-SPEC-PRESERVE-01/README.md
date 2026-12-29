# Task Handoff — `MR-FIX-SH-TAB13-ESCAPED-SPEC-PRESERVE-01`

<div dir="rtl"><strong>مستند تحویل تسک</strong> — حفظ سلول‌های مشخصات فرمولی اسکیپ‌شده با آپوستروف (<code>'=...</code>) در ستون <code>G</code> تب ۱۳ در اجرای متوالی همگام‌ساز و جلوگیری از خطای <code>#VALUE!</code>.</div>

- **Root Cause & Fix:** Prevents `preserve_formulas()` in `scripts/sheets_compiler/matrix_merger.py` from overwriting `"'=..."` literal specification cells when `valueRenderOption=FORMULA` strips the leading apostrophe on readback.
- **Verification:** `PYTHONDONTWRITEBYTECODE=1 pytest -v tests/test_full_sheet_dynamic_formulas_and_charts.py`
