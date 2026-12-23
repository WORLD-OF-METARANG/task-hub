import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import workerMod, {
  handleGithubWebhook,
  getRepoFile,
  getRepoFileIfChanged,
  updateJsonRepoFileWithRetry,
} from "../src/index.js";
import {
  isTooLargeContentsError,
  resolveBlobViaGitTree,
  shouldFastPruneTaskHubEvent,
  appendSkipCi,
  slimQueueDocForOperationalWrite,
} from "../src/github-ledger-io.js";
import { processNextQueuedDiscussionTick, invalidateQueueIdleCache } from "../src/staged-publication-queue.js";
import { handleMediaWebhookEvent, isMediaRelevantWebhookEvent } from "../src/media-discussions.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const INDEX_SRC = fs.readFileSync(path.resolve(__dirname, "../src/index.js"), "utf8");

describe("MR-AUTON-W1-CF-BURN-AND-LEDGER-RESCUE — >1 MiB Blob Fallback, Cascade Breaker & 409 Concurrency", () => {
  it("recovers from HTTP 403 too_large in getRepoFile & getRepoFileIfChanged via Git Trees + /git/blobs/{sha}", async () => {
    const bigPayload = JSON.stringify({
      schema_version: "2.0",
      total_events: 291,
      items: [{ canonicalId: "TASK:BIG-BLOB", status: "PUBLISHED" }],
    });
    const bigB64 = Buffer.from(bigPayload, "utf8").toString("base64");
    const calls = [];

    const mockGhFetch = async (_env, endpoint) => {
      calls.push(endpoint);
      if (endpoint.includes("/git/trees/main%3Aledger")) {
        return {
          tree: [
            { path: "discussions-publication-queue.json", type: "blob", sha: "blobsha427mib" },
            { path: "historical-deliveries.json", type: "blob", sha: "blobsha231mib" },
            { path: "historical-tasks-catalog.json", type: "blob", sha: "blobsha360mib" },
          ],
        };
      }
      if (endpoint.includes("/git/blobs/blobsha427mib")) {
        return { sha: "blobsha427mib", encoding: "base64", content: bigB64 };
      }
      throw new Error(`Unexpected endpoint: ${endpoint}`);
    };

    assert.equal(isTooLargeContentsError(403, '{"errors":[{"code":"too_large"}]}'), true);
    assert.equal(isTooLargeContentsError(new Error("GitHub API 403: This API returns blobs up to 1 MB in size")), true);
    assert.equal(isTooLargeContentsError(404, "Not Found"), false);

    const resolved = await resolveBlobViaGitTree(
      { GITHUB_ORG: "WORLD-OF-METARANG" },
      mockGhFetch,
      "task-hub",
      "ledger/discussions-publication-queue.json",
      "main"
    );
    assert.equal(resolved.sha, "blobsha427mib");
    assert.equal(Buffer.from(resolved.content, "base64").toString("utf8"), bigPayload);
    assert.ok(calls.some((u) => u.includes("/git/trees/main%3Aledger")));
    assert.ok(calls.some((u) => u.includes("/git/blobs/blobsha427mib")));

    // End-to-end getRepoFile & getRepoFileIfChanged with mocked fetch returning 403 too_large on /contents/
    const origFetch = globalThis.fetch;
    globalThis.fetch = async (url) => {
      const s = String(url);
      if (s.includes("/contents/ledger/discussions-publication-queue.json")) {
        return new Response(
          JSON.stringify({
            message: "This API returns blobs up to 1 MB in size.",
            errors: [{ resource: "Blob", field: "data", code: "too_large" }],
          }),
          { status: 403, headers: { "Content-Type": "application/json" } }
        );
      }
      if (s.includes("/git/trees/main%3Aledger")) {
        return new Response(
          JSON.stringify({ tree: [{ path: "discussions-publication-queue.json", type: "blob", sha: "blobsha427mib" }] }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (s.includes("/git/blobs/blobsha427mib")) {
        return new Response(
          JSON.stringify({ sha: "blobsha427mib", encoding: "base64", content: bigB64 }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify({ token: "ghs_mock", expires_at: "2099-01-01T00:00:00Z" }), { status: 200 });
    };

    const env = { GITHUB_ORG: "WORLD-OF-METARANG", GITHUB_TOKEN: "ghs_test_token" };
    try {
      const f1 = await getRepoFile(env, "task-hub", "ledger/discussions-publication-queue.json", "main");
      assert.equal(f1.sha, "blobsha427mib");
      assert.equal(f1.fetchedVia, "git_blob_fallback");
      assert.equal(JSON.parse(f1.text).total_events, 291);

      const f2 = await getRepoFileIfChanged(env, "task-hub", "ledger/discussions-publication-queue.json", "main", "");
      assert.equal(f2.notModified, false);
      assert.equal(f2.sha, "blobsha427mib");
      assert.equal(f2.fetchedVia, "git_blob_fallback");
      assert.equal(JSON.parse(f2.text).total_events, 291);
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("retries bounded HTTP 409 conflicts via updateJsonRepoFileWithRetry without losing concurrent writes", async () => {
    let shaVersion = 1;
    let stored = { tasks: [{ task_uid: "MR-EXISTING" }] };
    let putAttempts = 0;

    const io = {
      async getRepoFile() {
        return { sha: `sha-v${shaVersion}`, text: JSON.stringify(stored) };
      },
      async putRepoFile(_env, _repo, _path, text, _msg, _branch, sha) {
        putAttempts += 1;
        if (putAttempts === 1) {
          shaVersion += 1;
          stored.tasks.push({ task_uid: "MR-CONCURRENT" });
          throw new Error(`GitHub API 409 Conflict: ${sha} does not match sha-v${shaVersion}`);
        }
        assert.equal(sha, `sha-v${shaVersion}`);
        stored = JSON.parse(text);
        shaVersion += 1;
        return { content: { sha: `sha-v${shaVersion}` } };
      },
    };

    const res = await updateJsonRepoFileWithRetry({ GITHUB_ORG: "WORLD-OF-METARANG" }, io, {
      repo: "task-hub",
      path: "ledger/tasks-index.json",
      commitMessage: "chore(ledger): upsert MR-NEW",
      mutate(doc) {
        doc.tasks.push({ task_uid: "MR-NEW" });
        return { doc };
      },
    });
    assert.equal(res.attempts, 2);
    assert.deepEqual(
      stored.tasks.map((t) => t.task_uid),
      ["MR-EXISTING", "MR-CONCURRENT", "MR-NEW"]
    );
  });

  it("prevents duplicate Discussion creation on 409 claim race, checks existing org Discussions, appends [skip ci], and slims writes", async () => {
    invalidateQueueIdleCache();
    const words400En = Array.from({ length: 390 }, (_, i) => `telemetry_guard_${i}`).join(" ");
    const words400Fa = Array.from({ length: 390 }, (_, i) => `معماری_پایش_${i}`).join(" ");
    let currentSha = "sha-1";
    let storedDoc = {
      schema_version: "2.0",
      items: [
        {
          canonicalId: "TASK:MR-AUTON-RACE-01",
          categorySlug: "task-deliveries",
          eventKind: "TASK_DELIVERY",
          badgePrefix: "COMPLETED",
          uid: "MR-AUTON-RACE-01",
          targetRepo: "task-hub",
          titleEn: "Race Safe Discussion Publish",
          titleFa: "انتشار امن دیسکاشن",
          summaryEn: words400En,
          summaryFa: words400Fa,
          issueBody: "TRANSIENT_RAW_SCRATCH_SHOULD_BE_STRIPPED",
          status: "QUEUED",
          sheetRow: 292,
        },
      ],
    };

    const commitMessages = [];
    const writtenBodies = [];
    let createDiscussionCalls = 0;
    let firstClaimConflictInjected = false;

    const helpers = {
      async getRepoFile(_env, repo) {
        if (repo === "metarang-media") {
          return { sha: "cat-1", text: JSON.stringify({ repository_id: "R_1", categories: { "task-deliveries": "CAT_1" } }) };
        }
        return { sha: currentSha, text: JSON.stringify(storedDoc) };
      },
      async putRepoFile(_env, _repo, _path, content, message, _branch, sha) {
        if (!firstClaimConflictInjected) {
          firstClaimConflictInjected = true;
          currentSha = "sha-2";
          throw new Error(`GitHub API 409 Conflict: ${sha} does not match sha-2`);
        }
        commitMessages.push(message);
        writtenBodies.push(content);
        storedDoc = JSON.parse(content);
        currentSha = `sha-${commitMessages.length + 2}`;
        return { content: { sha: currentSha } };
      },
      async ghGraphQL(_env, query) {
        if (query.includes("createDiscussion")) {
          createDiscussionCalls += 1;
          return {
            createDiscussion: {
              discussion: {
                id: "D_999",
                number: 999,
                url: "https://github.com/WORLD-OF-METARANG/metarang-media/discussions/999",
              },
            },
          };
        }
        return { repository: { discussions: { nodes: [] } } };
      },
      async ghFetch() {
        return { ok: true };
      },
    };

    const out = await processNextQueuedDiscussionTick({ GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" }, helpers);
    assert.equal(out.ok, true);
    assert.equal(createDiscussionCalls, 1, "Must create Discussion strictly once after winning 409-safe claim lock");
    assert.equal(commitMessages.length, 2, "Expected 1 claim commit + 1 publish commit");
    for (const msg of commitMessages) {
      assert.ok(msg.includes("[skip ci]"), `Automated media-queue commit missing [skip ci]: ${msg}`);
    }
    assert.equal(storedDoc.items[0].status, "PUBLISHED");
    assert.equal(storedDoc.items[0].issueBody, undefined, "Transient scratch issueBody must be stripped by slimQueueDocForOperationalWrite");
    assert.ok(!writtenBodies[1].includes("\n  "), "Operational write must use compact JSON without indentation bloat");

    // Verify slim helper & skip-ci helper directly
    assert.equal(appendSkipCi("chore(media-queue): test"), "chore(media-queue): test [skip ci]");
    assert.equal(appendSkipCi("chore(media-queue): test [skip ci]"), "chore(media-queue): test [skip ci]");
    const slimmed = JSON.parse(slimQueueDocForOperationalWrite({ items: [{ canonicalId: "X", prBody: "huge", bale_notified: true, bale_last_error: "old" }] }));
    assert.equal(slimmed.items[0].prBody, undefined);
    assert.equal(slimmed.items[0].bale_last_error, undefined);
  });

  it("enforces 03:00 UTC single-tick guard (minute < 10), removes dead syncCoreCallerAcrossOrg, and short-circuits non-media webhooks", async () => {
    assert.ok(!INDEX_SRC.includes("syncCoreCallerAcrossOrg"), "Dead syncCoreCallerAcrossOrg must be deleted from index.js");
    assert.ok(INDEX_SRC.includes("now.getUTCHours() === 3 && now.getUTCMinutes() < 10"), "03:00 UTC cron must run strictly once (minute < 10)");
    assert.ok(!INDEX_SRC.includes("now.getUTCMinutes() < 30"), "Old 3x minute < 30 cron window must be removed");

    // Short-circuit media-discussions.js before loadMediaConfig (0 GitHub GETs) on routine issues webhooks
    let getFileCalls = 0;
    const mockHelpers = {
      async getRepoFile() {
        getFileCalls += 1;
        throw new Error("Should NOT call loadMediaConfig for non-media issues webhook");
      },
    };
    const rOpened = await handleMediaWebhookEvent(
      "issues",
      { action: "opened", repository: { name: "web-nextjs" }, sender: { login: "hosseinqadiri" }, issue: { number: 1 } },
      { HUB_REPO: "task-hub" },
      mockHelpers
    );
    const rRoutineLabel = await handleMediaWebhookEvent(
      "issues",
      { action: "labeled", label: { name: "stage:in-progress" }, repository: { name: "task-hub" }, sender: { login: "hosseinqadiri" } },
      { HUB_REPO: "task-hub" },
      mockHelpers
    );
    assert.equal(rOpened, null);
    assert.equal(rRoutineLabel, null);
    assert.equal(getFileCalls, 0, "Routine issues events must trigger 0 loadMediaConfig GitHub GETs");
    assert.equal(isMediaRelevantWebhookEvent("issues", { action: "labeled", label: { name: "status:approved" } }), true);

    // Early 202 allowlist fast-exit on workflow_job & page_build
    assert.equal(shouldFastPruneTaskHubEvent("workflow_job"), true);
    assert.equal(shouldFastPruneTaskHubEvent("page_build"), true);
    assert.equal(shouldFastPruneTaskHubEvent("pull_request"), false);
    const req = new Request("https://gov.metarang.com/api/github-webhook", {
      method: "POST",
      headers: { "X-GitHub-Event": "workflow_job", "X-GitHub-Delivery": "w1-prune-job" },
      body: "{}",
    });
    const res = await handleGithubWebhook(req, { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" }, { waitUntil() {} });
    assert.equal(res.status, 202);
    const data = await res.json();
    assert.equal(data.ignored, true);
    assert.equal(data.reason, "event_pruned");
  });
});
