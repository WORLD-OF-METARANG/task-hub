# Task Handoff — `MR-GOV-SHEETS-TELEMETRY-V3-01`

- **Task-UID:** `MR-GOV-SHEETS-TELEMETRY-V3-01` (`EP-ORG-AUDIT-00`)
- **Repository:** `WORLD-OF-METARANG/task-hub` (`governance-task-ledger`)
- **Architect:** `@hosseinqadiri` (`Citizen-ID: HM-2000001`)
- **Hub Issue:** `WORLD-OF-METARANG/task-hub#207`

## 1. Technical Architecture (EN)
1. **Live Governance Signal Collector (`scripts/sheets_compiler/live_signals_collector.py`):** Deterministically aggregates unremediated forensic findings, cross-repo ABI/contract parity drift (`shared-sdk` vs `shared-contracts`, `blockchain-abi`), package-lock security advisories (`code-graph/gateway`, `shared-sdk`, `app-reactjs`, `sso-web`), child-repo DNA/AGENTS/template gaps, `TH-04` leases, and `HB-01..HB-07` heartbeats into `ledger/sheets/live_governance_signals.json` with isolated-runner fallback.
2. **Probabilistic Engine & Coupled 2-3 Repo Wave Clusterer (`scripts/sheets_compiler/probabilistic_engine.py`):** Classifies active repositories, algorithms, and tasks into 8 locked EN-Only science branches (`SCI-01..SCI-08`), computes fixed-seed (`20261226`) $\text{Beta}(2,1)$ posteriors, Absorbing Markov $N=(I-Q)^{-1}$ SLA hazards, DAG cascade risk vs `BRI`, Monte-Carlo burn-down quantiles, Shannon specialist entropy, 7-metric $Z$-score control bands, `0..100` criticality scores, and sequential `2..3` repo remediation waves.
3. **EN-Only Two-Tier `Dashboard_Summary` & 6 Live Charts (`scripts/sheets_compiler/dashboard_charts.py` + `scripts/push_master_sheet_gcp.py`):** Preserves the exact 10-tab Master Sheet contract while rendering Tier-1 Command Deck (`TELEMETRY_SCHEMA_V3`, `CRITICAL_REMEDIATION_WAVES`, `=SPARKLINE(...)` KPI cards, `SCI-01..08` matrix) + Tier-2 collapsed statistical feeders (`collapsed: true`) and idempotent `chartId: 1001..1006` `EmbeddedChart` specs.
4. **Permanent `HB-02` Edge Wakeup & Bale Alert Separation (`worker/src/heartbeat-auto-wakeup.js` + `scripts/automation_heartbeat_monitor.py`):** Auto-dispatches `rca-comment-to-milestone.yml` (`HB-02`) at `>= 2.0h` (`< 3.0h` SLA) when `0` active/queued runs exist, and restricts `/api/sheets-health` `failed_tabs` strictly to `HB-03` (`sync-master-google-sheet.yml`) while classifying non-Sheets cron lag as `WORKFLOW_HEARTBEAT_DEGRADED`.

## 2. معماری فنی و دستاوردهای مهندسی (FA)
۱. **جمع‌آوری قطعی سیگنال‌های زنده حاکمیتی (`live_signals_collector.py`):** تجمیع یافته‌های باز ممیزی، شکاف تطابق ABI میان `shared-contracts` و `shared-sdk` و `blockchain-abi`، هشدارهای امنیتی `package-lock.json` و استانداردسازی مخازن فرزند با پشتیبانی کامل از اجرای ایزوله بدون مخازن همسایه.
۲. **موتور احتمالاتی `TELEMETRY_SCHEMA_V3` و خوشه‌بندی موج‌های ۲ تا ۳ مخزنی (`probabilistic_engine.py`):** دسته‌بندی ۸ شاخه علمی انگلیسی (`SCI-01..08`)، محاسبه توزیع پسین بیزی، زنجیره مارکوف جذب‌کننده، ریسک آبشاری DAG، شبیه‌سازی مونت‌کارلو، آنتروپی شانون و موج‌های اصلاحی `WAVE-01..WAVE-N`.
۳. **داشبورد دولایه انگلیسی، ۶ نمودار زنده گوگل‌شیت و بیدارسازی خودکار `HB-02`:** حفظ دقیق قرارداد ۱۰ تب، گروه‌بندی جمع‌شده ردیف‌های آماری لایه دوم، ساخت تکرارپذیر نمودارهای `1001..1006`، فراخوانی خودکار `HB-02` زیر ۲ ساعت از Worker Edge و تفکیک کامل هشدارهای بله میان سلامت گوگل‌شیت و تأخیر زمان‌بند گردش‌کارها.

## 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q tests/
npm --prefix worker test
```
