# Task Handoff — `MR-GOV-BOT1002-AND-16TAB-PARITY` (`#262..#266` & `INC-24`)

## 1. Architecture Summary (EN)
- **`#262` (`MR-BUG-SH-GH006-RULESET-BYPASS-01`):** Activated `~DEFAULT_BRANCH` Repository Ruleset (`actor_id: 6097802` `Integration` bypass only; human `ADMINLOCK` enforced), updated `governance_plane_auditor.py`, stripped `[skip ci]` on fallback PR branch pushes, and closed stale fallback PRs `#258..#260`.
- **`#263` & `#264` (`MR-BUG-SH-XP-DISC-BACKFILL-01`, `MR-BUG-SH-RCA-EXTERNAL-TRIAGE-01`):** Added deterministic `github_parity_backfill.py` for dropped merged-PR XP, live issues, runtime/RCA bugs, and GraphQL `metarang-media` discussions, plus `stage:triage` external RCA quarantine (`#255` / `#423`).
- **`#265` & `INC-24` (`MR-BUG-SH-16TAB-TOP-MONITOR-01`):** Enforced `L0/L1/L2a/L2b` wave-layer isolation (`wave_layer_policy.py`), anti-stale-merge scrubbing, frozen `Row 2` (`📊 BOT-1002-MONITOR`) formulaic ribbons across `Tabs 2, 4..16` (`A3+` ranges, `startRowIndex: 2` DVs, `Remediation_Waves!A2:R2` `USER_ENTERED` overlay), and `SNAP`/`FEEDER` cleanups.
- **`#266` (`MR-BUG-SH-BOT1002-INSPECTOR-01`):** Registered `schema/bots/BOT-1002.json` and deployed 30-min / post-merge `bot1002_sheet_inspector.py` + Page-1 `BOT-1002` parity panel.

## 2. خلاصه معماری و راستی‌آزمایی (FA)
- مهاجرت قفل شاخه `main` به Ruleset بدون بای‌پس انسانی (`#262`)، بک‌فیل قطعی امتیازات XP، ایشوها و دیسکاشن‌های GraphQL (`#263`)، قرنطینه گزارش‌های بیرونی در `stage:triage` (`#264`)، جداسازی لایه‌ای امواج `INC-24` و نوار پایش فرمولی ردیف ۲ در تمام تب‌ها (`#265`) و راه‌اندازی بازرس ۳۰ دقیقه‌ای `BOT-1002` با پنل دوزبانه صفحه اول (`#266`).

## 3. Local Verification
```bash
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/
npm --prefix worker test
python3 -B scripts/bot1002_sheet_inspector.py --offline
```
