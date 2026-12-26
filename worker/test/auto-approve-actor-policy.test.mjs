import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  BOT_1001_USER_ID, BOT_1001_LOGIN, findRegistryRepoEntry,
  evaluateFiveGateAutoApproveCheckRuns, evaluateAutoApproveActorPolicy,
} from "../src/auto-approve-actor-policy.js";
import { handleGithubWebhook, handleAutoApproveGreenPr } from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SHA = "7f4e9c1b2a3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f";
const BOT_USER = { login: BOT_1001_LOGIN, id: BOT_1001_USER_ID, type: "Bot" };
const REGISTRY = {
  repositories: [
    { name: "web-nextjs", layer: "frontend", dokploy_stage_enabled: true, stage_branch: "staging" },
    { name: "ai-mcp-server", layer: "repos", dokploy_stage_enabled: true, stage_branch: "staging", auto_stage_a1_allowed: false },
    { name: "shared-sdk", layer: "core", dokploy_stage_enabled: false },
    { name: "gov-plane", layer: "governance", dokploy_stage_enabled: true, stage_branch: "staging" },
  ],
};

function fiveGreenGates() {
  return [
    { id: 1, name: "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata", status: "completed", conclusion: "success", html_url: "https://x/1" },
    { id: 2, name: "auto-ci / ci-summary-gate", status: "completed", conclusion: "success", html_url: "https://x/2" },
    { id: 3, name: "security-gate / security-summary-gate", status: "completed", conclusion: "success", html_url: "https://x/3" },
    { id: 4, name: "arbitration-gate / governance-arbitration-quorum", status: "completed", conclusion: "success", html_url: "https://x/4" },
    { id: 5, name: "ai-spec-gate / gemini-spec-hard-gate", status: "completed", conclusion: "success", html_url: "https://x/5" },
  ];
}

test("AE-MOD-01 & Edge purity: <= 130/135 LOC, strict LF, zero node:* imports in worker/src module", () => {
  const srcRaw = fs.readFileSync(path.join(__dirname, "../src/auto-approve-actor-policy.js"), "utf8");
  const tstRaw = fs.readFileSync(path.join(__dirname, "./auto-approve-actor-policy.test.mjs"), "utf8");
  assert.equal(srcRaw.includes("\r\n") || tstRaw.includes("\r\n"), false);
  assert.equal(/node:/.test(srcRaw), false);
  assert.ok(srcRaw.trimEnd().split("\n").length <= 130);
  assert.ok(tstRaw.trimEnd().split("\n").length <= 135);
});

test("unit policy: owner pass, BOT-1001 staging pass, and fail-closed AUTON-01/02/03/06 & 5-gate checks", () => {
  const webEntry = findRegistryRepoEntry(REGISTRY, "WORLD-OF-METARANG/web-nextjs");
  assert.deepEqual(evaluateAutoApproveActorPolicy({ pr: { user: { login: "hosseinqadiri" } }, repoSlug: "task-hub" }), { allowed: true, actorKind: "owner" });
  const basePr = { state: "open", draft: false, user: BOT_USER, base: { ref: "staging" }, head: { sha: SHA }, title: "feat(ui): card", body: "Citizen-ID: BOT-1001" };
  assert.deepEqual(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "web-nextjs", repoEntry: webEntry, changedFiles: [{ filename: "src/app.tsx" }] }), { allowed: true, actorKind: "bot-1001-staging" });
  assert.equal(evaluateAutoApproveActorPolicy({ pr: { ...basePr, user: { ...BOT_USER, id: 999 } }, repoSlug: "web-nextjs", repoEntry: webEntry }).reasonCode, "AUTON_01_BOT_IDENTITY_SPOOF");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: { ...basePr, draft: true }, repoSlug: "web-nextjs", repoEntry: webEntry }).reasonCode, "AUTON_03_DRAFT_PR_DISALLOWED");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "ai-mcp-server", repoEntry: findRegistryRepoEntry(REGISTRY, "ai-mcp-server") }).reasonCode, "AUTON_03_CONTROL_PLANE_STAGE_LOCKED");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "gov-plane", repoEntry: findRegistryRepoEntry(REGISTRY, "gov-plane") }).reasonCode, "AUTON_03_CONTROL_PLANE_STAGE_LOCKED");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "shared-sdk", repoEntry: findRegistryRepoEntry(REGISTRY, "shared-sdk") }).reasonCode, "AUTON_03_DOKPLOY_STAGE_DISABLED");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: { ...basePr, base: { ref: "main" } }, repoSlug: "web-nextjs", repoEntry: webEntry }).reasonCode, "AUTON_03_TARGET_BRANCH_NOT_STAGING");
  const humanCr = [{ user: { login: "theAwmin", type: "User" }, state: "CHANGES_REQUESTED" }];
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "web-nextjs", repoEntry: webEntry, reviews: humanCr }).reasonCode, "AUTON_06_HUMAN_CHANGES_REQUESTED");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "web-nextjs", repoEntry: webEntry, changedFiles: [{ filename: ".github/workflows/ci.yml" }] }).reasonCode, "AUTON_06_INFRA_LOCKED_PATH");
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "web-nextjs", repoEntry: webEntry, changedFiles: [{ filename: "contracts/Vault.sol" }] }).reasonCode, "AUTON_02_FORBIDDEN_SCOPE");
  const humanCmt = [{ id: 77, user: { login: "theAwmin", type: "User" }, body: "Fix edge case", created_at: "2026-12-26T01:00:00Z" }];
  assert.equal(evaluateAutoApproveActorPolicy({ pr: basePr, repoSlug: "web-nextjs", repoEntry: webEntry, issueComments: humanCmt }).reasonCode, "AUTON_06_GUARD_VETO");
  assert.equal(evaluateFiveGateAutoApproveCheckRuns(fiveGreenGates().filter((g) => g.id !== 4)).eligible, false);
  assert.equal(evaluateFiveGateAutoApproveCheckRuns(fiveGreenGates()).verified.length, 5);
});

