import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import {
  ARBITRATION_CHECK_NAME,
  evaluateFiveVaultArbitration,
  runPullRequestArbitration,
  clearArbitrationRetryCache,
  buildArbitrationDedupKey,
  hasMatchingSameShaArbitrationBox,
} from "../src/arbitration-council.js";

describe("MR-ARB-CHRONOLOGICAL-BILINGUAL-01: Append-Only Chronological Bilingual Arbitration Boxes & Same-SHA Retry Guard", () => {
  beforeEach(() => {
    clearArbitrationRetryCache();
  });

  function createMockGitHubHarness({ failReviews = false } = {}) {
    const apiCalls = [];
    const reviews = [];
    const comments = [
      // Pre-existing independent bot comment (must NEVER be patched, edited, or consolidated)
      {
        id: 1001,
        user: { login: "github-actions[bot]" },
        body: "<!-- METARANG-AI-REVIEW -->\n### 🤖 گزارش گیت هوشمند انطباق تسک — Gemini AI Spec Gate (✅ PASS)",
      },
    ];
    const baleCalls = [];

    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyArbitrationVerdict(payload) {
          baleCalls.push(payload);
          return { ok: true };
        },
      },
    };

    const helpers = {
      async ghFetch(_env, endpoint, init = {}) {
        const method = String(init.method || "GET").toUpperCase();
        const body = init.body ? JSON.parse(init.body) : null;
        apiCalls.push({ endpoint, method, body });

        if (method === "GET" && endpoint.includes("/pulls/") && endpoint.includes("/reviews")) {
          return [...reviews];
        }
        if (method === "GET" && endpoint.includes("/issues/") && endpoint.includes("/comments")) {
          return [...comments];
        }
        if (method === "POST" && endpoint.endsWith("/reviews")) {
          if (failReviews) {
            throw new Error("GitHub API 422: Can not request changes on your own pull request");
          }
          const rec = { id: 5000 + reviews.length + 1, ...body };
          reviews.push(rec);
          return rec;
        }
        if (method === "POST" && endpoint.endsWith("/comments")) {
          const rec = { id: 6000 + comments.length + 1, ...body };
          comments.push(rec);
          return rec;
        }
        if (method === "POST" && endpoint.endsWith("/check-runs")) {
          return { id: 9000 + apiCalls.length };
        }
        return { ok: true };
      },
    };

    return { env, helpers, apiCalls, reviews, comments, baleCalls };
  }

  it("(a,b,c) posts Box #1 on SHA-1, deduplicates duplicate webhook retry on SHA-1 (warm + cold restart), and appends Box #2 on SHA-2 with 0 PATCH calls", async () => {
    const harness = createMockGitHubHarness();
    const sha1 = "11111111aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    const sha2 = "22222222bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";

    const makePayload = (sha, action = "opened") => ({
      action,
      repository: { name: "core-microservices" },
      pull_request: {
        number: 252,
        title: "chore(deps): bump google.golang.org/grpc from 1.83.2 to 1.86.0 in /services/features-service",
        body: "Bumps google.golang.org/grpc from 1.83.2 to 1.86.0.",
        html_url: "https://github.com/WORLD-OF-METARANG/core-microservices/pull/252",
        head: { sha, ref: "dependabot/go_modules/services/features-service/google.golang.org/grpc-1.86.0" },
        user: { login: "dependabot[bot]", type: "Bot" },
        labels: [{ name: "dependencies" }, { name: "go" }],
        assignees: [],
      },
    });

    // (a) Commit SHA-1 posts Box #1 (VETO due to overlap with PR #242)
    const r1 = await runPullRequestArbitration(harness.env, makePayload(sha1, "opened"), harness.helpers, {
      repoRegistry: { repositories: [{ name: "core-microservices", science_branch: "backend-microservices" }] },
      files: [
        { filename: "services/features-service/go.mod", status: "modified", additions: 2, deletions: 2, patch: "" },
        { filename: "services/features-service/go.sum", status: "modified", additions: 4, deletions: 4, patch: "" },
      ],
      concurrentOverlaps: [{ prNumber: 242, files: ["services/features-service/go.mod", "services/features-service/go.sum"] }],
      evaluatedAt: "2026-12-21T08:30:00Z",
    });

    assert.equal(r1.ok, true);
    assert.equal(r1.verdict, "VETO");
    assert.equal(r1.duplicate_retry_skipped, false);
    assert.equal(r1.timeline_post.channel, "pr_comment");
    assert.equal(harness.comments.length, 2); // 1 existing github-actions[bot] + Box #1
    const box1Snapshot = harness.comments[1].body;
    assert.ok(box1Snapshot.includes("⛔ وتوی شورای داوری حاکمیتی — توقف ادغام | Governance Arbitration VETO — Merge Blocked"));
    assert.ok(box1Snapshot.includes("11111111"));
    assert.ok(box1Snapshot.includes("2026-12-21T08:30:00Z"));
    assert.equal(harness.baleCalls.length, 1);

    // (b-1) Duplicate webhook delivery on exact same SHA-1 (warm in-memory guard) -> NO double-post
    const r1RetryWarm = await runPullRequestArbitration(harness.env, makePayload(sha1, "opened"), harness.helpers, {
      repoRegistry: { repositories: [{ name: "core-microservices", science_branch: "backend-microservices" }] },
      files: [{ filename: "services/features-service/go.mod", status: "modified", additions: 2, deletions: 2, patch: "" }],
      concurrentOverlaps: [{ prNumber: 242, files: ["services/features-service/go.mod"] }],
      evaluatedAt: "2026-12-21T08:30:05Z",
    });
    assert.equal(r1RetryWarm.duplicate_retry_skipped, true);
    assert.equal(r1RetryWarm.timeline_post.channel, "skipped_same_sha_retry");
    assert.equal(harness.comments.length, 2);
    assert.equal(harness.baleCalls.length, 1);

    // (b-2) Duplicate webhook delivery on exact same SHA-1 AFTER cold isolate restart -> timeline marker guard prevents double-post
    clearArbitrationRetryCache();
    const r1RetryCold = await runPullRequestArbitration(harness.env, makePayload(sha1, "opened"), harness.helpers, {
      repoRegistry: { repositories: [{ name: "core-microservices", science_branch: "backend-microservices" }] },
      files: [{ filename: "services/features-service/go.mod", status: "modified", additions: 2, deletions: 2, patch: "" }],
      concurrentOverlaps: [{ prNumber: 242, files: ["services/features-service/go.mod"] }],
      evaluatedAt: "2026-12-21T08:31:00Z",
    });
    assert.equal(r1RetryCold.duplicate_retry_skipped, true);
    assert.equal(harness.comments.length, 2);

    // (c) New commit SHA-2 pushed after PR #242 overlap resolved -> appends fresh chronological Box #2, leaves Box #1 untouched, 0 PATCH calls
    const r2 = await runPullRequestArbitration(harness.env, makePayload(sha2, "synchronize"), harness.helpers, {
      repoRegistry: { repositories: [{ name: "core-microservices", science_branch: "backend-microservices" }] },
      files: [
        { filename: "services/features-service/go.mod", status: "modified", additions: 2, deletions: 2, patch: "" },
        { filename: "services/features-service/go.sum", status: "modified", additions: 4, deletions: 4, patch: "" },
      ],
      concurrentOverlaps: [],
      evaluatedAt: "2026-12-21T09:15:00Z",
    });

    assert.equal(r2.ok, true);
    assert.equal(r2.verdict, "APPROVE");
    assert.equal(r2.approvedCount, 5);
    assert.equal(r2.duplicate_retry_skipped, false);
    assert.equal(r2.timeline_post.channel, "pr_comment");
    assert.equal(harness.comments.length, 3); // 1 github-actions[bot] + Box #1 + Box #2

    // Verify Box #1 and pre-existing github-actions[bot] comment are 100% unedited
    assert.equal(harness.comments[0].user.login, "github-actions[bot]");
    assert.equal(harness.comments[1].body, box1Snapshot);
    assert.ok(harness.comments[2].body.includes("✅ تأیید اجماع شورای داوری حاکمیتی (۵/۵) | Governance Arbitration Quorum Approved"));
    assert.ok(harness.comments[2].body.includes("22222222"));
    assert.ok(harness.comments[2].body.includes("2026-12-21T09:15:00Z"));

    // Verify ZERO PATCH/PUT calls to edit comments or reviews anywhere in API call log
    const patchCalls = harness.apiCalls.filter((c) => c.method === "PATCH" || c.method === "PUT");
    assert.equal(patchCalls.length, 0);
  });

  it("falls back to chronological bilingual PR comment when GitHub rejects self-authored PR REQUEST_CHANGES review", async () => {
    const harness = createMockGitHubHarness({ failReviews: true });
    const sha = "33333333cccccccccccccccccccccccccccccccc";
    const payload = {
      action: "opened",
      repository: { name: "task-hub" },
      pull_request: {
        number: 130,
        title: "fix(worker): tweak arbitration",
        body: "- **Task-UID:** `MR-ARB-CHRONOLOGICAL-BILINGUAL-01`\n- **Linked Issue:** Refs WORLD-OF-METARANG/task-hub#129",
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/pull/130",
        head: { sha, ref: "fix/arb-tweak" },
        user: { login: "hosseinqadiri", type: "User" },
        labels: ["bug"],
        assignees: [{ login: "hosseinqadiri" }],
      },
    };

    const res = await runPullRequestArbitration(harness.env, payload, harness.helpers, {
      repoRegistry: { repositories: [{ name: "task-hub", science_branch: "governance-task-ledger" }] },
      files: [{ filename: "worker/src/arbitration-council.js", status: "modified", additions: 5, deletions: 1, patch: "+// change" }],
      concurrentOverlaps: [],
      evaluatedAt: "2026-12-21T09:30:00Z",
    });

    assert.equal(res.verdict, "VETO");
    assert.ok(res.vetoArbiters.includes("arbiter:audit-engine"));
    assert.equal(res.timeline_post.channel, "pr_comment_fallback");
    assert.equal(harness.comments.length, 2);
    assert.ok(harness.comments[1].body.includes("🛠️ علت دقیق وتو و راهنمای رفع (فارسی + English Remediation Guide)"));
    assert.ok(harness.comments[1].body.includes("AUD-04"));
    assert.equal(harness.apiCalls.filter((c) => c.method === "PATCH").length, 0);
  });

  it("(d) renders standardized bilingual (FA + EN) 5-arbiter table, metadata, and VETO remediation guide accurately", () => {
    const vetoEval = evaluateFiveVaultArbitration({
      repo: "core-microservices",
      prNumber: 250,
      prTitle: "fix(auth): update oauth handler",
      prBody: "- **Task-UID:** `MR-AUTH-01`\n- **Linked Issue:** Refs WORLD-OF-METARANG/task-hub#129",
      prHeadRef: "fix/oauth-handler",
      headSha: "ce7001dfd3fb1202261e8ce0b072387a5d9c2e0e",
      evaluatedAt: "2026-12-21T08:45:00Z",
      prLabels: ["bug"],
      isBot: false,
      files: [
        { filename: "services/auth-service/go.mod", status: "modified", additions: 1, deletions: 1, patch: "" },
        { filename: "services/auth-service/internal/service/oauth.go", status: "modified", additions: 10, deletions: 2, patch: "+// fix" },
      ],
      concurrentOverlaps: [{ prNumber: 242, files: ["services/auth-service/go.mod"] }],
    });

    assert.equal(vetoEval.checkName, ARBITRATION_CHECK_NAME);
    assert.equal(vetoEval.verdict, "VETO");
    assert.equal(vetoEval.approvedCount, 3);
    assert.equal(vetoEval.vetoCount, 2);
    assert.ok(vetoEval.summaryMarkdown.includes("⛔ وتوی شورای داوری حاکمیتی — توقف ادغام | Governance Arbitration VETO — Merge Blocked"));
    assert.ok(vetoEval.summaryMarkdown.includes("`ce7001df`"));
    assert.ok(vetoEval.summaryMarkdown.includes("`2026-12-21T08:45:00Z`"));
    assert.ok(vetoEval.summaryMarkdown.includes("`MR-AUTH-01`"));
    assert.ok(
      vetoEval.summaryMarkdown.includes(
        "| داور / Arbiter | رأی / Verdict | کد قانون و شواهد فایل / Rule & File Evidence | شرح دوزبانه (فارسی + English) |"
      )
    );
    // All 5 arbiters present in table
    for (const id of [
      "arbiter:task-hub",
      "arbiter:ci-actions",
      "arbiter:repo-topology-code-graph",
      "arbiter:audit-engine",
      "arbiter:executive-specs-docs",
    ]) {
      assert.ok(vetoEval.summaryMarkdown.includes(`| \`${id}\` |`), `missing arbiter row ${id}`);
    }
    // Dedicated bilingual remediation guide
    assert.ok(vetoEval.summaryMarkdown.includes("#### 🛠️ علت دقیق وتو و راهنمای رفع (فارسی + English Remediation Guide)"));
    assert.ok(vetoEval.summaryMarkdown.includes("TH-04"));
    assert.ok(vetoEval.summaryMarkdown.includes("AUD-04"));
    assert.ok(vetoEval.summaryMarkdown.includes("علت وتو (فارسی):"));
    assert.ok(vetoEval.summaryMarkdown.includes("Veto Cause (English):"));
    assert.ok(vetoEval.summaryMarkdown.includes("راهنمای رفع (فارسی):"));
    assert.ok(vetoEval.summaryMarkdown.includes("Remediation Steps (English):"));

    // Verify marker detection utility
    assert.equal(
      hasMatchingSameShaArbitrationBox([vetoEval.summaryMarkdown], {
        repo: "core-microservices",
        prNumber: 250,
        headSha: "ce7001dfd3fb1202261e8ce0b072387a5d9c2e0e",
        evaluationKind: "arbitration-quorum",
      }),
      true
    );
    assert.equal(
      buildArbitrationDedupKey({
        repo: "WORLD-OF-METARANG/core-microservices",
        prNumber: 250,
        headSha: "CE7001DF",
        evaluationKind: "arbitration-quorum",
      }),
      "core-microservices#250@ce7001df:arbitration-quorum"
    );
  });
});
