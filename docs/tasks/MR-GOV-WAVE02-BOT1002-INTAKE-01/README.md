# `MR-GOV-WAVE02-BOT1002-INTAKE-01` — Dedicated `BOT-1002` Identity, Charters & `GOV-WAVE-02` RCA Intake

## 1. English Architecture & Deliverables (`Constitution v2.9.0`)
- **Dedicated `world-of-metarang-bot-1002[bot]` Wiring:** Updated `schema/bots/BOT-1002.json` (`app_id: 6447771`, `installation_id: 198939110`, `supervisor_repo: WORLD-OF-METARANG/audit-engine`, `arbiter_rule_id: AE-SHEET-PARITY-05`), aligned `BOT-1001.json` & `GOV-APP-CORE.json` charters, added 3s transient-cron single-retry concurrency guard in `scripts/bot1002_sheet_inspector.py`, and wired `BOT_1002_APP_ID` + `BOT_1002_PRIVATE_KEY` token minting in `.github/workflows/sync-master-google-sheet.yml`.
- **`GOV-WAVE-02` 1:1 Bug & `BOT-1001` RCA Ledger Sync:** Registered all open `GOV-WAVE-02` findings across `1/3 audit-engine`, `2/3 core-algorithms`, and `3/3 code-graph` in `ledger/forensic-bug-manifest.json`, `ledger/forensic-bug-dispatch-state.json`, and `ledger/bot1001-rca-blueprints.json` (`task-hub` open signals = `0`).

## ۲. معماری و تحویل‌دادنی‌ها (فارسی)
- **هویت اختصاصی `world-of-metarang-bot-1002[bot]`:** به‌روزرسانی منشورهای دوزبانه در `schema/bots/`، افزودن بازتلاش ۳ ثانیه‌ای در برابر تداخل کرون رسانه و اتصال توکن اختصاصی `BOT_1002_APP_ID` در `sync-master-google-sheet.yml` تحت نظارت زیرقانون `AE-SHEET-PARITY-05` در `audit-engine`.
- **ثبت ۱‌به‌۱ یافته‌های `GOV-WAVE-02` و بلوپرینت‌های `BOT-1001`:** امتیازدهی و ثبت کامل یافته‌های `audit-engine`، `core-algorithms` و `code-graph` بدون ایجاد سیگنال باز روی `task-hub`.

## 3. Verification
`PYTHONDONTWRITEBYTECODE=1 pytest -v tests/ && npm --prefix worker test`
