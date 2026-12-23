import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  ARBITRATION_CHECK_NAME,
  evaluateFiveVaultArbitration,
  runPullRequestArbitration,
} from "../src/arbitration-council.js";
import {
  formatHubIssueRef,
  buildCanonicalDeliveryId,
  normalizeDiscussionTitleParts,
  renderBilingualDiscussionPayload,
  processNextQueuedDiscussionTick,
  enqueueStagedMediaDiscussionItem,
  syncCompletedTaskToDiscussionsQueue,
  invalidateQueueIdleCache,
} from "../src/staged-publication-queue.js";

describe("MR-ARBITRATION-GATE-AND-MEDIA-FIX-01: 5-Vault Arbitration Council, Veto & Media Queue Fixes", () => {
  it("approves clean human PR with 5/5 arbiters, auto-populates labels & assignee, publishes check run & APPROVE review", async () => {
    const apiCalls = [];
    const baleCalls = [];
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyArbitrationVerdict(p) {
          baleCalls.push(p);
          return { ok: true };
        },
      },
    };
    const helpers = {
      async ghFetch(_env, endpoint, init) {
        const body = init?.body ? JSON.parse(init.body) : null;
        apiCalls.push({ endpoint, method: init?.method || "GET", body });
        if (endpoint.includes("/commits/") && endpoint.includes("/check-runs")) {
          return {
            check_runs: [
              { name: "auto-ci / ci-summary-gate", status: "completed", conclusion: "success" },
              { name: "security-gate / security-summary-gate", status: "completed", conclusion: "success" },
            ],
          };
        }
        if (endpoint.endsWith("/check-runs")) return { id: 9001 };
        if (endpoint.endsWith("/reviews")) return { id: 7001 };
        return { ok: true };
      },
    };

    const payload = {
      action: "opened",
      repository: { name: "task-hub" },
      pull_request: {
        number: 115,
        title: "feat(governance): add 5-vault arbitration council",
        body: "- **Task-UID:** `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01`\n- **Linked Issue:** Refs WORLD-OF-METARANG/task-hub#120\n- **Citizen-ID:** `HM-2000001`",
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/pull/115",
        head: { sha: "abcdef1234567890abcdef1234567890abcdef12" },
        user: { login: "hosseinqadiri", type: "User" },
        labels: [],
        assignees: [],
      },
    };

    const res = await runPullRequestArbitration(env, payload, helpers, {
      repoRegistry: { repositories: [{ name: "task-hub", science_branch: "governance-task-ledger" }] },
      files: [{ filename: "worker/src/arbitration-council.js", status: "added", additions: 140, deletions: 0, patch: "+export function ok() {}" }],
      concurrentOverlaps: [],
    });

    assert.equal(res.ok, true);
    assert.equal(res.verdict, "APPROVE");
    assert.equal(res.approvedCount, 5);
    assert.equal(res.vetoCount, 0);
    assert.equal(res.check_run_id, 9001);
    assert.equal(res.review_submitted?.event, "APPROVE");
    assert.deepEqual(res.metadata_applied.assignees_added, ["hosseinqadiri"]);
    assert.ok(res.metadata_applied.labels_added.includes("domain:devops"));
    assert.ok(res.metadata_applied.labels_added.includes("target:task-hub"));
    assert.equal(baleCalls.length, 0);

    const checkRunCall = apiCalls.find((c) => c.endpoint === "/repos/WORLD-OF-METARANG/task-hub/check-runs");
    assert.ok(checkRunCall);
    assert.equal(checkRunCall.body.name, ARBITRATION_CHECK_NAME);
    assert.equal(checkRunCall.body.conclusion, "success");

    const reviewCall = apiCalls.find((c) => c.endpoint === "/repos/WORLD-OF-METARANG/task-hub/pulls/115/reviews");
    assert.ok(reviewCall);
    assert.equal(reviewCall.body.event, "APPROVE");
  });

  it("casts VETO on single-arbiter stability/test deletion or concurrent overlap, fails check run, submits REQUEST_CHANGES & alerts Bale", async () => {
    const apiCalls = [];
    const baleCalls = [];
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyArbitrationVerdict(p) {
          baleCalls.push(p);
          return { ok: true };
        },
      },
    };
    const helpers = {
      async ghFetch(_env, endpoint, init) {
        const body = init?.body ? JSON.parse(init.body) : null;
        apiCalls.push({ endpoint, method: init?.method || "GET", body });
        if (endpoint.endsWith("/check-runs")) return { id: 9002 };
        if (endpoint.endsWith("/reviews")) return { id: 7002 };
        return { ok: true };
      },
    };

    const payload = {
      action: "synchronize",
      repository: { name: "task-hub" },
      pull_request: {
        number: 121,
        title: "refactor(worker): remove tests",
        body: "- **Task-UID:** `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01`\n- **Linked Issue:** Refs WORLD-OF-METARANG/task-hub#120\n- **Citizen-ID:** `HM-2000001`",
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/pull/121",
        head: { sha: "1111111111111111111111111111111111111111" },
        user: { login: "hosseinqadiri", type: "User" },
        labels: [{ name: "domain:devops" }],
        assignees: [{ login: "hosseinqadiri" }],
      },
    };

    const res = await runPullRequestArbitration(env, payload, helpers, {
      repoRegistry: { repositories: [{ name: "task-hub", science_branch: "governance-task-ledger" }] },
      files: [{ filename: "worker/tests/kv-shield.test.mjs", status: "removed", additions: 0, deletions: 120, patch: "" }],
      concurrentOverlaps: [{ prNumber: 115, files: ["worker/src/index.js"] }],
    });

    assert.equal(res.ok, true);
    assert.equal(res.verdict, "VETO");
    assert.ok(res.vetoArbiters.includes("arbiter:audit-engine"));
    assert.ok(res.vetoArbiters.includes("arbiter:task-hub"));
    assert.equal(res.review_submitted?.event, "REQUEST_CHANGES");
    assert.equal(res.bale_veto_notified, true);
    assert.equal(baleCalls.length, 1);
    assert.equal(baleCalls[0].verdict, "VETO");

    const checkRunCall = apiCalls.find((c) => c.endpoint === "/repos/WORLD-OF-METARANG/task-hub/check-runs");
    assert.equal(checkRunCall.body.conclusion, "failure");

    // Also test executive-specs-docs monotonic METARANG-DOC-REV downgrade VETO
    const docDowngrade = evaluateFiveVaultArbitration({
      repo: "web-nextjs",
      prTitle: "docs(readme): stale branch overwrite",
      prBody: "- Task-UID: `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01`\n- Refs WORLD-OF-METARANG/task-hub#120",
      isBot: false,
      files: [
        {
          filename: "README.md",
          status: "modified",
          patch: "-<!-- METARANG-DOC-REV: 2026-12-20T20:00:00Z | aaa1111 -->\n+<!-- METARANG-DOC-REV: 2026-12-18T10:00:00Z | old0000 -->",
        },
      ],
    });
    assert.equal(docDowngrade.verdict, "VETO");
    assert.ok(docDowngrade.vetoArbiters.includes("arbiter:executive-specs-docs"));
  });

  it("immediately invalidates queue idle ETag/SHA cache on enqueue while keeping 0 idle writes when unchanged", async () => {
    invalidateQueueIdleCache();
    let version = 1;
    let queueDoc = {
      schema_version: "2.4.0",
      total_events: 1,
      items: [
        {
          canonicalId: "TASK:MR-PREV-01",
          sheetRow: 125,
          status: "PUBLISHED",
          discussionNumber: 140,
          badgePrefix: "COMPLETED",
          uid: "MR-PREV-01",
          targetRepo: "task-hub",
        },
      ],
    };
    const seenEtags = [];

    const helpers = {
      async getRepoFileIfChanged(_env, _repo, _path, _branch, etag) {
        seenEtags.push(etag);
        const currentEtag = `"etag-v${version}"`;
        if (etag && etag === currentEtag) {
          return { notModified: true, etag: currentEtag };
        }
        return {
          notModified: false,
          etag: currentEtag,
          sha: `sha-v${version}`,
          text: JSON.stringify(queueDoc),
        };
      },
      async getRepoFile(_env, repo, p) {
        if (repo === "metarang-media" && p === "config/discussion-categories.json") {
          return { sha: "cat-1", text: JSON.stringify({ repository_id: "R_1", categories: { tasks: "C_T", "task-deliveries": "C_D", news: "C_N" } }) };
        }
        return { sha: `sha-v${version}`, text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, _repo, _path, content) {
        queueDoc = JSON.parse(content);
        version += 1;
        return { ok: true };
      },
      async ghGraphQL() {
        return { createDiscussion: { discussion: { id: "D_142", number: 142, url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/142" } } };
      },
      async ghFetch() {
        return { ok: true };
      },
    };
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };

    // 1. First tick sees empty queue and caches ETag/SHA
    const t1 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(t1.status, "QUEUE_EMPTY_ALL_PUBLISHED");
    // 2. Second tick returns QUEUE_EMPTY_CACHED_IDLE with 0 writes
    const t2 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(t2.status, "QUEUE_EMPTY_CACHED_IDLE");
    assert.equal(t2.cached, true);
    assert.equal(t2.kv_writes, 0);

    // 3. New enqueue immediately invalidates idle cache
    const enq = await enqueueStagedMediaDiscussionItem(env, helpers, {
      canonicalId: "TASK:MR-NEW-TEST-01",
      uid: "MR-NEW-TEST-01",
      targetRepo: "task-hub",
      titleEn: "[OPEN TASK] MR-NEW-TEST-01: Cache Invalidation Test",
      titleFa: "[MR-NEW-TEST-01] تست ابطال کش صف رسانه",
      baseScore: 1000,
    });
    assert.equal(enq.ok, true);
    assert.equal(enq.sheetRow, 3);

    // 4. Next tick MUST NOT send stale etag and MUST publish immediately
    const t3 = await processNextQueuedDiscussionTick(env, helpers);
    assert.equal(t3.ok, true);
    assert.equal(t3.published, "TASK:MR-NEW-TEST-01");
    assert.equal(seenEtags[2], "");
  });

  it("emits distinct DELIVERY:<repo>:<uid>:PR-<num> keys on multi-repo wave merges, eliminates duplicate title prefixes & enforces # in Hub refs", async () => {
    invalidateQueueIdleCache();
    let queueDoc = {
      schema_version: "2.4.0",
      total_events: 1,
      items: [
        {
          canonicalId: "TASK:MR-README-PARITY-FIX-01",
          discussionNumber: 140,
          sheetRow: 125,
          status: "PUBLISHED",
          badgePrefix: "COMPLETED",
          eventKind: "TASK_DELIVERY",
          categorySlug: "task-deliveries",
          uid: "MR-README-PARITY-FIX-01",
          targetRepo: "ci-actions",
          prUrls: ["https://github.com/WORLD-OF-METARANG/ci-actions/pull/20"],
          titleEn: "[COMPLETED] MR-README-PARITY-FIX-01: [COMPLETED] MR-README-PARITY-FIX-01: Standardize 7-lang README",
          titleFa: "[تکمیل‌شده] [MR-README-PARITY-FIX-01] استانداردسازی هدر ۷ زبانه",
          sourceUrl: "https://github.com/WORLD-OF-METARANG/ci-actions/pull/20",
        },
      ],
    };

    let updatedDiscussionTitle = "";
    const helpers = {
      async getRepoFile() {
        return { sha: "sha-wave-1", text: JSON.stringify(queueDoc) };
      },
      async putRepoFile(_env, _repo, _path, content) {
        queueDoc = JSON.parse(content);
        return { ok: true };
      },
      async ghGraphQL(_env, query, vars) {
        if (query.includes("discussion(number:")) {
          return { repository: { discussion: { id: "D_140" } } };
        }
        updatedDiscussionTitle = vars.title;
        return { updateDiscussion: { discussion: { id: "D_140", number: 140, url: "https://github.com/orgs/WORLD-OF-METARANG/discussions/140" } } };
      },
    };

    const res = await syncCompletedTaskToDiscussionsQueue(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
      helpers,
      {
        taskUid: "MR-README-PARITY-FIX-01",
        repoSlug: "security-http3-api",
        prNumber: 7,
        activityTitle: "[COMPLETED] MR-README-PARITY-FIX-01: docs(i18n-readme): standardize 7-lang Schema.org header",
        githubLogin: "hosseinqadiri",
        citizenId: "HM-2000001",
        baseScore: 500,
        qExec: 1.24,
        finalXp: 620,
        prUrl: "https://github.com/WORLD-OF-METARANG/security-http3-api/pull/7",
        scienceBranch: "devops-cybersecurity",
        forcePerRepoDelivery: true,
        forceDiscussionEdit: true,
      }
    );

    assert.equal(res.ok, true);
    assert.equal(res.deliveryCanonicalId, "DELIVERY:security-http3-api:MR-README-PARITY-FIX-01:PR-7");
    assert.equal(queueDoc.items.length, 2);
    const deliveryRow = queueDoc.items.find((x) => x.canonicalId === "DELIVERY:security-http3-api:MR-README-PARITY-FIX-01:PR-7");
    assert.ok(deliveryRow);
    assert.equal(deliveryRow.status, "QUEUED");

    // Verify Discussion title NEVER duplicates [COMPLETED] MR-README-PARITY-FIX-01:
    assert.ok(updatedDiscussionTitle.startsWith("[COMPLETED] MR-README-PARITY-FIX-01: "));
    assert.equal(updatedDiscussionTitle.split("[COMPLETED]").length - 1, 1);
    assert.equal(updatedDiscussionTitle.split("MR-README-PARITY-FIX-01:").length - 1, 1);

    // Verify normalizeDiscussionTitleParts on double-prefixed [OPEN TASK] title
    const norm = normalizeDiscussionTitleParts(
      "[OPEN TASK] MR-README-PARITY-FIX-01: [OPEN TASK] MR-README-PARITY-FIX-01: Fix Schema.org header",
      "[MR-README-PARITY-FIX-01] اصلاح هدر Schema.org",
      "OPEN TASK",
      "MR-README-PARITY-FIX-01"
    );
    assert.equal(norm.fullDiscussionTitle.split("[OPEN TASK]").length - 1, 1);
    assert.equal(norm.fullDiscussionTitle.split("MR-README-PARITY-FIX-01:").length - 1, 1);

    // Verify renderBilingualDiscussionPayload never duplicates prefix
    const rendered = renderBilingualDiscussionPayload(deliveryRow);
    assert.equal(rendered.title.split("[COMPLETED]").length - 1, 1);
    assert.equal(rendered.title.split("MR-README-PARITY-FIX-01:").length - 1, 1);

    // Verify canonical delivery ID and Hub ref always include '#'
    assert.equal(
      buildCanonicalDeliveryId("WORLD-OF-METARANG/web-nextjs", "mr-docs-01", 246),
      "DELIVERY:web-nextjs:MR-DOCS-01:PR-246"
    );
    assert.equal(formatHubIssueRef(120), "Refs WORLD-OF-METARANG/task-hub#120");
    assert.equal(formatHubIssueRef(114, "Closes"), "Closes WORLD-OF-METARANG/task-hub#114");
  });
});
