# Task Handoff — `MR-GOV-PRIV13-ARB-DEDUP-PR242` (`task-hub`)

- **Task-UID:** `MR-GOV-PRIV13-ARB-DEDUP-PR242`
- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#180`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## English Summary
1. **GOV-PRIV-13 Parity & P0 Bale Security Alert (`worker/src/privilege-escalation-guard.js`, `<= 140 LOC`):** Mirrors `ci-actions/scripts/privilege_escalation_gate.py` with 100% fixture parity inside `worker/src/arbitration-council.js`, enforcing `PRIV-01..04` (`ZERO_OVERRIDE`) and dispatching a deduplicated P0 Cyber-Security alert via `BaleRouterRPC` to Bale channel `5598386950` mentioning `[مدیریت گیت](uid:1296860573)`.
2. **Idempotent Arbitration Comment Deduplication (`worker/src/arbitration-comment-dedup.js`, `<= 140 LOC`):** Embeds `<!-- METARANG-ARB-DIGEST: <sha256> -->` covering `{ head_sha, base_ref, verdict, sorted_failed_rules, sorted_blocking_leases, task_uid }`. Performs zero `PATCH` edits and suppresses duplicate PR comments/reviews on identical state while continuing to update the `governance-arbitration-quorum` Check Run and labels.
3. **Lifecycle & Anti-Spoof Hardening (`worker/src/arbitration-council.js`, `worker/src/index.js`):**
   - Prevents premature `APPROVE` reviews while CI/Security/Spec checks are pending (`COMMENT` until all required gates pass).
   - Eliminates `TH-04` synchronous double-arbitration right after `update-branch` / `@dependabot rebase`.
   - Wires `pull_request.edited` (`changes.body` / `changes.base`) through the short-circuit filter and arbitration dispatcher.
   - Enforces `schema/citizen-roster.json` ownership anti-spoof (`ID_SPOOF_VETO`) and verified bot author checking on `<!-- METARANG-AI-REVIEW -->`.
   - Updates governance graph references to Living Constitution **`v2.4.0`**.

<div dir="rtl">

## خلاصه فارسی
۱. هم‌ترازی کامل **`GOV-PRIV-13`** (`PRIV-01..04`) در `worker/src/privilege-escalation-guard.js` (زیر ۱۴۰ خط) و ارسال هشدار P0 امنیت سایبری به کانال بله `5598386950` با منشن `[مدیریت گیت](uid:1296860573)`.
۲. حذف تکرار دیدگاه‌های داوری با `worker/src/arbitration-comment-dedup.js` (زیر ۱۴۰ خط) و نشانگر `<!-- METARANG-ARB-DIGEST: <sha256> -->` با صفر `PATCH` و صفر اسپم.
۳. جلوگیری از `APPROVE` زودهنگام پیش از تکمیل CI، حذف دوباره‌داوری پس از `update-branch`، فعال‌سازی `pull_request.edited`، و جلوگیری از جعل `Citizen-ID` و دیدگاه `METARANG-AI-REVIEW`.

</div>

## Verification Commands
```bash
npm --prefix worker test
pytest -v tests/
```
