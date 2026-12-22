import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  formatCleanEntityRef,
  sanitizeHashEntityRefs,
  normalizeDiscussionTitleParts,
  buildAutoLongformBilingualProse,
  enqueueStagedMediaDiscussionItem,
  syncCompletedTaskToDiscussionsQueue,
  processNextQueuedDiscussionTick,
  invalidateQueueIdleCache,
  invalidateActiveRepoCountCache,
} from "../src/staged-publication-queue.js";
import { handleMediaWebhookEvent } from "../src/media-discussions.js";
import { evaluateFiveVaultArbitration } from "../src/arbitration-council.js";

describe("MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01: Single Media Dispatch, Clean PR/Issue Refs, Dynamic N-Repo Prose & Bugfix Arbitration Guard", () => {
  it("dispatches strictly 1 rich Bale media card across processNextQueuedDiscussionTick + concurrent discussion.created webhook + next 10-min cron tick", async () => {
    invalidateQueueIdleCache();
    invalidateActiveRepoCountCache();

    const longEn = Array.from({ length: 380 }, (_, i) => `architecture${i}`).join(" ");
    const longFa = Array.from({ length: 380 }, (_, i) => `معماری${i}`).join(" ");

    let queueDoc = {
      schema_version: "2.5.0",
      total_events: 1,
      items: [
        {
          canonicalId: "DELIVERY:task-hub:MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01:PR-123",
          discussionNumber: null,
          sheetRow: 129,
          status: "QUEUED",
          bale_notified: false,
          categorySlug: "task-deliveries",
          eventKind: "TASK_DELIVERY",
          badgePrefix: "COMPLETED",
          uid: "MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01",
          targetRepo: "task-hub",
          specialistGithub: "hosseinqadiri",
          citizenId: "HM-2000001",
          baseScore: 1800,
          finalXp: 2250,
          qExec: 1.25,
          titleEn: "[COMPLETED] MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01: SafeKV Shield — task-hub#123 (+2250 XP)",
          titleFa: "[تکمیل‌شده] [MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01] تحویل مخزن task-hub (#123) — سپر SafeKV (+2250 XP)",
          summaryEn: longEn,
          summaryFa: longFa,
          hubIssueNumber: 122,
          sourceUrl: "https://github.com/WORLD-OF-METARANG/task-hub/pull/123",
        },
      ],
    };

    const balePayloads = [];
    let stateJson = { activity_events: {}, live_threads: {}, last_archive_hash: "" };
    let createdDiscussionTitle = "";

    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyMediaPackage(payload) {
          balePayloads.push(payload);
          return {
            ok: true,
            deduplicated: false,
            sent: 1,
            discussion_number: payload.discussion_number,
            canonical_id: payload.canonical_id,
          };
        },
      },
    };

    const helpers = {
      async getRepoFile(_env, repo, filePath) {
        if (repo === "metarang-media" && filePath === "config/discussion-categories.json") {
          return { sha: "cat-1", text: JSON.stringify({ repository_id: "R_MEDIA", categories: { "task-deliveries": "CAT_DEL", news: "CAT_NEWS" } }) };
        }
        if (repo === "metarang-media" && filePath === "archives/state.json") {
          return { sha: "st-1", text: JSON.stringify(stateJson) };
        }
        if (repo === "metarang-media" && filePath === "config/scoring-weights.json") {
          return { sha: "w-1", text: JSON.stringify({ weights: { discussion_created: 10 } }) };
        }
        if (repo === "metarang-media" && filePath === "config/media-channels.json") {
          return { sha: "ch-1", text: JSON.stringify({ channels: [] }) };
        }
        return { sha: "q-sha-1", text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, repo, filePath, content) {
        if (filePath === "ledger/discussions-publication-queue.json") {
          queueDoc = JSON.parse(content);
        } else if (repo === "metarang-media" && filePath === "archives/state.json") {
          stateJson = JSON.parse(content);
        }
        return { ok: true };
      },
      async ghGraphQL(_env, _mutation, vars) {
        createdDiscussionTitle = vars.title;
        return {
          createDiscussion: {
            discussion: {
              id: "D_144",
              number: 144,
              url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/144",
            },
          },
        };
      },
      async ghFetch() {
        return { ok: true };
      },
    };

    // 1. Tick 1 publishes Discussion #144 and dispatches rich Bale payload via BALE_ROUTER.notifyMediaPackage
    const tick1 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick1.ok, true);
    assert.equal(tick1.bale_notified, true);
    assert.equal(queueDoc.items[0].status, "PUBLISHED");
    assert.equal(queueDoc.items[0].bale_notified, true);
    assert.equal(balePayloads.length, 1);
    assert.equal(balePayloads[0].discussion_number, 144);
    assert.equal(balePayloads[0].sheet_row, 129);
    assert.equal(balePayloads[0].lifecycle_stage, "COMPLETED");
    assert.equal(balePayloads[0].final_xp, 2250);
    assert.ok(createdDiscussionTitle.includes("task-hub (PR-123)"), `Expected clean PR ref, got: ${createdDiscussionTitle}`);
    assert.ok(!createdDiscussionTitle.includes("task-hub123"));
    assert.ok(!createdDiscussionTitle.includes("task-hub#123"));
    assert.ok(balePayloads[0].title.includes("task-hub (PR-123)"));
    assert.ok(!balePayloads[0].title.includes("task-hub123"));

    // 2. Concurrent GitHub `discussion.created` webhook in task-hub records activity ledger ONLY (0 extra Bale dispatches)
    const whRes = await handleMediaWebhookEvent(
      "discussion",
      {
        action: "created",
        repository: { name: "metarang-media" },
        sender: { login: "hosseinqadiri" },
        discussion: { number: 144, title: createdDiscussionTitle },
      },
      env,
      helpers
    );
    assert.equal(whRes.activityType, "discussion_created");
    assert.equal(balePayloads.length, 1, "Concurrent discussion.created webhook MUST NOT trigger a 2nd Bale dispatch");

    // 3. Subsequent 10-minute cron tick sees bale_notified=true and emits 0 extra Bale dispatches
    const tick2 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick2.ok, true);
    assert.equal(tick2.status, "QUEUE_EMPTY_ALL_PUBLISHED");
    assert.equal(balePayloads.length, 1, "Subsequent 10-minute cron tick MUST NOT re-dispatch already notified item");
  });

  it("formats task-hub#123 cleanly as task-hub (PR-123) and Issue task-hub#122 as task-hub (Issue-122) across title builders and multi-repo sync", async () => {
    assert.equal(formatCleanEntityRef("WORLD-OF-METARANG/task-hub", 123, "PR"), "task-hub (PR-123)");
    assert.equal(formatCleanEntityRef("task-hub", 122, "Issue"), "task-hub (Issue-122)");
    assert.equal(
      sanitizeHashEntityRefs("Fix delivery task-hub#123 and Issue task-hub#122"),
      "Fix delivery task-hub (PR-123) and Issue task-hub (Issue-122)"
    );
    const norm = normalizeDiscussionTitleParts(
      "[COMPLETED] MR-TEST-01: Fix card — task-hub#123 (+500 XP)",
      "[تکمیل‌شده] [MR-TEST-01] تحویل مخزن task-hub (#123) — رفع خطا",
      "COMPLETED",
      "MR-TEST-01"
    );
    assert.ok(norm.fullDiscussionTitle.includes("task-hub (PR-123)"));
    assert.ok(!norm.fullDiscussionTitle.includes("task-hub123"));
    assert.ok(!norm.fullDiscussionTitle.includes("task-hub#123"));

    // Verify syncCompletedTaskToDiscussionsQueue emits clean (PR-123) delivery title
    let queueDoc = {
      items: [
        {
          canonicalId: "TASK:MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01",
          discussionNumber: 145,
          sheetRow: 130,
          status: "PUBLISHED",
          badgePrefix: "COMPLETED",
          uid: "MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01",
          targetRepo: "github-bale-router",
          prUrls: ["https://github.com/WORLD-OF-METARANG/github-bale-router/pull/29"],
          titleEn: "Deduplicate media cards",
          titleFa: "رفع ارسال دوگانه بسته خبری",
        },
      ],
    };
    // 1. Default sub-PR merge on already-PUBLISHED COMPLETED parent coalesces deliveredRepos with 0 updateDiscussion calls & 0 redundant DELIVERY rows
    let graphqlCalls = 0;
    const helpers = {
      bypassRepoCountCache: true,
      async getRepoFile(_env, _repo, p) {
        if (p === "schema/repo-registry.json") {
          return { sha: "reg-41", text: JSON.stringify({ total_repositories: 41, repositories: Array.from({ length: 41 }, (_, i) => ({ name: `r-${i}`, migration_status: "active" })) }) };
        }
        return { sha: "q-1", text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, _repo, _p, content) {
        queueDoc = JSON.parse(content);
        return { ok: true };
      },
      async ghGraphQL() {
        graphqlCalls += 1;
        return { repository: { discussion: { id: "D_145" } }, updateDiscussion: { discussion: { id: "D_145", number: 145 } } };
      },
    };
    const throttledRes = await syncCompletedTaskToDiscussionsQueue(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
      helpers,
      {
        taskUid: "MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01",
        repoSlug: "ci-actions",
        prNumber: 99,
        activityTitle: "fix(media): deduplicate broadcast",
        finalXp: 120,
        prUrl: "https://github.com/WORLD-OF-METARANG/ci-actions/pull/99",
      }
    );
    assert.equal(throttledRes.throttled, true);
    assert.equal(throttledRes.discussionUpdated, false);
    assert.equal(graphqlCalls, 0, "Already-published COMPLETED multi-repo Discussion MUST NOT be re-edited on sub-PR merges");
    assert.equal(queueDoc.items.length, 1, "Sub-PR merge on already-published COMPLETED parent MUST NOT enqueue redundant DELIVERY row");
    assert.ok(queueDoc.items[0].deliveredRepos.includes("ci-actions"));

    // 2. Explicit forcePerRepoDelivery still emits clean (PR-123) delivery title
    await syncCompletedTaskToDiscussionsQueue(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
      helpers,
      {
        taskUid: "MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01",
        repoSlug: "task-hub",
        prNumber: 123,
        activityTitle: "fix(media): deduplicate broadcast",
        finalXp: 625,
        prUrl: "https://github.com/WORLD-OF-METARANG/task-hub/pull/123",
        forcePerRepoDelivery: true,
      }
    );
    const deliv = queueDoc.items.find((x) => x.canonicalId === "DELIVERY:task-hub:MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01:PR-123");
    assert.ok(deliv);
    assert.ok(deliv.titleEn.includes("task-hub (PR-123)"));
    assert.ok(!deliv.titleEn.includes("task-hub#123"));
    assert.ok(deliv.titleFa.includes("task-hub (PR-123)"));
    assert.ok(!deliv.titleFa.includes("(#123)"));
  });

  it("enforces Option A Task-UID capped multi-repo XP formula across N=1..41 deliveries", async () => {
    const { computeOptionACappedMultiRepoXp } = await import("../src/xp-notify.js");
    const existing = [];
    for (let i = 1; i <= 41; i++) {
      const res = computeOptionACappedMultiRepoXp({
        baseScore: 1500,
        existingCompletions: existing,
        newQExec: 1.25,
        gammaSla: 1.0,
      });
      existing.push({ q_exec: 1.25, final_score: res.incrementalXp });
    }
    const cumulative = Math.round(existing.reduce((a, b) => a + b.final_score, 0) * 10) / 10;
    assert.equal(cumulative, 3750, "41-repo sweep with BaseScore=1500, Q_exec=1.25 MUST cap strictly at 1500 * 1.25 * 2.0 = 3750.0 XP");
    // 22nd..41st deliveries should yield 0 incremental XP once 2.0x cap is reached at N=21
    assert.equal(existing[20].final_score > 0, true);
    assert.equal(existing[40].final_score, 0);
  });

  it("renders dynamic Persian repo counts for N=40, N=41, and N=500 with zero residual چهل مخزنی", async () => {
    const cases = [
      { n: 40, fa: "۴۰ مخزنی" },
      { n: 41, fa: "۴۱ مخزنی" },
      { n: 500, fa: "۵۰۰ مخزنی" },
    ];
    for (const tc of cases) {
      invalidateActiveRepoCountCache();
      let storedQueue = { items: [] };
      const helpers = {
        bypassRepoCountCache: true,
        async getRepoFile(_env, _repo, p) {
          if (p === "schema/repo-registry.json") {
            return {
              sha: `reg-${tc.n}`,
              text: JSON.stringify({
                total_repositories: tc.n,
                repositories: Array.from({ length: tc.n }, (_, i) => ({ name: `repo-${i}`, migration_status: "active" })),
              }),
            };
          }
          return { sha: "q-1", text: JSON.stringify(storedQueue) };
        },
        async putRepoFile(_env, _repo, _p, content) {
          storedQueue = JSON.parse(content);
          return { ok: true };
        },
      };
      await enqueueStagedMediaDiscussionItem(
        { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
        helpers,
        {
          canonicalId: `TASK:MR-DYN-${tc.n}`,
          uid: `MR-DYN-${tc.n}`,
          targetRepo: "task-hub",
          titleEn: `Dynamic count check N=${tc.n}`,
          titleFa: `آزمون شمارش پویا ${tc.n}`,
        }
      );
      const item = storedQueue.items[0];
      assert.ok(item.summaryEn.includes(`${tc.n}-repository WORLD-OF-METARANG ecosystem`));
      assert.ok(item.summaryFa.includes(`زیست‌بوم ${tc.fa} WORLD-OF-METARANG`), `Expected زیست‌بوم ${tc.fa}`);
      assert.ok(item.summaryFa.includes(`اکوسیستم ${tc.fa}`));
      assert.ok(!item.summaryFa.includes("چهل مخزنی"), `Found forbidden hardcoded چهل مخزنی for N=${tc.n}`);
    }

    // Direct helper check for N=41
    const direct = buildAutoLongformBilingualProse({
      uid: "MR-CHECK-41",
      targetRepo: "task-hub",
      activeRepoCount: 41,
      titleEn: "Check 41 repos",
      titleFa: "بررسی ۴۱ مخزن",
    });
    assert.ok(direct.proseFa.includes("زیست‌بوم ۴۱ مخزنی WORLD-OF-METARANG"));
    assert.ok(!direct.proseFa.includes("چهل مخزنی"));
  });

  it("arbiter:audit-engine casts VETO on non-docs bugfix PRs modifying runtime code without regression tests and APPROVES bugfix+test PRs", () => {
    const validBody = "- Task-UID: `MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01`\n- Linked Issue: Refs WORLD-OF-METARANG/task-hub#124\n- Citizen-ID: `HM-2000001`";

    // 1. Bugfix PR WITH regression test -> APPROVE (5/5)
    const passRes = evaluateFiveVaultArbitration({
      repo: "task-hub",
      prTitle: "fix(media): deduplicate discussion broadcast",
      prBody: validBody,
      prHeadRef: "fix/mr-media-dedup-regression-guard-01",
      prLabels: ["bug"],
      isBot: false,
      files: [
        { filename: "worker/src/staged-publication-queue.js", status: "modified", additions: 25, deletions: 5, patch: "+export const ok = true;" },
        { filename: "worker/test/media-dedup-and-regression-guard.test.mjs", status: "added", additions: 80, deletions: 0, patch: "+it('works', () => {});" },
      ],
    });
    assert.equal(passRes.verdict, "APPROVE");
    assert.equal(passRes.approvedCount, 5);

    // 2. Bugfix PR via `bug` label modifying JS runtime WITHOUT test -> VETO
    const vetoLabel = evaluateFiveVaultArbitration({
      repo: "github-bale-router",
      prTitle: "chore(router): tweak lock",
      prBody: validBody,
      prHeadRef: "chore/tweak",
      prLabels: ["bug"],
      isBot: false,
      files: [{ filename: "worker.js", status: "modified", additions: 10, deletions: 2, patch: "+const a = 1;" }],
    });
    assert.equal(vetoLabel.verdict, "VETO");
    assert.ok(vetoLabel.vetoArbiters.includes("arbiter:audit-engine"));

    // 3. Bugfix PR via `fix/` branch modifying TS/Go/Sol/CS runtime WITHOUT test -> VETO
    const vetoBranch = evaluateFiveVaultArbitration({
      repo: "world-3d-client",
      prTitle: "refactor(net): adjust sync",
      prBody: validBody,
      prHeadRef: "fix/packet-loss",
      prLabels: [],
      isBot: false,
      files: [{ filename: "Assets/Scripts/NetSync.cs", status: "modified", additions: 12, deletions: 4, patch: "+// fixed" }],
    });
    assert.equal(vetoBranch.verdict, "VETO");
    assert.ok(vetoBranch.vetoArbiters.includes("arbiter:audit-engine"));

    // 4. Bugfix PR via `fix(...)` title modifying Python runtime WITHOUT test -> VETO
    const vetoTitle = evaluateFiveVaultArbitration({
      repo: "task-hub",
      prTitle: "fix(scripts): update prose count",
      prBody: validBody,
      prHeadRef: "feat/update-prose",
      prLabels: [],
      isBot: false,
      files: [{ filename: "scripts/sync_master_sheets_ledgers.py", status: "modified", additions: 5, deletions: 2, patch: "+x = 1" }],
    });
    assert.equal(vetoTitle.verdict, "VETO");
    assert.ok(vetoTitle.vetoArbiters.includes("arbiter:audit-engine"));

    // 5. Docs-only fix PR -> APPROVE (no runtime code touched)
    const docsFix = evaluateFiveVaultArbitration({
      repo: "task-hub",
      prTitle: "fix(docs): clarify governance playbook",
      prBody: validBody,
      prHeadRef: "fix/docs-clarify",
      prLabels: ["bug", "documentation"],
      isBot: false,
      files: [{ filename: "docs/tasks/MR-MEDIA-DEDUP-AND-REGRESSION-GUARD-01/README.md", status: "added", additions: 30, deletions: 0, patch: "+# Docs" }],
    });
    assert.equal(docsFix.verdict, "APPROVE");
    assert.equal(docsFix.approvedCount, 5);
  });
});