test("end-to-end workflow_run.completed webhook from BOT-1001 auto-approves green staging PR idempotently", async () => {
  const origFetch = globalThis.fetch;
  const posted = [];
  let existingRev = [];
  globalThis.fetch = async (url, init = {}) => {
    const u = String(url);
    if (u.includes("/contents/schema/repo-registry.json")) {
      return new Response(JSON.stringify({ sha: "r1", content: Buffer.from(JSON.stringify(REGISTRY)).toString("base64") }), { status: 200 });
    }
    if (u.endsWith("/repos/WORLD-OF-METARANG/web-nextjs/pulls/88")) {
      return new Response(JSON.stringify({ number: 88, state: "open", draft: false, user: BOT_USER, base: { ref: "staging" }, head: { sha: SHA }, labels: [] }), { status: 200 });
    }
    if (u.includes("/pulls/88/reviews") && (!init.method || init.method === "GET")) return new Response(JSON.stringify(existingRev), { status: 200 });
    if (u.includes("/pulls/88/files")) return new Response(JSON.stringify([{ filename: "src/page.tsx" }]), { status: 200 });
    if (u.includes("/comments")) return new Response("[]", { status: 200 });
    if (u.includes("/check-runs?")) return new Response(JSON.stringify({ check_runs: fiveGreenGates() }), { status: 200 });
    if (u.endsWith("/pulls/88/reviews") && init.method === "POST") {
      posted.push(JSON.parse(init.body));
      existingRev = [{ id: 551, user: { login: "world-of-metarang-governance-app[bot]" }, state: "APPROVED", commit_id: SHA }];
      return new Response(JSON.stringify({ id: 551 }), { status: 200 });
    }
    return new Response("Not Found", { status: 404 });
  };
  try {
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main", GITHUB_TOKEN: "t", WORKER_API_KEY: "k", GITHUB_WEBHOOK_SECRET: "wh-sec" };
    const payload = JSON.stringify({
      action: "completed", sender: BOT_USER, repository: { name: "web-nextjs" },
      workflow_run: { id: 9101, head_sha: SHA, conclusion: "success", actor: BOT_USER, pull_requests: [{ number: 88 }] },
    });
    const sig = `sha256=${crypto.createHmac("sha256", "wh-sec").update(payload).digest("hex")}`;
    const tasks = [];
    const whRes = await handleGithubWebhook(
      new Request("https://hub/api/github-webhook", {
        method: "POST",
        headers: { "X-GitHub-Event": "workflow_run", "X-GitHub-Delivery": "deliv-bot1001-88", "X-Hub-Signature-256": sig },
        body: payload,
      }),
      env,
      { waitUntil: (p) => tasks.push(p) }
    );
    await Promise.all(tasks);
    assert.equal(whRes.status, 200);
    assert.equal(posted.length, 1);
    assert.equal(posted[0].event, "APPROVE");

    const dupRes = await handleAutoApproveGreenPr(
      new Request("https://internal/api/auto-approve-pr", {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer k" },
        body: JSON.stringify({ repo: "web-nextjs", pr_number: 88 }),
      }),
      env
    );
    assert.equal((await dupRes.json()).already_approved, true);
    assert.equal(posted.length, 1);
  } finally {
    globalThis.fetch = origFetch;
  }
});
