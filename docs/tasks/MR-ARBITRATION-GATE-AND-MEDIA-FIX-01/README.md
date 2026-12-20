# Task Handoff: `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01` (`WORLD-OF-METARANG/task-hub`)

- **Task-UID:** `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01`
- **Hub Issue:** `Refs WORLD-OF-METARANG/task-hub#120` (staged into held PR `WORLD-OF-METARANG/task-hub#115`)
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## English Summary
1. **Media Package Pipeline Stall Fix (`worker/src/{index.js,staged-publication-queue.js,media-discussions.js}`):**
   - Added `invalidateQueueIdleCache()` and `invalidateMediaDigestCache()`, called immediately after every queue enqueue, publish, or completion write (and supported `forceRefresh: true` on `POST /api/media/sync-now`) while preserving 0 idle writes on unchanged polls.
   - Eliminated multi-repo wave PR collisions on `TASK:<UID>` by emitting distinct per-repo `QUEUED` delivery items `DELIVERY:<repo_slug>:<task_uid>:PR-<pr_number>` alongside cumulative rollup updates on the parent `TASK:<UID>` row.
   - Eliminated duplicate `[OPEN TASK]` / `[COMPLETED]` title prefixes via `normalizeDiscussionTitleParts()` and enforced `#` in Hub references via `formatHubIssueRef()`.
2. **`build-science-resume.yml` Concurrency & Push-Race Hardening:**
   - Set workflow-level `concurrency: { group: task-hub-ledger-rebuild, cancel-in-progress: false }` and replaced the fragile push loop with a conflict-safe 3-attempt `git rebase --abort` + rebuild + `git pull --rebase origin main && git push origin HEAD:main` retry loop.
3. **5-Vault Control-Plane Governance Bot Arbitration Council & Veto Engine (`worker/src/arbitration-council.js`):**
   - Auto-populates PR taxonomy labels & author assignee on `pull_request` (`opened`, `synchronize`, `reopened`).
   - Evaluates 5 specialized arbiters (`arbiter:task-hub`, `arbiter:ci-actions`, `arbiter:repo-topology-code-graph`, `arbiter:audit-engine`, `arbiter:executive-specs-docs`), publishes GitHub Check Run `governance-arbitration-quorum`, submits formal `REQUEST_CHANGES` (on VETO) or `APPROVE` (on 5/5) reviews on human PRs, and alerts Bale via `BaleRouterRPC.notifyArbitrationVerdict`.
4. **Had-e-Tasar DAO Arbitration Implementation Roadmap (`docs/governance/DAO_HAD_E_TASAR_ARBITRATION_ROADMAP.md`):**
   - Authored bilingual (FA + EN) Phase A -> Phase B -> Phase C roadmap integrating `core-algorithms`, `dao-governance`, `HadETasarEngine.sol`, anti-collusion bounds, and `Preview Miss (33%)`, plus an 8-point Chief Architect decision questionnaire.

## خلاصه فارسی
1. **رفع توقف خط لوله رسانه پس از دیسکاشن `#140`:** ابطال فوری کش ETag/SHA پس از هر نوشتن در صف، رفع برخورد PRهای چندمخزنی با تولید کلید یکتای `DELIVERY:<repo_slug>:<task_uid>:PR-<pr_number>`، حذف تکرار پیشوند `[OPEN TASK]` / `[COMPLETED]` و اجباری‌سازی `#` در ارجاعات `task-hub#<N>`.
2. **رفع تداخل پوش هم‌زمان `build-science-resume.yml`:** تنظیم گروه هم‌زمانی `task-hub-ledger-rebuild` با حلقه ۳ باره امن (`rebase --abort` + بازسازی + `pull --rebase` + `push`).
3. **شورای ۵ داور حاکمیتی کنترل‌پلین و حق وتو (`arbitration-council.js`):** برچسب‌گذاری و انتساب خودکار PR، انتشار چک‌ران `governance-arbitration-quorum`، ثبت ریویو `REQUEST_CHANGES`/`APPROVE` و ارسال هشدار وتو به بله.
4. **نقشه راه دائوی حد تأثیر (`DAO_HAD_E_TASAR_ARBITRATION_ROADMAP.md`):** تدوین نقشه راه سه‌فازی دوزبانه به همراه پرسشنامه ۸ محوری تصمیم‌گیری معماری.

## Verification
```bash
node --test worker/tests/*.test.mjs
python3 -B -m unittest discover -s tests -p "test_*.py" -v
```
