# MR-GOV-MASTER-SHEET-5BUGS-REMEDIATION — 16-Tab Master Sheet Hardening (`#245..#249`)

## EN — Architectural Summary & Verification
Remediates all 5 scored Master Sheet bugs (`#245..#249`) under Constitution `v2.9.0` and `INC-07..INC-18` with zero `.gs`, workflow, or `worker/src` edits:
- **`#245` (`MR-BUG-SH-PAGE1-DEDUP-GRID-01`):** Deduplicates Row-4 `repositories` on `Dashboard_Summary`, pairs bilingual `ChartSpec.title` + `subtitle` across Charts `1001..1006`, and trims only trailing columns (`Cols I..Z`).
- **`#246` (`MR-BUG-SH-ISSUES-35COL-PARITY-01`):** Unifies 35-column `Issues_Queue` contract, `issues_queue_35col.py` weighted XP formulas, and `EP-ALN-00` upsert reconciliation.
- **`#247` (`MR-BUG-SH-BACKLOG-AUTO-FRESH-01`):** Hydrates indexed hub tasks into `Master_Task_Backlog` (`10` `SHEET_DRAFT_VAULT` buffer slots preserved) and refreshes `Automations_Registry` (`41x8-gate`) & `Core_Algorithms_Registry!L`.
- **`#248` (`MR-BUG-SH-WAVES-SCORE-SNAP-01`):** Calibrates Tier-0 `GOV-WAVE-*` `PRIORITY_SCORE` floats into `[88.00..99.50]`, links `Inquiry_Prompt_Bench!H1` `HOLD_WAVE` to `Remediation_Waves!L`, and wires live Zone-B KPI formula on `Org_Audit_Snapshots!L`.
- **`#249` (`MR-BUG-SH-16TAB-HOVER-UX-01`):** Emits 6-line educational + data-lineage hover `Cell Notes` across Tabs `2..16` + `Q-01..Q-12`, Tab-3 `$H$1` reactivity, and `Template_Schema` `startRowIndex: 1` validations in one `:batchUpdate`.

## FA — خلاصه معماری و راستی‌آزمایی
رفع کامل ۵ باگ امتیازدهی‌شده شیت ۱۶تبی (`#245..#249`) منطبق بر قانون اساسی `v2.9.0` و گاردریل‌های `INC-07..INC-18`: حذف ردیف تکراری صفحه اول و دوزبانه‌سازی عنوان/زیرعنوان نمودارها، یکپارچه‌سازی ۳۵ ستون `Issues_Queue`، آب‌رسانی اسلات‌های `Master_Task_Backlog` و تازه‌سازی `Automations_Registry`، کالیبراسیون امتیاز `[88.00..99.50]` موج‌های حاکمیتی و اتصال گیت `HOLD_WAVE`، و تزریق یادداشت‌های آموزشی ۶خطی در یک فراخوانی واحد `:batchUpdate`.

## Verification
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check --offline
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/ && npm --prefix worker test
```
