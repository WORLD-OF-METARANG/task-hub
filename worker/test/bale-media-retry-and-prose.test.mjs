import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  buildAutoLongformBilingualProse,
  enqueueStagedMediaDiscussionItem,
  processNextQueuedDiscussionTick,
  invalidateQueueIdleCache,
  invalidateActiveRepoCountCache,
  resolveActiveRepoCount,
  toPersianDigits,
} from "../src/staged-publication-queue.js";
import { runMediaCronTick } from "../src/media-discussions.js";

describe("MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01: Post-Reset Media Retry Recovery & Dynamic N-Repo Prose", () => {
  it("tracks bale_notified=false on 429 outage and retries on next cron tick without creating a duplicate GitHub Discussion", async () => {
    invalidateQueueIdleCache();
    invalidateActiveRepoCountCache();

    const longEn = Array.from({ length: 380 }, (_, i) => `engineering${i}`).join(" ");
    const longFa = Array.from({ length: 380 }, (_, i) => `معماری${i}`).join(" ");

    let queueDoc = {
      schema_version: "2.5.0",
      total_events: 1,
      items: [
        {
          canonicalId: "TASK:MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01",
          discussionNumber: null,
          sheetRow: 130,
          status: "QUEUED",
          bale_notified: false,
          categorySlug: "tasks",
          eventKind: "TASK_REGISTERED",
          badgePrefix: "OPEN TASK",
          uid: "MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01",
          targetRepo: "github-bale-router",
          titleEn: "SafeKV Shield & Dynamic 3-Bot Bale UI",
          titleFa: "سپر SafeKV و رابط کاربری تعاملی ۳ ربات بله",
          summaryEn: longEn,
          summaryFa: longFa,
          baseScore: 1800,
          hubIssueNumber: 122,
        },
      ],
    };

    let createDiscussionCalls = 0;
    let baleDispatchCalls = 0;
    let simulateOutage = true;

    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyMediaPackage(payload) {
          baleDispatchCalls += 1;
          if (simulateOutage) {
            const err = new Error("Cloudflare KV quota exceeded (HTTP 429)");
            err.status = 429;
            throw err;
          }
          return { ok: true, discussion_number: payload.discussion_number, canonical_id: payload.canonical_id };
        },
      },
    };

    const helpers = {
      async getRepoFile(_env, repo, filePath) {
        if (repo === "metarang-media" && filePath === "config/discussion-categories.json") {
          return { sha: "cat-sha", text: JSON.stringify({ repository_id: "R_MEDIA", categories: { tasks: "CAT_TASKS", news: "CAT_NEWS" } }) };
        }
        if (filePath === "schema/repo-registry.json") {
          return { sha: "reg-sha", text: JSON.stringify({ total_repositories: 42, repositories: Array.from({ length: 42 }, (_, i) => ({ name: `repo-${i}`, migration_status: "active" })) }) };
        }
        return { sha: "q-sha-1", text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, _repo, _path, content) {
        queueDoc = JSON.parse(content);
        return { ok: true };
      },
      async ghGraphQL() {
        createDiscussionCalls += 1;
        return {
          createDiscussion: {
            discussion: {
              id: "D_145",
              number: 145,
              url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/145",
            },
          },
        };
      },
      async ghFetch() {
        return { ok: true };
      },
    };

    // Tick 1 (during outage/429): Discussion #145 succeeds, Bale fails -> status=PUBLISHED, bale_notified=false
    const tick1 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick1.ok, true);
    assert.equal(tick1.published, "TASK:MR-BALE-DYNAMIC-UI-AND-KV-FAILSAFE-01");
    assert.equal(tick1.bale_notified, false);
    assert.equal(createDiscussionCalls, 1);
    assert.equal(baleDispatchCalls, 1);
    assert.equal(queueDoc.items[0].status, "PUBLISHED");
    assert.equal(queueDoc.items[0].bale_notified, false);
    assert.ok(String(queueDoc.items[0].bale_last_error || "").includes("429"));

    // Tick 2 (after recovery): retries Bale media card ONLY, flipping bale_notified false -> true with ZERO duplicate Discussions!
    simulateOutage = false;
    const tick2 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick2.ok, true);
    assert.equal(tick2.status, "BALE_MEDIA_CARD_RETRIED");
    assert.equal(tick2.bale_notified, true);
    assert.equal(tick2.duplicate_discussion_created, false);
    assert.equal(createDiscussionCalls, 1, "Must NEVER create a duplicate GitHub Discussion during Bale retry recovery");
    assert.equal(baleDispatchCalls, 2);
    assert.equal(queueDoc.items[0].status, "PUBLISHED");
    assert.equal(queueDoc.items[0].bale_notified, true);
    assert.ok(queueDoc.items[0].bale_notified_at);

    // Tick 3: queue is now completely idle (no duplicate retries)
    const tick3 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick3.ok, true);
    assert.equal(tick3.status, "QUEUE_EMPTY_ALL_PUBLISHED");
    assert.equal(createDiscussionCalls, 1);
    assert.equal(baleDispatchCalls, 2);
  });

  it("renders dynamic N-repo counts from schema/repo-registry.json and clean top-level Epic phrasing when task_uid === epic_uid", async () => {
    invalidateActiveRepoCountCache();

    const mockRegistry = {
      total_repositories: 43,
      repositories: [
        ...Array.from({ length: 43 }, (_, i) => ({ name: `active-repo-${i}`, migration_status: "active" })),
        { name: "legacy-archived", migration_status: "archived" },
      ],
    };

    let storedQueue = { items: [] };
    let capturedRankBody = "";
    const helpers = {
      bypassRepoCountCache: true,
      async getRepoFile(_env, repo, filePath) {
        if (filePath === "schema/repo-registry.json") {
          return { sha: "reg-43", text: JSON.stringify(mockRegistry) };
        }
        if (filePath === "ledger/discussions-publication-queue.json") {
          return { sha: "q-1", text: JSON.stringify(storedQueue) };
        }
        if (repo === "metarang-media" && filePath === "config/discussion-categories.json") {
          return { sha: "c1", text: JSON.stringify({ repository_id: "R1", categories: { "specialist-rankings": "C1", "active-media-status": "C2" } }) };
        }
        if (repo === "metarang-media" && filePath === "archives/state.json") {
          return { sha: "s1", text: JSON.stringify({ activity_events: {}, live_threads: { specialist_rankings_id: "D1", active_media_status_id: "D2" }, last_archive_hash: "old-hash" }) };
        }
        if (repo === "metarang-media" && filePath === "config/scoring-weights.json") {
          return { sha: "w1", text: JSON.stringify({ weights: {} }) };
        }
        if (repo === "metarang-media" && filePath === "config/media-channels.json") {
          return { sha: "ch1", text: JSON.stringify({ channels: [] }) };
        }
        if (filePath === "ledger/verified-completions.json") {
          return { sha: "vc1", text: JSON.stringify({ completions: [] }) };
        }
        return { sha: "x", text: "{}" };
      },
      async putRepoFile(_env, _repo, filePath, content) {
        if (filePath === "ledger/discussions-publication-queue.json") {
          storedQueue = JSON.parse(content);
        }
        return { ok: true };
      },
      async ghGraphQL(_env, _mutation, vars) {
        if (vars?.id === "D1") capturedRankBody = vars.body;
        return { updateDiscussion: { discussion: { id: vars?.id || "D1", url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/1" } } };
      },
    };

    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };
    const dynamicCount = await resolveActiveRepoCount(env, helpers);
    assert.equal(dynamicCount, 43);
    assert.equal(toPersianDigits(43), "۴۳");

    // 1. Top-level Epic (task_uid === epic_uid): clean Epic phrasing, zero `زیرمجموعه اپیک <SELF>`, dynamic 43-repo prose
    await enqueueStagedMediaDiscussionItem(env, helpers, {
      canonicalId: "TASK:EP-ORG-PROJECTS-PORTAL-00",
      uid: "EP-ORG-PROJECTS-PORTAL-00",
      epicUid: "EP-ORG-PROJECTS-PORTAL-00",
      targetRepo: "task-hub",
      titleEn: "Org Projects Portal Automation & Explorer",
      titleFa: "اتوماسیون پرتال پروژه‌های سازمان",
      baseScore: 1800,
    });

    const epicItem = storedQueue.items[0];
    assert.equal(epicItem.bale_notified, false);
    assert.ok(epicItem.summaryEn.includes("43-repository WORLD-OF-METARANG ecosystem"));
    assert.ok(!epicItem.summaryEn.includes("40-repository"));
    assert.ok(!epicItem.summaryEn.includes("39-repository"));
    assert.ok(epicItem.summaryEn.includes("Top-level Epic `EP-ORG-PROJECTS-PORTAL-00`"));
    assert.ok(!epicItem.summaryEn.includes("Task `EP-ORG-PROJECTS-PORTAL-00` (Epic `EP-ORG-PROJECTS-PORTAL-00`"));

    assert.ok(epicItem.summaryFa.includes("اکوسیستم ۴۳ مخزنی"));
    assert.ok(epicItem.summaryFa.includes("زیست‌بوم ۴۳ مخزنی"));
    assert.ok(!epicItem.summaryFa.includes("زیست‌بوم چهل مخزنی"));
    assert.ok(epicItem.summaryFa.includes("اپیک کلان `EP-ORG-PROJECTS-PORTAL-00`"));
    assert.ok(!epicItem.summaryFa.includes("زیرمجموعه اپیک `EP-ORG-PROJECTS-PORTAL-00`"));

    // 2. Child task (task_uid !== epic_uid) still renders parent Epic linkage properly
    const childProse = buildAutoLongformBilingualProse({
      uid: "MR-CHILD-TASK-01",
      epicUid: "EP-INFRA-00",
      targetRepo: "github-bale-router",
      activeRepoCount: 43,
      titleEn: "Child Task Verification",
      titleFa: "تست تسک زیرمجموعه",
    });
    assert.ok(childProse.proseEn.includes("Task `MR-CHILD-TASK-01` (Epic `EP-INFRA-00`"));
    assert.ok(childProse.proseFa.includes("زیرمجموعه اپیک `EP-INFRA-00`"));

    // 3. runMediaCronTick uses dynamic 43-repo Persian count instead of hardcoded `۳۹ مخزن`
    await runMediaCronTick(env, helpers);
    assert.ok(capturedRankBody.includes("۴۳ مخزن"), "Expected dynamic ۴۳ مخزن in specialist rankings body");
    assert.ok(!capturedRankBody.includes("۳۹ مخزن"), "Hardcoded ۳۹ مخزن must be eliminated");
  });
});
