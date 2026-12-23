import { describe, it } from "node:test";
import assert from "node:assert/strict";

import {
  clearArbitrationRetryCache,
  evaluateFiveVaultArbitration,
  runPullRequestArbitration,
  handlePullRequestClosedUnblockQueue,
  resolveTh04PriorityLease,
  buildDependabotMaintTaskUid,
} from "../src/arbitration-council.js";

function createMockGithubHarness() {
  const state = {
    calls: [],
    commentPatchCalls: 0,
    commentsByPr: new Map(),
    reviewsByPr: new Map(),
    closedPrs: [],
    updateBranchCalls: [],
    createdIssues: [],
    subIssueAttachments: [],
    hubIssues: [],
    consumerOpenPrs: {},
    checkRunsBySha: {},
  };

  const helpers = {
    async getRepoFile(_env, repo, path) {
      if (repo === "task-hub" && path === "schema/repo-registry.json") {
        return { text: JSON.stringify({ repositories: [{ name: "core-microservices", science_branch: "backend-distributed" }] }) };
      }
      if (repo === "repo-topology" && path === "topology/edges.json") {
        return { text: JSON.stringify({ edges: [{ source: "web-nextjs", target: "core-microservices", relation_type: "consumes_api" }] }) };
      }
      throw new Error(`File not found: ${repo}/${path}`);
    },
    async ghFetch(_env, endpoint, options = {}) {
      const method = String(options.method || "GET").toUpperCase();
      const body = options.body ? JSON.parse(options.body) : null;
      state.calls.push({ method, endpoint, body });

      if (method === "PATCH" && (endpoint.includes("/comments/") || endpoint.includes("/reviews/"))) {
        state.commentPatchCalls += 1;
      }

      if (method === "GET" && endpoint.includes("/pulls/") && endpoint.includes("/reviews")) {
        const m = endpoint.match(/\/pulls\/(\d+)\/reviews/);
        return state.reviewsByPr.get(Number(m?.[1])) || [];
      }
      if (method === "GET" && endpoint.includes("/issues/") && endpoint.includes("/comments")) {
        const m = endpoint.match(/\/issues\/(\d+)\/comments/);
        return state.commentsByPr.get(Number(m?.[1])) || [];
      }
      if (method === "POST" && endpoint.endsWith("/comments")) {
        const m = endpoint.match(/\/issues\/(\d+)\/comments/);
        const prNum = Number(m?.[1]);
        const list = state.commentsByPr.get(prNum) || [];
        const created = { id: 8000 + list.length + 1, body: body?.body || "" };
        list.push(created);
        state.commentsByPr.set(prNum, list);
        return created;
      }
      if (method === "POST" && endpoint.endsWith("/reviews")) {
        const m = endpoint.match(/\/pulls\/(\d+)\/reviews/);
        const prNum = Number(m?.[1]);
        const list = state.reviewsByPr.get(prNum) || [];
        const created = { id: 7000 + list.length + 1, body: body?.body || "", event: body?.event };
        list.push(created);
        state.reviewsByPr.set(prNum, list);
        return created;
      }
      if (method === "PATCH" && /\/pulls\/\d+$/.test(endpoint)) {
        const m = endpoint.match(/\/pulls\/(\d+)$/);
        state.closedPrs.push({ prNumber: Number(m?.[1]), body });
        return { number: Number(m?.[1]), state: body?.state || "closed" };
      }
      if (method === "PUT" && endpoint.endsWith("/update-branch")) {
        const m = endpoint.match(/\/pulls\/(\d+)\/update-branch/);
        state.updateBranchCalls.push({ prNumber: Number(m?.[1]), body });
        return { message: "Updating pull request branch." };
      }
      if (method === "GET" && endpoint.includes("/repos/WORLD-OF-METARANG/task-hub/issues")) {
        return [...state.hubIssues];
      }
      if (method === "GET" && /\/repos\/WORLD-OF-METARANG\/[^/]+\/issues\?state=open/.test(endpoint)) {
        return [];
      }
      if (method === "POST" && /\/repos\/WORLD-OF-METARANG\/[^/]+\/issues$/.test(endpoint)) {
        const repo = endpoint.split("/")[3];
        const num = 500 + state.createdIssues.length + 1;
        const created = {
          id: 90000 + num,
          number: num,
          repo,
          title: body?.title || "",
          body: body?.body || "",
          html_url: `https://github.com/WORLD-OF-METARANG/${repo}/issues/${num}`,
        };
        state.createdIssues.push(created);
        if (repo === "task-hub") state.hubIssues.push(created);
        return created;
      }
      if (method === "POST" && endpoint.endsWith("/sub_issues")) {
        state.subIssueAttachments.push({ endpoint, sub_issue_id: body?.sub_issue_id });
        return { ok: true };
      }
      if (method === "GET" && /\/repos\/WORLD-OF-METARANG\/([^/]+)\/pulls\?state=open/.test(endpoint)) {
        const repo = endpoint.split("/")[3];
        return state.consumerOpenPrs[repo] || [];
      }
      if (method === "GET" && endpoint.includes("/check-runs")) {
        const m = endpoint.match(/\/commits\/([^/]+)\/check-runs/);
        return { check_runs: state.checkRunsBySha[m?.[1]] || [] };
      }
      if (method === "POST" && endpoint.endsWith("/check-runs")) {
        return { id: 6001 };
      }
      return { ok: true };
    },
    async notifyBale() {
      return { ok: true };
    },
  };

  return {
    env: { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
    helpers,
    state,
  };
}

describe("MR-STAGE1: TH-04 Priority-Lease, Auto-Unblock & Cross-Repo Consumer Arbiters", () => {
  it("grants single TH-04 LEASE-HOLDER approval to #1 PR, queues follower, auto-supersedes PR #24, and auto-unblocks on pull_request.closed with 0 comment PATCHes", async () => {
    clearArbitrationRetryCache();
    const harness = createMockGithubHarness();

    // 1. PR #24 stale staging overlap vs MR-FIX PR #33 -> auto-supersedes #24 and approves #33
    const pr33Payload = {
      action: "opened",
      repository: { name: "sso-web" },
      pull_request: {
        number: 33,
        title: "fix(ci): harden metarang-core.yml (MR-FIX-SSOWEB-SEC-SW-05)",
        body: "- **Task-UID:** `MR-FIX-SSOWEB-SEC-SW-05`\n- **Closes:** Closes WORLD-OF-METARANG/sso-web#32\n- **Citizen-ID:** `HM-2000001`",
        head: { sha: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", ref: "fix/sec-sw-05" },
        user: { login: "hosseinqadiri", type: "User" },
        labels: [{ name: "tier:L4-architect" }],
        assignees: [{ login: "hosseinqadiri" }],
      },
    };
    const r33 = await runPullRequestArbitration(harness.env, pr33Payload, harness.helpers, {
      files: [{ filename: ".github/workflows/metarang-core.yml", status: "modified", additions: 4, deletions: 1, patch: "+    needs: [governance, security-gate]" }],
      concurrentOverlaps: [
        {
          prNumber: 24,
          title: "Promote staging to main",
          body: "",
          author: "hosseinqadiri",
          isBot: false,
          files: [".github/workflows/metarang-core.yml"],
        },
      ],
    });
    assert.equal(r33.verdict, "APPROVE");
    assert.equal(r33.superseded_closed.length, 1);
    assert.equal(r33.superseded_closed[0].prNumber, 24);
    assert.equal(r33.superseded_closed[0].closed, true);
    assert.equal(harness.state.commentPatchCalls, 0);

    // 2. Concurrent Dependabot PRs #249 & #250 vs Human PR #242 on services/auth-service/go.mod
    const lease242 = resolveTh04PriorityLease(
      {
        prNumber: 242,
        title: "fix(auth): allow multiple OAuth return URLs",
        body: "- Task-UID: `MR-FIX-AUTH-242`\n- Refs WORLD-OF-METARANG/task-hub#139",
        author: "abbasajorlou1371",
        isBot: false,
      },
      [
        { prNumber: 249, title: "chore(deps): bump crypto", author: "dependabot[bot]", isBot: true, isDependabot: true, files: ["services/auth-service/go.mod"] },
        { prNumber: 250, title: "chore(deps): bump grpc", author: "dependabot[bot]", isBot: true, isDependabot: true, files: ["services/auth-service/go.mod"] },
      ]
    );
    assert.equal(lease242.status, "LEASE_HOLDER");
    assert.equal(lease242.leaseHolderPr, 242);

    const dep249Eval = evaluateFiveVaultArbitration({
      repo: "core-microservices",
      prNumber: 249,
      prTitle: "chore(deps): bump golang.org/x/crypto",
      prBody: "Bumps crypto",
      prAuthor: "dependabot[bot]",
      prHeadRef: "dependabot/go_modules/services/auth-service/crypto",
      headSha: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      isBot: true,
      isDependabot: true,
      files: [{ filename: "services/auth-service/go.mod", status: "modified", additions: 1, deletions: 1, patch: "" }],
      concurrentOverlaps: [
        { prNumber: 242, title: "fix(auth): OAuth", body: "- Task-UID: `MR-FIX-AUTH-242`", author: "abbasajorlou1371", isBot: false, files: ["services/auth-service/go.mod"] },
      ],
    });
    assert.equal(dep249Eval.verdict, "VETO");
    assert.equal(dep249Eval.autoBoundMaintUid, buildDependabotMaintTaskUid("core-microservices"));
    assert.equal(dep249Eval.th04Lease.status, "QUEUED_BEHIND_LEASE_HOLDER");
    assert.equal(dep249Eval.th04Lease.leaseHolderPr, 242);

    // 3. Post-Merge Automatic Unblock on pull_request.closed (merged=true) for #242:
    //    - Human queued PR #245 gets PUT /update-branch + promoted to APPROVE
    //    - Dependabot queued PR #249 gets `@dependabot rebase` comment + promoted to APPROVE
    const unblockRes = await handlePullRequestClosedUnblockQueue(
      harness.env,
      {
        action: "closed",
        repository: { name: "core-microservices" },
        pull_request: { number: 242, merged: true },
      },
      harness.helpers,
      {
        openPrs: [
          {
            number: 245,
            title: "feat(auth): add telemetry",
            body: "- **Task-UID:** `MR-TELEMETRY-245`\n- Refs WORLD-OF-METARANG/task-hub#139",
            head: { sha: "cccccccccccccccccccccccccccccccccccccccc", ref: "feat/telemetry" },
            user: { login: "hosseinqadiri", type: "User" },
            labels: [{ name: "arbitration:veto" }],
            assignees: [{ login: "hosseinqadiri" }],
          },
          {
            number: 249,
            title: "chore(deps): bump golang.org/x/crypto",
            body: "Bumps crypto",
            head: { sha: "dddddddddddddddddddddddddddddddddddddddd", ref: "dependabot/go_modules/services/auth-service/crypto" },
            user: { login: "dependabot[bot]", type: "Bot" },
            labels: [{ name: "arbitration:veto" }],
            assignees: [],
          },
        ],
        filesByPr: {
          245: [{ filename: "services/auth-service/go.mod", status: "modified", additions: 1, deletions: 0, patch: "" }],
          249: [{ filename: "services/auth-service/go.mod", status: "modified", additions: 1, deletions: 1, patch: "" }],
        },
        overlapsByPr: {
          245: [{ prNumber: 249, title: "chore(deps): bump crypto", author: "dependabot[bot]", isBot: true, isDependabot: true, files: ["services/auth-service/go.mod"] }],
          249: [],
        },
      }
    );

    assert.equal(unblockRes.ok, true);
    assert.equal(unblockRes.unblocked_count, 2);
    assert.equal(unblockRes.unblocked[0].pr_number, 245);
    assert.equal(unblockRes.unblocked[0].branch_action, "update_branch");
    assert.equal(unblockRes.unblocked[0].new_verdict, "DEFERRED_TO_SYNCHRONIZE");
    assert.equal(unblockRes.unblocked[0].deferred_to_synchronize, true);
    assert.equal(unblockRes.unblocked[1].pr_number, 249);
    assert.equal(unblockRes.unblocked[1].branch_action, "dependabot_rebase");
    assert.equal(unblockRes.unblocked[1].new_verdict, "DEFERRED_TO_SYNCHRONIZE");
    assert.equal(unblockRes.unblocked[1].deferred_to_synchronize, true);
    assert.equal(harness.state.updateBranchCalls.length, 1);
    assert.equal(harness.state.updateBranchCalls[0].prNumber, 245);
    assert.equal(harness.state.commentPatchCalls, 0);
  });

  it("triggers arbiter:consumer:web-nextjs VETO on breaking core-microservices endpoint change, idempotently creates [MR-SYNC-...], and unlocks LOCKSTEP_READY once companion PR is green", async () => {
    clearArbitrationRetryCache();
    const harness = createMockGithubHarness();

    const breakingFiles = [
      {
        filename: "services/citizen-service/routes/profile.go",
        status: "modified",
        additions: 4,
        deletions: 4,
        patch: [
          '-r.GET("/api/v1/citizens/profile", h.GetProfile)',
          '+r.GET("/api/v2/citizens/me", h.GetProfile)',
          '-  FullName string `json:"full_name"`',
          '+  DisplayName string `json:"display_name"`',
        ].join("\n"),
      },
      {
        filename: "services/citizen-service/routes/profile_test.go",
        status: "modified",
        additions: 12,
        deletions: 2,
        patch: "+func TestGetProfileV2(t *testing.T) {}",
      },
    ];

    const prPayload = {
      action: "opened",
      repository: { name: "core-microservices" },
      pull_request: {
        number: 265,
        title: "fix(api): migrate citizen profile endpoint to v2",
        body: "- **Task-UID:** `MR-API-V2-265`\n- Refs WORLD-OF-METARANG/task-hub#139\n- **Citizen-ID:** `HM-2000001`",
        head: { sha: "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", ref: "fix/api-v2-profile" },
        user: { login: "hosseinqadiri", type: "User" },
        labels: [{ name: "bug" }],
        assignees: [{ login: "hosseinqadiri" }],
      },
    };

    // Round 1: No companion PR yet -> VETO by arbiter:consumer:web-nextjs + auto-creates [MR-SYNC-...] issues
    const r1 = await runPullRequestArbitration(harness.env, prPayload, harness.helpers, {
      files: breakingFiles,
      concurrentOverlaps: [],
      impactedConsumers: ["web-nextjs"],
    });

    assert.equal(r1.verdict, "VETO");
    assert.equal(r1.lockstepStatus, "LOCKSTEP_BLOCKED");
    assert.equal(r1.lockstepGroupUid, "LOCKSTEP-COREMICROSERVICES-PR265");
    assert.ok(r1.vetoArbiters.includes("arbiter:consumer:web-nextjs"));
    assert.equal(r1.sync_issues_registered.length, 1);
    assert.equal(r1.sync_issues_registered[0].status, "CREATED_AND_ATTACHED");
    assert.equal(r1.sync_issues_registered[0].syncTaskUid, "MR-SYNC-COREMICROSERVICES-TO-WEBNEXTJS-PR265");
    assert.equal(harness.state.createdIssues.length, 2); // 1 in task-hub + 1 sub-issue in web-nextjs
    assert.equal(harness.state.subIssueAttachments.length, 1);

    // Round 2: New commit SHA while still missing companion PR -> idempotency prevents duplicate [MR-SYNC-...] issues
    const prPayloadSha2 = {
      ...prPayload,
      action: "synchronize",
      pull_request: {
        ...prPayload.pull_request,
        head: { sha: "ffffffffffffffffffffffffffffffffffffffff", ref: "fix/api-v2-profile" },
      },
    };
    const r2 = await runPullRequestArbitration(harness.env, prPayloadSha2, harness.helpers, {
      files: breakingFiles,
      concurrentOverlaps: [],
      impactedConsumers: ["web-nextjs"],
    });
    assert.equal(r2.verdict, "VETO");
    assert.equal(r2.sync_issues_registered[0].status, "ALREADY_REGISTERED");
    assert.equal(harness.state.createdIssues.length, 2); // Zero duplicate issues created!

    // Round 3: Companion PR web-nextjs#270 opens referencing LOCKSTEP-COREMICROSERVICES-PR265 with green CI + cross-repo-contract-health
    harness.state.consumerOpenPrs["web-nextjs"] = [
      {
        number: 270,
        title: "feat(profile): adapt to core-microservices v2 profile endpoint (MR-SYNC-COREMICROSERVICES-TO-WEBNEXTJS-PR265)",
        body: "Lockstep-Group-UID: LOCKSTEP-COREMICROSERVICES-PR265",
        html_url: "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/270",
        head: { sha: "1234567890abcdef1234567890abcdef12345678" },
      },
    ];
    harness.state.checkRunsBySha["1234567890abcdef1234567890abcdef12345678"] = [
      { id: 1, name: "auto-ci / ci-summary-gate", status: "completed", conclusion: "success" },
      { id: 2, name: "cross-repo-contract-health", status: "completed", conclusion: "success" },
    ];
    const prPayloadSha3 = {
      ...prPayload,
      action: "synchronize",
      pull_request: {
        ...prPayload.pull_request,
        head: { sha: "9999999999999999999999999999999999999999", ref: "fix/api-v2-profile" },
      },
    };
    const r3 = await runPullRequestArbitration(harness.env, prPayloadSha3, harness.helpers, {
      files: breakingFiles,
      concurrentOverlaps: [],
      impactedConsumers: ["web-nextjs"],
    });
    assert.equal(r3.verdict, "APPROVE");
    assert.equal(r3.lockstepStatus, "LOCKSTEP_READY");
    assert.equal(r3.approvedCount, 6); // 5 control-plane + arbiter:consumer:web-nextjs
    assert.equal(r3.vetoCount, 0);
    assert.ok(r3.summaryMarkdown.includes("LOCKSTEP_READY"));
    assert.ok(r3.summaryMarkdown.includes("arbiter:consumer:web-nextjs"));
    assert.equal(harness.state.commentPatchCalls, 0);
  });
});
