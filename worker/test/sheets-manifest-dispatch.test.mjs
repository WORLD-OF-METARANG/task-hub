import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  triggerSheetsManifestRefresh,
  resetManifestDispatchCooldownForTests,
} from "../src/sheets-manifest-dispatch.js";
import {
  enqueueStagedMediaDiscussionItem,
  syncCompletedTaskToDiscussionsQueue,
  processNextQueuedDiscussionTick,
  invalidateQueueIdleCache,
} from "../src/staged-publication-queue.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DISPATCH_PATH = "/repos/WORLD-OF-METARANG/task-hub/actions/workflows/refresh-sheets-manifest.yml/dispatches";
const ENV = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main", ACTIVE_REPO_COUNT_OVERRIDE: 41 };

function makeHelpers(state, { withGhFetch = true, throwOnDispatch = false, createDiscOk = true } = {}) {
  const h = {
    async getRepoFile(_env, repo, fp) {
      if (repo === "metarang-media" && fp === "config/discussion-categories.json") {
        return { sha: "c1", text: JSON.stringify({ repository_id: "R1", categories: { tasks: "C_T", "task-deliveries": "C_D", news: "C_N" } }) };
      }
      return { sha: `sha-${state.writes}`, text: JSON.stringify(state.doc) };
    },
    async putRepoFile(_env, _repo, _fp, content, message) {
      state.writes += 1;
      state.messages.push(message);
      state.doc = JSON.parse(content);
      return { ok: true, content: { sha: `sha-${state.writes}` } };
    },
    async ghGraphQL() {
      return createDiscOk
        ? { createDiscussion: { discussion: { id: "D_9", number: 901, url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/901" } } }
        : {};
    },
  };
  if (withGhFetch) {
    h.ghFetch = async (_env, apiPath, init = {}) => {
      if (apiPath === DISPATCH_PATH) {
        if (throwOnDispatch) throw new Error("GitHub Actions 503 Unavailable");
        state.dispatches.push({ path: apiPath, method: init.method, body: JSON.parse(init.body) });
      }
      return { ok: true };
    };
  }
  return h;
}

test("AE-MOD-01 & LF guard: sheets-manifest-dispatch module and test are <= 140 LOC with 0 CRLF", () => {
  for (const rel of ["../src/sheets-manifest-dispatch.js", "./sheets-manifest-dispatch.test.mjs"]) {
    const raw = fs.readFileSync(path.join(__dirname, rel), "utf8");
    assert.equal(raw.includes("\r\n"), false, `${rel} must use strict LF`);
    assert.ok(raw.trimEnd().split("\n").length <= 140, `${rel} must be <= 140 LOC`);
  }
});

test("dispatches on final enqueue/complete/publish writes and emits 0 dispatches on claim-lock, idle ticks, or missing ghFetch", async () => {
  const state = { doc: { schema_version: "2.5.0", items: [] }, writes: 0, messages: [], dispatches: [] };
  const helpers = makeHelpers(state);

  // 1. Enqueue dispatches once; duplicate enqueue skips with 0 dispatches
  resetManifestDispatchCooldownForTests();
  const enq1 = await enqueueStagedMediaDiscussionItem(ENV, helpers, { canonicalId: "TASK:MR-FAST-SYNC-01", uid: "MR-FAST-SYNC-01", titleEn: "Fast Sync", titleFa: "همگام‌سازی سریع" });
  assert.equal(enq1.ok, true);
  assert.equal(state.dispatches.length, 1);
  assert.deepEqual(state.dispatches[0], { path: DISPATCH_PATH, method: "POST", body: { ref: "main", inputs: { reason: "media-queue-enqueue" } } });

  resetManifestDispatchCooldownForTests();
  const enqDup = await enqueueStagedMediaDiscussionItem(ENV, helpers, { canonicalId: "TASK:MR-FAST-SYNC-01", uid: "MR-FAST-SYNC-01" });
  assert.equal(enqDup.skipped, true);
  assert.equal(state.dispatches.length, 1);

  // 2. Intermediate claim-lock write WITHOUT final PUBLISHED commit emits 0 dispatches
  resetManifestDispatchCooldownForTests();
  invalidateQueueIdleCache();
  const failedPub = await processNextQueuedDiscussionTick(ENV, makeHelpers(state, { createDiscOk: false }));
  assert.equal(failedPub.reason, "CREATE_DISCUSSION_FAILED");
  assert.equal(state.dispatches.length, 1, "Intermediate claim-lock write must not trigger manifest dispatch");
  state.doc.items[0].status = "QUEUED";

  // 3. Final PUBLISHED tick dispatches once; subsequent idle ticks emit 0 dispatches
  invalidateQueueIdleCache();
  const pubRes = await processNextQueuedDiscussionTick(ENV, helpers);
  assert.equal(pubRes.ok, true);
  assert.equal(state.dispatches.length, 2);
  assert.equal(state.dispatches[1].body.inputs.reason, "media-queue-discussion-published");

  resetManifestDispatchCooldownForTests();
  const idleRes = await processNextQueuedDiscussionTick(ENV, helpers);
  assert.equal(idleRes.status, "QUEUE_EMPTY_ALL_PUBLISHED");
  assert.equal(state.dispatches.length, 2);

  // 4. Completion sync dispatches once; missing ghFetch helper succeeds cleanly with 0 dispatches
  resetManifestDispatchCooldownForTests();
  const compRes = await syncCompletedTaskToDiscussionsQueue(ENV, helpers, { taskUid: "MR-FAST-SYNC-01", repoSlug: "task-hub", prNumber: 199, finalXp: 500 });
  assert.equal(compRes.ok, true);
  assert.equal(state.dispatches.length, 3);
  assert.equal(state.dispatches[2].body.inputs.reason, "media-queue-task-completed");

  resetManifestDispatchCooldownForTests();
  const noFetchRes = await syncCompletedTaskToDiscussionsQueue(ENV, makeHelpers(state, { withGhFetch: false }), { taskUid: "MR-FAST-SYNC-02", repoSlug: "task-hub", prNumber: 200, finalXp: 400 });
  assert.equal(noFetchRes.ok, true);
  assert.equal(state.dispatches.length, 3);
});

test("enforces 5s isolate cooldown deduplication and fail-open resilience on API throw with 0 KV calls", async () => {
  resetManifestDispatchCooldownForTests();
  const state = { doc: { items: [] }, writes: 0, messages: [], dispatches: [] };
  const helpers = makeHelpers(state);

  const first = await triggerSheetsManifestRefresh(ENV, helpers, { reason: "enqueue:1", nowMs: 10000 });
  const second = await triggerSheetsManifestRefresh(ENV, helpers, { reason: "enqueue:2", nowMs: 12000 });
  const third = await triggerSheetsManifestRefresh(ENV, helpers, { reason: "bad reason / shell $()", nowMs: 16000 });
  assert.equal(first.dispatched, true);
  assert.equal(first.kv_writes, 0);
  assert.equal(second.dispatched, false);
  assert.equal(second.throttled, true);
  assert.equal(third.dispatched, true);
  assert.match(third.reason, /^[A-Za-z0-9._:-]{0,80}$/);
  assert.equal(state.dispatches.length, 2);

  resetManifestDispatchCooldownForTests();
  const warns = [];
  const origWarn = console.warn;
  console.warn = (msg) => warns.push(msg);
  try {
    const failOpen = await triggerSheetsManifestRefresh(ENV, makeHelpers(state, { throwOnDispatch: true }), { reason: "api-outage", nowMs: 30000 });
    assert.equal(failOpen.dispatched, false);
    assert.match(failOpen.error, /503 Unavailable/);
    assert.equal(warns.length, 1);
    assert.equal(JSON.parse(warns[0]).component, "sheets_manifest_dispatch");
  } finally {
    console.warn = origWarn;
  }
});
