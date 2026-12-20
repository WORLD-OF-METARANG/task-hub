# MR-RESUME-PILOT-01 — Phase 1 Historical Resume & Engineering Accountability Pilot (`web-nextjs`)

> **Task-UID:** `MR-RESUME-PILOT-01` · **Pilot Repository:** `WORLD-OF-METARANG/web-nextjs` (`REPO-012`, Read-Only)  
> **Parent Hub Issue:** `WORLD-OF-METARANG/task-hub#112` · **Peer Sub-Issue:** `WORLD-OF-METARANG/github-bale-router#20`  
> **Specialist:** `@hosseinqadiri` (`HM-2000001`) · **Governance Protocol:** `GOV-PROTO-2026-001`

---

## English Architecture & Deliverables

### 1. Dual-Ledger Resume Engine (`scripts/rebuild_ledgers.py`)
- Computes exact contributor balance with **NO zero floor**:
  `Net XP = Live Task-Hub XP + Historical-Verified XP - Active Accountability Penalties`
- **Zero Double-Counting:** Excludes PRs already credited in `ledger/verified-completions.json` (`web-nextjs#221`, `web-nextjs#227`).
- **4-Tier + 50% Direct-Push Rule:** `L1 (150)`, `L2 (350)`, `L3 (700)`, `L4 (1,200)` XP base; merged PRs earn `100%` (`1.0x`), direct commits to `main` earn `50%` (`0.50x`), recording both raw and awarded XP on every ledger entry and Markdown row.
- **GitHub-Native Green/Red XP Rendering:** Formats all positive XP in MathJax green (`$\color{#16a34a}{\textbf{+...\ XP}}$`) and all negative deductions/balances in MathJax red (`$\color{#dc2626}{\textbf{-...\ XP}}$`), paired with green/red Shields.io net-balance badges.
- **`unclaimed/` Lifecycle & Auto-Claim Hook:** Generates `contributors/profiles/unclaimed/<github_login>.md` for contributors pending Citizen-ID binding and automatically migrates their historical & accountability records to `contributors/profiles/HM-XXXXXXX.md` (deleting the unclaimed file) in both `scripts/rebuild_ledgers.py` and `worker/src/index.js` (`applyAutoClaimToLedgers` / `claimUnclaimedProfileOnMerge`).

### 2. Ledgers, Staged Bug-Issue Manifest & Bale Dispatcher
- `ledger/historical-deliveries.json`: `295` verified historical `web-nextjs` deliveries across all `8` human contributors.
- `ledger/accountability-log.json`: `13` attributed `web-nextjs` incident records (`INC-2026-WN-001`..`013`) covering `SEC-WN-01`..`05`, `PERF-WN-01`, `DEBT-WN-01`, preserving `INC-2026-001` (`sso-core`) intact, with nuanced distinct-feature repeat escalation (`1.0x` / `1.5x`) and `33% Preview Miss` shared liability.
- `ledger/pilot-web-nextjs-issues-manifest.json` + `scripts/dispatch_forensic_bug_issues.py` (`--dry-run` default, `--execute` opt-in): `8` canonical v2.3 bilingual Hub + `web-nextjs` sub-issues (7 bug issues + 1 `LOW` repo backlog) with `75% Self-Remediated` forgiveness notices.
- `scripts/send_pilot_historical_bale_cards.py` (`--dry-run` default, `--send` opt-in, explicit `User-Agent`): builds and signs per-specialist aggregated Bale summary cards for `POST /api/historical-specialist-summary`.

### 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
npm --prefix worker test
python3 scripts/dispatch_forensic_bug_issues.py --dry-run
python3 scripts/send_pilot_historical_bale_cards.py --dry-run
```

---

<div dir="rtl" lang="fa-IR">

## مستندات فارسی تحویل تسک — پایلوت موتور رزومه تاریخی و پاسخگویی مهندسی (`web-nextjs`)

### ۱. موتور رزومه دو-دفترکله و نمایش رنگی XP
- فرمول خالص امتیاز بدون کف صفر: `Net XP = Live Task-Hub XP + Historical-Verified XP - Active Accountability Penalties`.
- جلوگیری کامل از شمارش مضاعف در برابر `ledger/verified-completions.json` (حذف PRهای `#221` و `#227`).
- اعمال قانون ۵۰٪ برای پوش مستقیم روی `main` با درج شفاف هر دو عدد پایه و اعطاشده در دفتر کل و جداول Markdown.
- رندر بومی سبز/قرمز در گیت‌هاب از طریق MathJax همراه با نشان‌های سبز/قرمز `Shields.io` در سربرگ پروفایل‌ها.
- تولید پروفایل‌های `contributors/profiles/unclaimed/<github_login>.md` و مکانیزم اتصال خودکار (`Auto-Claim`) به محض مرج اولین PR با `Citizen-ID: HM-XXXXXXX`.

### ۲. کارنامه پاسخگویی، مانیفست ایشوهای باگ و کارت بله متخصصان
- ثبت ۱۳ رکورد حادثه منتسب در `ledger/accountability-log.json` با حفظ کامل `INC-2026-001`، اعمال تصاعد تکرار صرفاً در ویژگی‌های مستقل جدید (`1.0x`/`1.5x`) و ثبت مسئولیت مشترک ۳۳٪ `Preview Miss`.
- آماده‌سازی مانیفست ۸ ایشوی دوزبانه نسخه `v2.3.0` (`ledger/pilot-web-nextjs-issues-manifest.json`) به همراه اسکریپت `scripts/dispatch_forensic_bug_issues.py` در حالت پیش‌فرض `--dry-run`.
- افزودن اسکریپت `scripts/send_pilot_historical_bale_cards.py` در حالت پیش‌فرض `--dry-run` جهت پیش‌نمایش کارت تجمیعی فارسی هر متخصص پیش از ارسال زنده.

</div>
