# MR-GOV-BOT1002-PARITY-INTAKE-01 — 41-Repo Statistical Parity Intake, INC-19..23 & BOT-1001 Batch RCA

## Architecture & Ledger Deliverables (EN)
- **Incident Guardrails (`18 -> 23`):** Logged `INC-19`..`INC-23` (`LOCK_RELEASED_GUARDRAIL_ACTIVE`) in `ledger/forensic-incident-lessons.json`.
- **`GOV-BUGFIRST-16` 5-Bug Intake (`OPEN` for `GOV-WAVE-02`):** Registered & XP-scored `#262` (`MR-BUG-SH-GH006-RULESET-BYPASS-01`, `1550 XP`), `#263` (`MR-BUG-SH-XP-DISC-BACKFILL-01`, `1500 XP`), `#264` (`MR-BUG-SH-RCA-EXTERNAL-TRIAGE-01`, `950 XP`), `#265` (`MR-BUG-SH-16TAB-TOP-MONITOR-01`, `1500 XP`), and `#266` (`MR-BUG-SH-BOT1002-INSPECTOR-01`, `1550 XP`) across `forensic-bug-manifest.json`, `forensic-bug-dispatch-state.json`, and `bot1001-rca-blueprints.json`.
- **DAO Vote Tally (`228` Units):** Tallied `@hosseinqadiri` (`HM-2000001`) `👍` on `dao-governance/discussions/19` (`PROMPT-GOV-WAVE-02`, `+76` units) in `ledger/dao_prompt_votes.json` and compiled the 16-tab sheets manifest.

## مستندات معماری و تحویل‌پذیرهای دفترکل (FA)
<div dir="rtl">

- **گاردریل‌های حادثه (`INC-19` تا `INC-23`):** ارتقای قوانین فعال به ۲۳ گاردریل در `ledger/forensic-incident-lessons.json`.
- **ثبت و امتیازدهی ۵ باگ باز (`GOV-BUGFIRST-16`):** ثبت تسک‌های `#262` تا `#266` به‌همراه بلوپرینت‌های ریشه‌یابی `BOT-1001` برای موج `GOV-WAVE-02`.
- **شمارش رأی دائو (`۲۲۸` واحد):** ثبت رأی زنده `@hosseinqadiri` در گفتگوی `#19` مخزن `dao-governance` و کامپایل منیفست ۱۶ تب شیت.

</div>

## Local Verification
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/ && npm --prefix worker test
```
