# `MR-GOV-CONTROL-PLANE-FIRST-AUDIT-01` — Tier-0 Governance Control-Plane & 85+ Automation Live Auditor

## 1. Architecture Summary (English)
- **Canonical Tier-0 Control-Plane Registry ([`schema/governance-control-plane.json`](../../../schema/governance-control-plane.json)):** Declares all 13 governance/control-plane repositories across `L0_CONSTITUTION_CI`, `L1_AUDIT_TOPOLOGY_AST`, and `L2_DAO_ROUTER_MEDIA` with zero hardcoded slug arrays in Python (`AE-HC-02`).
- **Content-Addressed Governance & Automation Auditor ([`governance_plane_auditor.py`](../../../scripts/sheets_compiler/governance_plane_auditor.py)):** Collects deduplicated `GOV-PLANE-*` defects (branch-protection `enforce_admins`, `DNA 2.1.0` / `Sec0` / root `permissions: {}`, legacy `iranpsc` configs, `ALG-DAO-01` tests, stale audit report, and `>900 LOC` monoliths) into `ledger/live_governance_signals.json` and reconciles `85+` automations in `ledger/automations-registry.json` from immutable upstream workflow/commit timestamps (`0` `--check` churn).
- **Tier-0 `GOV-WAVE-01..G` Top Ordering & Dual DAO Discussion Tally ([`wave_signal_reconciler.py`](../../../scripts/sheets_compiler/wave_signal_reconciler.py), [`dao_prompt_discussions.py`](../../../scripts/dao_prompt_discussions.py)):** Places all open-signal governance repos in `GOV-WAVE-01..GOV-WAVE-04` ahead of `WAVE-01..WAVE-10` (`[QUEUED_BEHIND_GOV_WAVES]`), preserves `WAVE-01`'s `PROMPT_SHA256` on Discussion `#13`, tallies `@hosseinqadiri`'s `+76` Had-e-Tasar `APPROVED_FAST_TRACK` vote on `PROMPT-WAVE-01`, and publishes `PROMPT-GOV-WAVE-01` (Discussion `#14`).

## ۲. خلاصه معماری (فارسی)
- **رجیستری استاندارد لایه حاکمیت (`schema/governance-control-plane.json`):** ثبت ساختاریافته ۱۳ مخزن کنترل‌پلین در سه لایه توپولوژیک `L0..L2` بدون لیست‌های ایستا در کد پایتون (`AE-HC-02`).
- **ممیز زنده ۱۳ مخزن حاکمیتی و ۸۵+ اتوماسیون (`governance_plane_auditor.py`):** استخراج سیگنال‌های دقیق `GOV-PLANE-*` و به‌روزرسانی قطعی وضعیت سلامت اتوماسیون‌ها بر پایه زمان‌های تغییرناپذیر بالادست بدون تغییر هش در حالت `--check`.
- **اولویت‌دهی امواج `GOV-WAVE-01..04` و شمارش دوگانه آرای DAO (`wave_signal_reconciler.py`, `dao_prompt_discussions.py`):** قرارگیری کامل امواج حاکمیتی در صدر تب‌های `Remediation_Waves` و `Inquiry_Prompt_Bench` پیش از ۲۸ مخزن تخصصی، حفظ هش `PROMPT_SHA256` موج `WAVE-01` در دیسکاشن `#13` (ثبت رأی `+76` واحدی `APPROVED_FAST_TRACK`) و انتشار دیسکاشن `#14` برای `PROMPT-GOV-WAVE-01`.

## 3. Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check
PYTHONDONTWRITEBYTECODE=1 pytest -q
cd worker && npm test
```
