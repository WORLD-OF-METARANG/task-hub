import { describe, it } from "node:test";
import assert from "node:assert/strict";
import workerMod, { handleGithubWebhook } from "../src/index.js";
import { processNextQueuedDiscussionTick } from "../src/staged-publication-queue.js";
import { runMediaCronTick } from "../src/media-discussions.js";

const SECRET = "unit-test-kv-shield-secret";

async function signWebhook(rawBody) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(SECRET),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(rawBody));
  const hex = [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return `sha256=${hex}`;
}

describe("MR-KV-SHIELD-01: Zero-KV Routine Webhook & Cron Idle Shield", () => {
  it("short-circuits check_run, status, push, and failed workflow_run with 0 GitHub API, 0 Bale RPC, and 0 KV calls", async () => {
    const origFetch = globalThis.fetch;
    let fetchCalls = 0;
    let baleCalls = 0;
    globalThis.fetch = async () => {
      fetchCalls += 1;
      throw new Error("Unexpected outbound fetch on routine ignored webhook");
    };
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      GITHUB_WEBHOOK_SECRET: SECRET,
      BALE_ROUTER: {
        async notifyRepo() {
          baleCalls += 1;
        },
      },
    };
    try {
      const cases = [
        ["check_run", { action: "completed", repository: { name: "web-nextjs" } }],
        ["status", { state: "success", repository: { name: "web-nextjs" } }],
        ["push", { ref: "refs/heads/feat/readme", repository: { name: "web-nextjs" } }],
        ["workflow_run", { action: "completed", workflow_run: { conclusion: "failure" }, repository: { name: "web-nextjs" } }],
      ];
      for (let i = 0; i < cases.length; i += 1) {
        const [evt, bodyObj] = cases[i];
        const raw = JSON.stringify(bodyObj);
        const req = new Request("https://gov.metarang.com/api/github-webhook", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-GitHub-Event": evt,
            "X-GitHub-Delivery": `kv-shield-routine-${i}`,
            "X-Hub-Signature-256": await signWebhook(raw),
          },
          body: raw,
        });
        const res = await handleGithubWebhook(req, env, { waitUntil() {} });
        assert.equal(res.status, 202);
        const data = await res.json();
        assert.equal(data.ignored, true);
        assert.equal(data.status, "ignored_zero_kv");
        assert.equal(data.kv_writes, 0);
        assert.equal(data.kv_lists, 0);
      }
      assert.equal(fetchCalls, 0);
      assert.equal(baleCalls, 0);
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("caches empty publication queue via ETag/SHA in processNextQueuedDiscussionTick with 0 mutations", async () => {
    delete globalThis.__METARANG_QUEUE_CRON_CACHE;
    let probeCount = 0;
    let graphqlCalls = 0;
    let putCalls = 0;
    const helpers = {
      async getRepoFileIfChanged(_env, _repo, _path, _branch, etag) {
        probeCount += 1;
        if (etag === '"etag-empty-1"') {
          return { notModified: true, etag };
        }
        return {
          notModified: false,
          etag: '"etag-empty-1"',
          sha: "sha-empty-1",
          text: JSON.stringify({ items: [{ canonicalId: "A1", status: "PUBLISHED" }] }),
        };
      },
      async ghGraphQL() {
        graphqlCalls += 1;
        return {};
      },
      async putRepoFile() {
        putCalls += 1;
        return {};
      },
    };
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };

    const tick1 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick1.ok, true);
    assert.equal(tick1.status, "QUEUE_EMPTY_ALL_PUBLISHED");
    assert.equal(tick1.kv_writes, 0);

    const tick2 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(tick2.ok, true);
    assert.equal(tick2.status, "QUEUE_EMPTY_CACHED_IDLE");
    assert.equal(tick2.cached, true);
    assert.equal(probeCount, 2);
    assert.equal(graphqlCalls, 0);
    assert.equal(putCalls, 0);
  });

  it("skips live discussion updates and commits in runMediaCronTick when snapshot digest is unchanged", async () => {
    const completions = [];
    const expectedSnapshot = JSON.stringify({ ranked: [], mediaStatuses: [] });
    let graphqlCalls = 0;
    let putCalls = 0;
    const files = {
      "metarang-media:config/discussion-categories.json": JSON.stringify({
        repository_id: "R_1",
        categories: { "specialist-rankings": "C_1", "active-media-status": "C_2" },
      }),
      "metarang-media:archives/state.json": JSON.stringify({
        live_threads: { specialist_rankings_id: "D_1", active_media_status_id: "D_2" },
        activity_events: {},
        last_archive_hash: expectedSnapshot,
      }),
      "metarang-media:config/scoring-weights.json": JSON.stringify({ weights: {} }),
      "metarang-media:config/media-channels.json": JSON.stringify({ channels: [] }),
      "task-hub:ledger/verified-completions.json": JSON.stringify({ completions }),
    };
    const helpers = {
      async getRepoFile(_env, repo, p) {
        const key = `${repo}:${p}`;
        return { sha: "sha-1", text: files[key] };
      },
      async ghGraphQL() {
        graphqlCalls += 1;
        return {};
      },
      async putRepoFile() {
        putCalls += 1;
        return {};
      },
    };
    const res = await runMediaCronTick({ HUB_REPO: "task-hub", HUB_BRANCH: "main" }, helpers);
    assert.equal(res.ok, true);
    assert.equal(res.status, "MEDIA_SNAPSHOT_UNCHANGED_IDLE");
    assert.equal(graphqlCalls, 0);
    assert.equal(putCalls, 0);
    assert.ok(typeof workerMod.scheduled === "function");
  });
});
