# Task Handoff — `MR-FIX-TASKHU-SEC-TH-03` & `MR-FIX-TASKHU-SEC-TH-05` + Automated `75% Self-Remediated` Forgiveness

## English Summary
- **Scope:**
  1. Verified and locked `SEC-TH-03` (`.github/workflows/metarang-core.yml` enforces `security-gate`, `arbitration-gate`, sequential `ai-spec-gate.needs: [governance, security-gate]`, and double-brace secret syntax).
  2. Resolved `SEC-TH-05`: updated `metarang.dna.json` (`has_agents_md: true`, populated `atomic_lock_peers` and `mandatory_verification_commands`), aligned `worker/wrangler.toml` cron comment to `10 minutes` (`*/10 * * * *`), and added `-s` DCO sign-off to `.github/workflows/sla-watchdog.yml`.
  3. Implemented the deterministic **`75% Self-Remediated` Penalty Forgiveness & Peer-Remediation Hook** (`GOV-PROTO-2026-001`) across `worker/src/self-remediation.js`, `worker/src/index.js`, and `scripts/rebuild_ledgers.py`:
     - Same attributed author resolving their own forensic bug with passing CI and a regression test -> `remediation_status: "SELF_REMEDIATED"`, `effective_penalty_xp = base_escalated_penalty_xp * 0.25`, transparent `forgiven_xp`, and `🛡️ Self-Remediated (75% Forgiven)` profile badge.
     - Different contributor resolving the bug -> `remediation_status: "REMEDIATED_BY_PEER"`, full task `+XP` awarded to solver, original author's historical penalty preserved.
- **Verification:**
  ```bash
  pytest -v tests/test_self_remediation_and_sec_th.py
  npm --prefix worker test
  ```

## خلاصه فارسی
- **دامنه تغییرات:**
  1. تثبیت و افزودن تست رگرسیون برای `SEC-TH-03` (گیت امنیتی، داوری و صف ترتیبی `ai-spec-gate.needs: [governance, security-gate]`).
  2. رفع `SEC-TH-05`: همگام‌سازی `metarang.dna.json`، تطبیق توضیح زمان‌بند ۱۰ دقیقه‌ای در `worker/wrangler.toml` و افزودن امضای DCO (`git commit -s`) به `sla-watchdog.yml`.
  3. فعال‌سازی خودکار قلاب بخشش **۷۵٪ خوداصلاحی (`SELF_REMEDIATED`)** و **اصلاح توسط همکار (`REMEDIATED_BY_PEER`)** در ورکر (`worker/src/self-remediation.js` و `worker/src/index.js`) و اسکریپت بازسازی دفترکل (`scripts/rebuild_ledgers.py`) همراه با نشان `🛡️ Self-Remediated (75% Forgiven)` و تست‌های واحد کامل پایتون و جاوااسکریپت.
