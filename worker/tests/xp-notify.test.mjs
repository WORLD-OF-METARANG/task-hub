import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  constantTimeEqualSync,
  signHmacSha256Hex,
  verifyHmacSha256,
  resolveDeveloperLevel,
  resolveRepoScienceBranch,
  buildResumeUrl,
  computeMultiRepoBaseScore,
  computeContributorStats,
  buildXpDeliveryId,
  buildXpAwardPayload,
  dispatchXpAwardNotification,
} from "../src/xp-notify.js";
import workerDefault, { verifyApiKey, verifyGithubSignature, handleGithubWebhook } from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");
const TEST_WEBHOOK_SECRET = "unit-test-taskhub-webhook-key";
const TEST_XP_SECRET = "unit-test-xp-callback-hmac-key";
const TEST_API_KEY = "unit-test-worker-api-key";

function utf8ToB64(str) {
  return Buffer.from(str, "utf8").toString("base64");
}

describe("MR-XP-BALE-NOTIFY-01: Task Hub 11-Field XP Computation, Security & Fallback Dispatch", () => {
  const registry = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/repo-registry.json"), "utf8"));

  it("resolves developer tiers matching scripts/rebuild_ledgers.py thresholds & progress ratios", () => {
    const l1 = resolveDeveloperLevel(600);
    assert.equal(l1.tier_slug, "L1_Pioneer");
    assert.equal(l1.xp_to_next_level, 600);
    assert.equal(l1.progress_ratio, 0.5);

    const l2 = resolveDeveloperLevel(1200);
    assert.equal(l2.tier_slug, "L2_Senior");
    assert.equal(l2.xp_to_next_level, 2800);
    assert.equal(l2.progress_ratio, 0);

    const l3 = resolveDeveloperLevel(7000);
    assert.equal(l3.tier_slug, "L3_Principal");
    assert.equal(l3.xp_to_next_level, 3000);
    assert.equal(l3.progress_ratio, 0.5);

    const l4 = resolveDeveloperLevel(12500.5);
    assert.equal(l4.tier_slug, "L4_Grand_Architect");
    assert.equal(l4.xp_to_next_level, 17499.5);
    assert.equal(l4.next_threshold, 30000);

    const l5 = resolveDeveloperLevel(30000);
    assert.equal(l5.tier_slug, "L5_Distinguished_Architect");
    assert.equal(l5.next_threshold, 75000);

    const l6 = resolveDeveloperLevel(75000);
    assert.equal(l6.tier_slug, "L6_Principal_Fellow");
    assert.equal(l6.next_threshold, 150000);

    const l7 = resolveDeveloperLevel(326269.6);
    assert.equal(l7.tier_slug, "L7_Sovereign_Multiverse_Architect");
    assert.equal(l7.developer_level, "🔱 Sovereign Multiverse Architect / معمار حاکم متاورس");
    assert.equal(l7.xp_to_next_level, 0);
    assert.equal(l7.progress_ratio, 1);
  });

  it("computes multi-repo gamma accurately and excludes all-39-repos & all-40-repos sentinels (SEC-TH-04)", () => {
    const single = computeMultiRepoBaseScore({
      taskBaseScore: 1000,
      matchedTask: { target_repo: "task-hub", shared_repos: "all-40-repos", fanout_mode: "SPLIT_PER_REPO" },
    });
    assert.equal(single.repoCount, 1);
    assert.equal(single.multiRepoGamma, 1.0);
    assert.equal(single.baseScore, 1000);

    const dual = computeMultiRepoBaseScore({
      taskBaseScore: 1600,
      matchedTask: {
        target_repo: "task-hub",
        shared_repos: "WORLD-OF-METARANG/github-bale-router, all-40-repos",
        fanout_mode: "SPLIT_PER_REPO",
      },
    });
    assert.equal(dual.repoCount, 2);
    assert.equal(dual.multiRepoGamma, 1.25);
    assert.equal(dual.baseScore, 1000);

    const capped = computeMultiRepoBaseScore({
      taskBaseScore: 2000,
      matchedTask: {
        target_repo: "task-hub",
        shared_repos: "web-nextjs, app-reactjs, sso-web, map-web, shop-3d-web",
        fanout_mode: "SPLIT_PER_REPO",
      },
    });
    assert.equal(capped.repoCount, 6);
    assert.equal(capped.multiRepoGamma, 2.0);
    assert.equal(capped.baseScore, 666.7);
  });

  it("fixes audit-engine metadata in repo-registry.json and resolves repo science branches", () => {
    const auditEntry = registry.repositories.find((r) => r.name === "audit-engine");
    assert.ok(auditEntry);
    assert.equal(auditEntry.url, "https://github.com/WORLD-OF-METARANG/audit-engine");
    assert.equal(auditEntry.ci_profile, "python");
    assert.equal(resolveRepoScienceBranch("web-nextjs", registry), "frontend-engineering");
    assert.equal(resolveRepoScienceBranch("audit-engine", registry), "devsecops-automation");
  });

  it("computes cumulative total_xp, branch_xp, exact integer delivered_tasks_count, leaderboard rank, and resume URLs", () => {
    const completions = [
      { citizen_id: "HM-2000002", final_score: 5000, science_branch: "backend-distributed" },
      { citizen_id: "HM-2000001", final_score: 1200, science_branch: "devops-cybersecurity" },
      { citizen_id: "HM-2000001", final_score: 2100.5, science_branch: "devops-cybersecurity" },
      { citizen_id: "HM-2000001", final_score: 900, science_branch: "frontend-engineering" },
      { citizen_id: "HM-2000003", final_score: 800, science_branch: "frontend-engineering" },
    ];

    const stats = computeContributorStats(completions, "HM-2000001", "devops-cybersecurity");
    assert.equal(stats.total_xp, 4200.5);
    assert.equal(stats.branch_xp, 3300.5);
    assert.equal(stats.delivered_tasks_count, 3);
    assert.equal(Number.isInteger(stats.delivered_tasks_count), true);
    assert.equal(stats.leaderboard_rank, 2);
    assert.equal(stats.total_contributors, 3);
    assert.equal(stats.tier_slug, "L3_Principal");

    assert.equal(
      buildResumeUrl("HM-2000001"),
      "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/HM-2000001.md"
    );
    assert.equal(buildResumeUrl("HM-PENDING"), "https://github.com/WORLD-OF-METARANG/task-hub#readme");
    assert.equal(buildResumeUrl("HM-0000000"), "https://github.com/WORLD-OF-METARANG/task-hub#readme");
    assert.equal(
      buildXpDeliveryId({ repoSlug: "github-bale-router", eventKind: "pr", eventNumber: 16, taskUid: "MR-XP-BALE-NOTIFY-01" }),
      "github-bale-router:pr-16:MR-XP-BALE-NOTIFY-01"
    );
  });

  it("enforces fail-closed constant-time verifyGithubSignature & verifyApiKey (SEC-TH-01 / SEC-TH-02)", async () => {
    const raw = JSON.stringify({ ok: true });
    const sigHex = await signHmacSha256Hex(raw, TEST_WEBHOOK_SECRET);

    // Fail closed when GITHUB_WEBHOOK_SECRET is unset
    const reqSigned = new Request("https://hub.metarang.com/api/github-webhook", {
      method: "POST",
      headers: { "X-Hub-Signature-256": `sha256=${sigHex}` },
      body: raw,
    });
    assert.equal(await verifyGithubSignature(reqSigned, {}, raw), false);
    assert.equal(await verifyGithubSignature(reqSigned, { GITHUB_WEBHOOK_SECRET: "" }, raw), false);

    // Valid signature passes; tampered signature fails
    assert.equal(await verifyGithubSignature(reqSigned, { GITHUB_WEBHOOK_SECRET: TEST_WEBHOOK_SECRET }, raw), true);
    assert.equal(await verifyGithubSignature(reqSigned, { GITHUB_WEBHOOK_SECRET: "wrong-secret" }, raw), false);

    // Constant-time API key check
    const apiReqOk = new Request("https://hub.metarang.com/api/audit/ingest", {
      headers: { "X-API-Key": TEST_API_KEY },
    });
    const apiReqBad = new Request("https://hub.metarang.com/api/audit/ingest", {
      headers: { "X-API-Key": "wrong-key" },
    });
    assert.equal(verifyApiKey(apiReqOk, { WORKER_API_KEY: TEST_API_KEY }), true);
    assert.equal(verifyApiKey(apiReqBad, { WORKER_API_KEY: TEST_API_KEY }), false);
    assert.equal(verifyApiKey(apiReqOk, {}), false);
    assert.equal(constantTimeEqualSync("abc", "abc"), true);
    assert.equal(constantTimeEqualSync("abc", "abcd"), false);
  });

  it("dispatches via primary BALE_ROUTER RPC and falls back to signed HMAC-SHA256 HTTP POST when RPC throws", async () => {
    const payload = buildXpAwardPayload({
      repoSlug: "web-nextjs",
      taskUid: "MR-XP-BALE-NOTIFY-01",
      activityTitle: "feat(xp): rich notifications",
      xpAwarded: 1250,
      baseScore: 1000,
      qExec: 1.25,
      gammaMultiplier: 1.25,
      reviewQualityNote: "0 دور اصلاح · اعتبار 99/100",
      githubLogin: "hosseinqadiri",
      citizenId: "HM-2000001",
      scienceBranch: "frontend-engineering",
      prOrIssueUrl: "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/50",
      eventKind: "pr",
      eventNumber: 50,
      completions: [
        { citizen_id: "HM-2000001", final_score: 1250, science_branch: "frontend-engineering" },
      ],
    });

    // 1. Primary RPC success
    const rpcReceived = [];
    const primaryRes = await dispatchXpAwardNotification(
      {
        BALE_ROUTER: {
          async notifyXpAward(p) {
            rpcReceived.push(p);
            return { ok: true, chat_id: "5243326621", deduplicated: false };
          },
        },
      },
      payload
    );
    assert.equal(primaryRes.ok, true);
    assert.equal(primaryRes.transport, "rpc");
    assert.equal(rpcReceived.length, 1);
    assert.equal(rpcReceived[0].delivery_id, "web-nextjs:pr-50:MR-XP-BALE-NOTIFY-01");

    // 2. Primary RPC throws -> signed HMAC-SHA256 HTTP fallback
    const httpCalls = [];
    const fallbackRes = await dispatchXpAwardNotification(
      {
        BALE_ROUTER: {
          async notifyXpAward() {
            throw new Error("RPC_BINDING_TIMEOUT");
          },
        },
        BALE_ROUTER_XP_WEBHOOK_URL: "https://router.metarang.com/api/xp-award",
        XP_AWARD_HMAC_SECRET: TEST_XP_SECRET,
      },
      payload,
      {
        nowSec: 1797750000,
        fetchImpl: async (url, init) => {
          httpCalls.push({ url, headers: init.headers, body: init.body });
          return new Response(JSON.stringify({ ok: true, chat_id: "5243326621" }), { status: 200 });
        },
      }
    );
    assert.equal(fallbackRes.ok, true);
    assert.equal(fallbackRes.transport, "hmac_http_fallback");
    assert.equal(fallbackRes.rpc_error, "RPC_BINDING_TIMEOUT");
    assert.equal(httpCalls.length, 1);
    assert.equal(httpCalls[0].headers["X-MetaRang-Timestamp"], "1797750000");
    assert.equal(httpCalls[0].headers["X-MetaRang-Delivery-Id"], "web-nextjs:pr-50:MR-XP-BALE-NOTIFY-01");

    // Verify HMAC signature cryptographically
    const verified = await verifyHmacSha256(
      `${httpCalls[0].headers["X-MetaRang-Timestamp"]}.${httpCalls[0].body}`,
      httpCalls[0].headers["X-MetaRang-Signature-256"],
      TEST_XP_SECRET
    );
    assert.equal(verified, true);
  });

  it("handles end-to-end pull_request.closed (merged) and verified issues.closed without double-counting", async () => {
    const repoFiles = new Map([
      [
        "ledger/tasks-index.json",
        {
          sha: "sha-tasks-1",
          text: JSON.stringify({
            tasks: [
              {
                task_uid: "MR-XP-BALE-NOTIFY-01",
                target_repo: "task-hub",
                shared_repos: "WORLD-OF-METARANG/github-bale-router",
                fanout_mode: "SPLIT_PER_REPO",
                science_branch: "devops-cybersecurity",
                base_score: 1600,
              },
              {
                task_uid: "MR-ISSUE-ONLY-99",
                target_repo: "audit-engine",
                shared_repos: "NONE",
                fanout_mode: "SINGLE_REPO",
                science_branch: "devsecops-automation",
                base_score: 500,
              },
            ],
          }),
        },
      ],
      [
        "schema/repo-registry.json",
        { sha: "sha-reg-1", text: JSON.stringify(registry) },
      ],
      [
        "ledger/verified-completions.json",
        {
          sha: "sha-comp-1",
          text: JSON.stringify({
            schema_version: "2.1.0",
            updated_at: "2026-12-19T00:00:00Z",
            completions: [
              {
                task_uid: "EP-01-PRIOR",
                target_repo: "task-hub",
                science_branch: "devops-cybersecurity",
                citizen_id: "HM-2000001",
                github: "hosseinqadiri",
                pr_url: "https://github.com/WORLD-OF-METARANG/task-hub/pull/1",
                final_score: 2000,
              },
            ],
          }),
        },
      ],
    ]);

    const origFetch = globalThis.fetch;
    globalThis.fetch = async (url, init = {}) => {
      const u = String(url);
      if (u.includes("/pulls/16/reviews")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (u.includes("/issues/16/comments")) {
        return new Response(
          JSON.stringify([{
            user: { login: "github-actions[bot]", type: "Bot" },
            body: '<!-- METARANG-AI-REVIEW {"quality_score_0_100": 95, "kpi_docs_0_100": 95} -->',
          }]),
          { status: 200 }
        );
      }
      const contentsMatch = u.match(/\/contents\/([^?]+)/);
      if (contentsMatch) {
        const filePath = contentsMatch[1];
        if ((init.method || "GET") === "PUT") {
          const parsedBody = JSON.parse(init.body);
          const decoded = Buffer.from(parsedBody.content, "base64").toString("utf8");
          repoFiles.set(filePath, { sha: `sha-${Date.now()}`, text: decoded });
          return new Response(JSON.stringify({ content: { sha: "sha-new" } }), { status: 200 });
        }
        const entry = repoFiles.get(filePath);
        if (!entry) return new Response(JSON.stringify({ message: "Not Found" }), { status: 404 });
        return new Response(JSON.stringify({ sha: entry.sha, content: utf8ToB64(entry.text), encoding: "base64" }), { status: 200 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    };

    try {
      const rpcPayloads = [];
      const env = {
        GITHUB_ORG: "WORLD-OF-METARANG",
        HUB_REPO: "task-hub",
        HUB_BRANCH: "main",
        GITHUB_TOKEN: "unit-test-gh-token",
        GITHUB_WEBHOOK_SECRET: TEST_WEBHOOK_SECRET,
        BALE_ROUTER: {
          async notifyXpAward(p) {
            rpcPayloads.push(p);
            return { ok: true, chat_id: "4812582801", deduplicated: false };
          },
        },
      };

      // 1. Merged PR webhook
      const prBodyObj = {
        action: "closed",
        repository: { name: "github-bale-router" },
        pull_request: {
          number: 16,
          merged: true,
          merged_at: "2026-12-20T06:30:00Z",
          title: "feat(xp-notify): implement 11-field Bale XP card",
          html_url: "https://github.com/WORLD-OF-METARANG/github-bale-router/pull/16",
          user: { login: "hosseinqadiri" },
          body: "- **Task-UID:** `MR-XP-BALE-NOTIFY-01`\n- **Citizen-ID:** `HM-2000001`",
        },
      };
      const prRaw = JSON.stringify(prBodyObj);
      const prSig = await signHmacSha256Hex(prRaw, TEST_WEBHOOK_SECRET);
      const prResp = await workerDefault.fetch(
        new Request("https://hub.metarang.com/api/github-webhook", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": `sha256=${prSig}`,
          },
          body: prRaw,
        }),
        env,
        { waitUntil() {} }
      );
      assert.equal(prResp.status, 200);
      const prJson = await prResp.json();
      assert.equal(prJson.status, "completion_recorded");
      assert.equal(rpcPayloads.length, 1);
      assert.equal(rpcPayloads[0].repo_slug, "github-bale-router");
      assert.equal(rpcPayloads[0].delivery_id, "github-bale-router:pr-16:MR-XP-BALE-NOTIFY-01");
      assert.equal(rpcPayloads[0].delivered_tasks_count, 2);
      assert.equal(rpcPayloads[0].gamma_multiplier, 1);
      assert.equal(
        rpcPayloads[0].resume_url,
        "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/HM-2000001.md"
      );

      // 2. Closing the corresponding issue for the same (task_uid, repo) MUST NOT double-count!
      const dupIssueObj = {
        action: "closed",
        repository: { name: "github-bale-router" },
        issue: {
          number: 15,
          title: "[MR-XP-BALE-NOTIFY-01] Linked sub-issue",
          html_url: "https://github.com/WORLD-OF-METARANG/github-bale-router/issues/15",
          labels: [{ name: "stage:completed" }],
          assignee: { login: "hosseinqadiri" },
          body: '<!-- METARANG-HUB-META {"task_uid": "MR-XP-BALE-NOTIFY-01"} -->\nCitizen-ID: HM-2000001',
        },
      };
      const dupRaw = JSON.stringify(dupIssueObj);
      const dupSig = await signHmacSha256Hex(dupRaw, TEST_WEBHOOK_SECRET);
      const dupResp = await handleGithubWebhook(
        new Request("https://hub.metarang.com/api/github-webhook", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-GitHub-Event": "issues",
            "X-Hub-Signature-256": `sha256=${dupSig}`,
          },
          body: dupRaw,
        }),
        env,
        { waitUntil() {} }
      );
      const dupJson = await dupResp.json();
      assert.equal(dupJson.status, "duplicate_ignored");
      assert.equal(rpcPayloads.length, 1); // still 1, zero duplicate Bale spam!

      // 3. Verified issue-only completion (no prior PR) records XP and dispatches 11-field payload
      const issueOnlyObj = {
        action: "closed",
        repository: { name: "audit-engine" },
        issue: {
          number: 7,
          title: "[MR-ISSUE-ONLY-99] Complete infrastructure audit verification",
          html_url: "https://github.com/WORLD-OF-METARANG/audit-engine/issues/7",
          labels: [{ name: "stage:completed" }],
          assignee: { login: "hosseinqadiri" },
          body: '<!-- METARANG-HUB-META {"task_uid": "MR-ISSUE-ONLY-99", "base_score": 500} -->\nCitizen-ID: HM-2000001',
        },
      };
      const issRaw = JSON.stringify(issueOnlyObj);
      const issSig = await signHmacSha256Hex(issRaw, TEST_WEBHOOK_SECRET);
      const issResp = await handleGithubWebhook(
        new Request("https://hub.metarang.com/api/github-webhook", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-GitHub-Event": "issues",
            "X-Hub-Signature-256": `sha256=${issSig}`,
          },
          body: issRaw,
        }),
        env,
        { waitUntil() {} }
      );
      const issJson = await issResp.json();
      assert.equal(issJson.status, "issue_completion_recorded");
      assert.equal(rpcPayloads.length, 2);
      assert.equal(rpcPayloads[1].repo_slug, "audit-engine");
      assert.equal(rpcPayloads[1].delivery_id, "audit-engine:issue-7:MR-ISSUE-ONLY-99");
      assert.equal(rpcPayloads[1].delivered_tasks_count, 3);
      assert.equal(rpcPayloads[1].event_source, "issues.closed");
    } finally {
      globalThis.fetch = origFetch;
    }
  });
});
