# `MR-GOV-SHEET-HARDENING-INTAKE-01` — Master-Sheet Incident Guardrails (`INC-07..18`) & 5-Bug `BOT-1001` Intake

- **Task-UID:** `MR-GOV-SHEET-HARDENING-INTAKE-01` · **Epic-UID:** `EP-ORG-AUDIT-00` · **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Orchestration Issue:** `WORLD-OF-METARANG/task-hub#244` · **Constitution:** `v2.9.0` (`GOV-RCA-12`, `GOV-AUTONOMY-15`, `GOV-BUGFIRST-16`)

## 1. Architecture & Ledger Deliverables (EN)
- **Incident Guardrails (`6 -> 18`):** Logged `INC-07` through `INC-18` (`LOCK_RELEASED_GUARDRAIL_ACTIVE`) in `ledger/forensic-incident-lessons.json`.
- **5 Master-Sheet Bugs Registered & Scored (Kept `OPEN` for `M05_GOV24B`):**
  1. `MR-BUG-SH-PAGE1-DEDUP-GRID-01` (`#245`, `HIGH/P1`, `L4-architect`, `1400 XP`)
  2. `MR-BUG-SH-ISSUES-35COL-PARITY-01` (`#246`, `HIGH/P1`, `L4-architect`, `1500 XP`)
  3. `MR-BUG-SH-BACKLOG-AUTO-FRESH-01` (`#247`, `HIGH/P1`, `L4-architect`, `1400 XP`)
  4. `MR-BUG-SH-WAVES-SCORE-SNAP-01` (`#248`, `HIGH/P1`, `L4-architect`, `1400 XP`)
  5. `MR-BUG-SH-16TAB-HOVER-UX-01` (`#249`, `MEDIUM/P1`, `L3-advanced`, `950 XP`)
- **`BOT-1001` Blueprints:** Appended 5 `INC-07..18`-hardened RCA blueprints in `ledger/bot1001-rca-blueprints.json` (`total_blueprints: 22`).

## ۲. خلاصه معماری و ثبت درس‌آموخته‌ها (FA)
- ثبت دائمی ۱۲ گاردریل جدید (`INC-07` تا `INC-18`) در `ledger/forensic-incident-lessons.json` و نمایش زنده شاخص `18` در `Dashboard_Summary` و `Forensic_Bugs_Tracker`.
- ثبت، امتیازدهی XP و تولید بلوپرینت ریشه‌یابی `BOT-1001` برای ۵ باگ یکپارچه مسترشیت (`#245..#249`) در وضعیت `OPEN` جهت اجرای موج اصلاح کد در نشست دوم (`M05_GOV24B`).

## 3. Verification
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/ && npm --prefix worker test
```
