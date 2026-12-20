# Task Handoff — `MR-GOV-DYNAMIC-N-01` (`WORLD-OF-METARANG/task-hub`)

> **Task-UID:** `MR-GOV-DYNAMIC-N-01` · **Master Hub Issue:** [`WORLD-OF-METARANG/task-hub#114`](https://github.com/WORLD-OF-METARANG/task-hub/issues/114)  
> **Specialist:** `@hosseinqadiri` (`Citizen-ID: HM-2000001`) · **Audit Baseline:** `AUDIT-v2026.12.19-R3`

## English Summary — Dynamic `N`-Repository Schema (`40 → 500+`), `[IDEA-RFC]`, 7 Governance Metrics & 40-Repo Parallel Extraction
1. **Dynamic `N`-Repository Architecture (`40 → 500+`):** Replaced hardcoded `40`-repo assertions and static `STAGE_40_FORENSIC_REPOS` tables with dynamic resolution from `schema/repo-registry.json`, publishing canonical `ledger/org-repo-audit-report.json` alongside backward-compatible `ledger/org-40-repo-audit-report.json` and `ledger/org-39-repo-audit-report.json`.
2. **Official `[IDEA-RFC]` Charter Template:** Added `07-new-repo-idea-rfc` to `schema/template-schema.json` and generated `.github/ISSUE_TEMPLATE/07-new-repo-idea-rfc.yml` capturing proposed slug, science branch, license (`AGPL-3.0-only`), visibility (`PUBLIC`/`PRIVATE`), MFL/IoT Tier 1–4 device tiers, and blast-radius peers, gated on `status:repo-approved` by `@hosseinqadiri`.
3. **10-Control-Plane Weights & 7 Ratified Governance Metrics:** Codified the 10-Control-Plane participation weights (`task-hub: 22%`, `ci-actions: 14%`, `audit-engine: 12%`, `executive-specs: 10%`, `repo-topology: 10%`, `github-bale-router: 10%`, `code-graph: 7%`, `ai-mcp-server: 6%`, `metarang-media: 5%`, `.github: 4%`) and computed `GPI`, `CDR`, `AOR`, `TTFG`, `BRI`, `CCR`, and `DCR` in `ledger/audit-summary-latest.json` and `scripts/google-sheets-oneway-discussions-sync.gs`.
4. **Uncapped Senior XP Tiers & 40-Repo Parallel Extraction (`scripts/mfl_parallel_engine.py`):** Added `30,000+` Distinguished Systems Architect, `75,000+` Principal Ecosystem Fellow, and `150,000+` Sovereign Multiverse Architect tiers across `scripts/rebuild_ledgers.py` and `worker/src/xp-notify.js`; executed technology-weighted parallel extraction across all 40 active repositories, populating `ledger/parallel-telemetry-repos.json`, `ledger/historical-deliveries.json`, `ledger/accountability-log.json`, `ledger/org-forensic-issues-manifest.json` (`governance_hold: true`), green/red MathJax profiles, and `contributors/LEADERBOARD.md`.

## خلاصه فنی (فارسی) — ارتقای اسکیمای پویا `N` مخزن، قالب `[IDEA-RFC]`، ۷ متریک حاکمیتی و استخراج موازی ۴۰ مخزن
- **معماری پویا (`40 -> 500+` مخزن):** تمامی قفل‌های ایستا ۴۰ مخزنی حذف و گزارش کانونیک `ledger/org-repo-audit-report.json` همراه با نام مستعار سازگار `org-40-repo-audit-report.json` تولید شد.
- **منشور رسمی مخزن جدید (`[IDEA-RFC]`):** قالب `.github/ISSUE_TEMPLATE/07-new-repo-idea-rfc.yml` با قفل تأیید برچسب `status:repo-approved` توسط `@hosseinqadiri` اضافه شد.
- **۷ شاخص مصوب حاکمیت و سطوح بدون سقف XP:** شاخص‌های `GPI`, `CDR`, `AOR`, `TTFG`, `BRI`, `CCR`, `DCR` به همراه سطوح ارشد `30k`، `75k` و `150k+` پیاده‌سازی و استخراج موازی هر ۴۰ مخزن با موتور `scripts/mfl_parallel_engine.py` اجرا شد.

## Verification Commands
```bash
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
node --test worker/tests/*.test.mjs
```
