import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  syncCompletedTaskToDiscussionsQueue,
  processNextQueuedDiscussionTick,
  normalizeCompletedTaskLifecycleState,
  invalidateQueueIdleCache,
} from "../src/staged-publication-queue.js";

const CAT_DELIVERIES_ID = "DIC_kwDOWLHJMM4DNw-a";

describe("MR-MEDIA-COMPLETED-CATEGORY-MIGRATION-01: Category Migration & Single [COMPLETED] Bale Dispatch", () => {
  it("migrates PUBLISHED [OPEN TASK] -> [COMPLETED] with categoryId=task-deliveries and emits strictly 1 [COMPLETED] Bale card", async () => {
    invalidateQueueIdleCache();
    let queueDoc = {
      schema_version: "2.5.0",
      total_events: 1,
      items: [{
        canonicalId: "TASK:MR-AUDIT-REM-05",
        discussionNumber: 120,
        discussionUrl: "https://github.com/orgs/WORLD-OF-METARANG/discussions/120",
        sheetRow: 108,
        status: "PUBLISHED",
        bale_notified: false,
        categorySlug: "tasks",
        eventKind: "TASK_REGISTERED",
        badgePrefix: "OPEN TASK",
        uid: "MR-AUDIT-REM-05",
        targetRepo: "task-hub",
        baseScore: 775,
        finalXp: null,
        titleEn: "[OPEN TASK] MR-AUDIT-REM-05: Audit Remediation Cluster 5",
        titleFa: "[MR-AUDIT-REM-05] ایمن‌سازی شاخه تسک‌هاب",
        sourceUrl: "https://github.com/WORLD-OF-METARANG/task-hub/issues/81",
      }],
    };
    const gqlCalls = [];
    const balePayloads = [];
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyMediaPackage(payload) {
          balePayloads.push(payload);
          return { ok: true, sent: 1, discussion_number: payload.discussion_number };
        },
      },
    };
    const helpers = {
      bypassRepoCountCache: true,
      async getRepoFile(_env, repo, filePath) {
        if (repo === "metarang-media" && filePath === "config/discussion-categories.json") {
          return { sha: "cat-sha", text: JSON.stringify({ repository_id: "R_kgDOWLHJMA", categories: { tasks: "DIC_kwDOWLHJMM4DM8ni", "task-deliveries": CAT_DELIVERIES_ID } }) };
        }
        return { sha: "q-sha", text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, _repo, _path, content) { queueDoc = JSON.parse(content); return { ok: true, content: { sha: "q-sha-2" } }; },
      async ghGraphQL(_env, query, vars) {
        gqlCalls.push({ query, vars });
        if (query.includes("discussion(number:")) return { repository: { discussion: { id: "D_120" } } };
        return { updateDiscussion: { discussion: { id: "D_120", number: 120, url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/120" } } };
      },
    };
    const syncRes = await syncCompletedTaskToDiscussionsQueue(env, helpers, {
      taskUid: "MR-AUDIT-REM-05", repoSlug: "task-hub", prNumber: 196,
      activityTitle: "feat(hub): reconcile closed forensic bugs",
      githubLogin: "hosseinqadiri", citizenId: "HM-2000001", baseScore: 775, qExec: 1.24, finalXp: 961,
      prUrl: "https://github.com/WORLD-OF-METARANG/task-hub/pull/196",
    });
    assert.equal(syncRes.ok, true);
    assert.equal(syncRes.categorySlug, "task-deliveries");
    assert.equal(syncRes.categoryMigrated, true);
    assert.equal(syncRes.bale_notified, true);
    assert.equal(queueDoc.items[0].categorySlug, "task-deliveries");
    assert.equal(queueDoc.items[0].badgePrefix, "COMPLETED");
    assert.equal(queueDoc.items[0].bale_notified, true);
    const updCall = gqlCalls.find((c) => c.query.includes("updateDiscussion"));
    assert.ok(updCall, "Expected GraphQL updateDiscussion mutation");
    assert.equal(updCall.vars.categoryId, CAT_DELIVERIES_ID);
    assert.ok(updCall.vars.title.startsWith("[COMPLETED] MR-AUDIT-REM-05:"));
    const tickRes = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tickRes.status, "QUEUE_EMPTY_ALL_PUBLISHED");
    assert.equal(balePayloads.length, 1, "Must emit strictly 1 [COMPLETED] Bale card");
    assert.equal(balePayloads[0].category_slug, "task-deliveries");
    assert.equal(balePayloads[0].badge_prefix, "COMPLETED");
    assert.equal(balePayloads[0].lifecycle_stage, "COMPLETED");
    assert.ok(balePayloads[0].title.startsWith("[COMPLETED]"));
    assert.ok(!balePayloads[0].title.includes("[OPEN TASK]"));
  });

  it("normalizes half-transitioned TASK_DELIVERY item before Bale retry so 0 [OPEN TASK] cards are sent", async () => {
    invalidateQueueIdleCache();
    let queueDoc = {
      items: [{
        canonicalId: "TASK:MR-HALF-MIGRATED-01",
        discussionNumber: 135,
        discussionUrl: "https://github.com/orgs/WORLD-OF-METARANG/discussions/135",
        sheetRow: 120,
        status: "PUBLISHED",
        bale_notified: false,
        categorySlug: "tasks",
        eventKind: "TASK_DELIVERY",
        badgePrefix: "OPEN TASK",
        uid: "MR-HALF-MIGRATED-01",
        targetRepo: "task-hub",
        finalXp: 961,
        titleEn: "[OPEN TASK] MR-HALF-MIGRATED-01: Half transitioned task",
        titleFa: "[MR-HALF-MIGRATED-01] تسک نیمه‌تغییریافته",
      }],
    };
    const sent = [];
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main",
      BALE_ROUTER: { async notifyMediaPackage(p) { sent.push(p); return { ok: true, sent: 1 }; } },
    };
    const helpers = {
      async getRepoFile() { return { sha: "s1", text: JSON.stringify(queueDoc) }; },
      async putRepoFile(_e, _r, _p, content) { queueDoc = JSON.parse(content); return { ok: true }; },
    };
    const res = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(res.status, "BALE_MEDIA_CARD_RETRIED");
    assert.equal(sent.length, 1);
    assert.equal(sent[0].category_slug, "task-deliveries");
    assert.equal(sent[0].badge_prefix, "COMPLETED");
    assert.ok(sent[0].title.startsWith("[COMPLETED]") && !sent[0].title.includes("[OPEN TASK]"));
    assert.equal(queueDoc.items[0].categorySlug, "task-deliveries");
    assert.equal(queueDoc.items[0].bale_notified, true);
    assert.equal(normalizeCompletedTaskLifecycleState(queueDoc.items[0]).changed, false);
  });
});
