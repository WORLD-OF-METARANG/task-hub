import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  evaluateFiveVaultArbitration,
  scanPrFilesForAuthContracts,
  runPullRequestArbitration,
} from "../src/arbitration-council.js";
import {
  computeMultiRepoBaseScore,
  computeContributorStats,
  buildXpAwardPayload,
} from "../src/xp-notify.js";
import { runThrottledCascadeWave } from "../src/mfl-cascade.js";
import workerDefault from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");

async function signGithubBody(secret, bodyText) {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(bodyText));
  const hex = [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return `sha256=${hex}`;
}

describe("Wave A Control-Plane Hardening (GAP-GOV-003..008, 011, 012, 016, 022)", () => {
  it("achieves full CI-05 parity with auth_contract_gate.py (GAP-GOV-005)", () => {
    const violations = scanPrFilesForAuthContracts([
      {
        filename: "services/auth/cookie.go",
        status: "modified",
        patch: '+http.SetCookie(w, &http.Cookie{Name: "access_token", Value: tok, HttpOnly: true})',
      },
      {
        filename: "app/Http/Controllers/AuthController.php",
        status: "modified",
        patch: '+setcookie("session", $token, time() + 3600);',
      },
      {
        filename: "services/auth/redirect.go",
        status: "modified",
        patch: "+if allowedOrigin != redirect_to { return ErrForbidden }",
      },
      {
        filename: "src/auth/rbac.ts",
        status: "modified",
        patch: '+const ok = admins.includes(citizenId);\n+const ignored = cid === "HM-0000000";',
      },
      {
        filename: "worker.js",
        status: "modified",
        patch: [
          "+async function sync(env) {",
          "+  const h = request.headers.get('Authorization');",
          "+  try { await caches.default.put(req, res); } catch (_) {}",
          "+  try { await verifyToken(h); } catch (_) {}",
          "+}",
        ].join("\n"),
      },
    ]);
    const byRule = violations.map((v) => `${v.file}:${v.ruleId}`);
    assert.ok(byRule.includes("services/auth/cookie.go:AUTH-COOKIE-PATH"), byRule.join(", "));
    assert.ok(byRule.includes("app/Http/Controllers/AuthController.php:AUTH-COOKIE-PATH"), byRule.join(", "));
    assert.ok(byRule.includes("services/auth/redirect.go:AUTH-REDIRECT-EXACT"), byRule.join(", "));
    assert.ok(byRule.includes("src/auth/rbac.ts:AUTH-CITIZEN-ID-CASE"), byRule.join(", "));
    assert.equal(
      violations.filter((v) => v.file === "src/auth/rbac.ts" && v.ruleId === "AUTH-CITIZEN-ID-CASE").length,
      1,
      "HM-0000000 placeholder must be excluded while admins.includes(citizenId) is caught"
    );
    assert.equal(
      violations.filter((v) => v.file === "worker.js" && v.ruleId === "AUTH-SILENT-CATCH").length,
      1,
      "Infra caches.default try-catch must be allowed while verifyToken silent catch is caught"
    );
  });

  it("blocks PR-body/human AUD-05 spoofing and allows isolated promote/<UID> SHA after staging advances (GAP-GOV-003, GAP-GOV-007)", () => {
    const promoteSha = "1234567890abcdef1234567890abcdef12345678";
    const newerStagingSha = "fedcba0987654321fedcba0987654321fedcba09";
    const ev = JSON.stringify({
      thresholds_passed: true,
      unexpected_403: 0,
      unexpected_5xx: 0,
      staging_sha: promoteSha,
      workflow_run_id: 510900555,
    });
    const base = {
      repo: "sso-core",
      prNumber: 910,
      prTitle: "chore(promote): promote MR-FIX-910 to main",
      prBody: `- Task-UID: \`MR-FIX-910\`\n- Refs WORLD-OF-METARANG/task-hub#163\n<!-- METARANG-STAGE-K6-EVIDENCE ${ev} -->`,
      prAuthor: "hosseinqadiri",
      prBaseRef: "main",
      prHeadRef: "promote/MR-FIX-910",
      headSha: promoteSha,
      stageHeadSha: newerStagingSha,
      stageCiVerified: true,
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [{ filename: "internal/auth.go", status: "modified", additions: 2, deletions: 1, patch: "+// ok" }],
    };

    assert.equal(evaluateFiveVaultArbitration(base).verdict, "VETO");
    assert.equal(
      evaluateFiveVaultArbitration({
        ...base,
        prComments: [{ author: "spoof-human", body: `<!-- METARANG-STAGE-K6-EVIDENCE ${ev} -->` }],
      }).verdict,
      "VETO"
    );
    assert.equal(
      evaluateFiveVaultArbitration({
        ...base,
        prComments: [{ author: "world-of-metarang-governance-app[bot]", body: `<!-- METARANG-STAGE-K6-EVIDENCE ${ev} -->` }],
      }).verdict,
      "APPROVE"
    );
  });

  it("enforces strict dependabot[bot] id==49699333 + manifest scope and live check-runs for AE-SIM-04 (GAP-GOV-004, GAP-GOV-006)", async () => {
    const spoofHuman = evaluateFiveVaultArbitration({
      repo: "web-nextjs",
      prNumber: 911,
      prTitle: "chore(deps): spoof",
      prBody: "missing task uid",
      prAuthor: "attacker",
      prAuthorId: 12345,
      prAuthorType: "User",
      prHeadRef: "dependabot/npm_and_yarn/evil",
      prLabels: ["automation:auto-merge"],
      files: [{ filename: "package.json", status: "modified", additions: 1, deletions: 1, patch: "" }],
    });
    assert.equal(spoofHuman.verdict, "VETO");
    assert.ok(spoofHuman.votes.find((v) => v.arbiter === "arbiter:task-hub").ruleCodes.includes("TH-01"));

    const badScopeDep = evaluateFiveVaultArbitration({
      repo: "web-nextjs",
      prNumber: 912,
      prTitle: "chore(deps): runtime tamper",
      prBody: "no task uid",
      prAuthor: "dependabot[bot]",
      prAuthorId: 49699333,
      prAuthorType: "User",
      prHeadRef: "dependabot/npm_and_yarn/pkg",
      files: [{ filename: "src/app/auth.ts", status: "modified", additions: 1, deletions: 1, patch: "" }],
    });
    assert.equal(badScopeDep.verdict, "VETO");

    // AE-SIM-04 live check-run lookup in runPullRequestArbitration
    const fakeHelpers = {
      ghFetch: async (_env, apiPath) => {
        if (apiPath.includes("/check-runs")) {
          return { check_runs: [{ name: "auto-ci / ci-node", status: "completed", conclusion: "success" }] };
        }
        return [];
      },
      getRepoFile: async () => ({ text: '{"repositories":[]}' }),
    };
    const simRes = await runPullRequestArbitration(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
      {
        repository: { name: "task-hub" },
        pull_request: {
          number: 913,
          title: "feat(sheets): modular update",
          body: "- Task-UID: `MR-PATH1-GOV-CLOSURE-WAVE-A`\n- Refs WORLD-OF-METARANG/task-hub#163",
          user: { login: "hosseinqadiri", id: 1, type: "User" },
          head: { ref: "feat/sheets", sha: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" },
          base: { ref: "main" },
          labels: [],
        },
      },
      fakeHelpers,
      {
        files: [{ filename: "scripts/sheets-modules/01_Test.gs", status: "modified", additions: 5, deletions: 0, patch: "+function ok_() { return 1; }" }],
        concurrentOverlaps: [],
        algorithmRegistry: { algorithms: [] },
        postComment: false,
        createCheckRun: false,
        submitReview: false,
        applyLabels: false,
        autoCloseSuperseded: false,
      }
    );
    assert.equal(simRes.verdict, "APPROVE");
  });

  it("handles xp-notify regex sentinels, uniqueTaskUids.size, rich KPI fields & fail-open mfl-cascade kv.put (GAP-GOV-012, GAP-GOV-022)", async () => {
    const score = computeMultiRepoBaseScore({
      taskBaseScore: 1000,
      matchedTask: { target_repo: "task-hub", shared_repos: "all-41-repos,all_42_repos,ci-actions", fanout_mode: "SPLIT_PER_REPO" },
    });
    assert.deepEqual(score.mirroredRepos.sort(), ["ci-actions", "task-hub"]);

    const stats = computeContributorStats(
      [
        { citizen_id: "HM-2000001", task_uid: "MR-T1", final_score: 500, q_exec: 1.1, science_branch: "devops-cybersecurity" },
        { citizen_id: "HM-2000001", task_uid: "MR-T1", final_score: 25, q_exec: 1.1, science_branch: "devops-cybersecurity" },
        { citizen_id: "HM-2000001", task_uid: "MR-T2", final_score: 300, q_exec: 1.2, science_branch: "devops-cybersecurity" },
      ],
      "HM-2000001",
      "devops-cybersecurity"
    );
    assert.equal(stats.delivered_tasks_count, 2);
    assert.equal(stats.unique_tasks_count, 2);
    assert.equal(stats.total_prs_count, 3);

    const payload = buildXpAwardPayload({
      repoSlug: "task-hub",
      taskUid: "MR-T2",
      activityTitle: "Wave A",
      xpAwarded: 300,
      baseScore: 250,
      qExec: 1.2,
      githubLogin: "hosseinqadiri",
      citizenId: "HM-2000001",
      scienceBranch: "devops-cybersecurity",
      completions: [
        { citizen_id: "HM-2000001", task_uid: "MR-T1", final_score: 500, q_exec: 1.1 },
        { citizen_id: "HM-2000001", task_uid: "MR-T1", final_score: 25, q_exec: 1.1 },
        { citizen_id: "HM-2000001", task_uid: "MR-T2", final_score: 300, q_exec: 1.2 },
      ],
    });
    assert.equal(payload.unique_tasks_count, 2);
    assert.equal(payload.total_prs_count, 3);
    assert.equal(payload.kpi_type, "Live-KPI");
    assert.ok(Number.isFinite(payload.kpi_score_100));

    // mfl-cascade fail-open kv.put must NOT throw when KV quota returns 429
    const cascadeRes = await runThrottledCascadeWave({
      env: { MFL_CASCADE_AUTO_SPAWN_ENABLED: "true" },
      kv: {
        get: async () => null,
        put: async () => { throw new Error("KV 429 limit exceeded"); },
      },
      repoSlug: "task-hub",
      epicUid: "EP-INFRA-00",
      waveNumber: 1,
      tasks: [{ task_uid: "MR-LEAF-1", estimated_files: 1, estimated_loc: 50 }],
      throttleDelayMs: 0,
    });
    assert.equal(cascadeRes.status, "SPAWNED");
    assert.equal(cascadeRes.spawnedCount, 1);
  });

  it("completes Stage-11 main promotion lifecycle: discovers Task-UIDs, removes stage:staging-qa, settles XP, posts M3 notice (GAP-GOV-011)", async () => {
    const origFetch = globalThis.fetch;
    const deletedLabels = [];
    const postedComments = [];
    const putPaths = [];
    const b64 = (obj) => Buffer.from(JSON.stringify(obj), "utf8").toString("base64");

    globalThis.fetch = async (url, init = {}) => {
      const u = String(url);
      const method = (init.method || "GET").toUpperCase();
      if (u.includes("/pulls/77/commits")) {
        return new Response(JSON.stringify([{ commit: { message: "fix(auth): fix redirect (MR-PROMO-77)" } }]), { status: 200 });
      }
      if (u.includes("/issues?state=open&labels=stage%3Astaging-qa") && u.includes("/repos/WORLD-OF-METARANG/sso-core/")) {
        return new Response(JSON.stringify([{ number: 55, title: "[MR-PROMO-77] Auth redirect", body: "Citizen-ID: HM-2000001" }]), { status: 200 });
      }
      if (u.includes("/issues?state=open&labels=stage%3Astaging-qa")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (u.includes("/pulls/77/reviews") || u.includes("/pulls/77/files") || u.includes("/issues/77/comments")) {
        if (method === "POST") {
          postedComments.push({ url: u, body: JSON.parse(init.body).body });
          return new Response(JSON.stringify({ id: 1 }), { status: 201 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (u.includes("/issues/55/comments") && method === "POST") {
        postedComments.push({ url: u, body: JSON.parse(init.body).body });
        return new Response(JSON.stringify({ id: 2 }), { status: 201 });
      }
      if (u.includes("/labels/stage%3Astaging-qa") && method === "DELETE") {
        deletedLabels.push(u);
        return new Response("", { status: 204 });
      }
      if (u.includes("/check-runs")) {
        return new Response(JSON.stringify({ check_runs: [{ status: "completed", conclusion: "success" }] }), { status: 200 });
      }
      if (u.includes("/contents/ledger/tasks-index.json")) {
        return new Response(JSON.stringify({ sha: "sha-tasks", content: b64({ tasks: [{ task_uid: "MR-PROMO-77", base_score: 500, target_repo: "sso-core" }] }) }), { status: 200 });
      }
      if (u.includes("/contents/schema/repo-registry.json")) {
        return new Response(JSON.stringify({ sha: "sha-reg", content: b64({ repositories: [{ name: "sso-core", dokploy_stage_enabled: true, stage_branch: "staging", science_branch: "backend-distributed" }] }) }), { status: 200 });
      }
      if (u.includes("/contents/ledger/verified-completions.json")) {
        if (method === "PUT") {
          putPaths.push(u);
          return new Response(JSON.stringify({ content: { sha: "new-sha" } }), { status: 200 });
        }
        return new Response(JSON.stringify({ sha: "sha-comp", content: b64({ completions: [] }) }), { status: 200 });
      }
      if (u.includes("/contents/") && method === "PUT") {
        putPaths.push(u);
        return new Response(JSON.stringify({ content: { sha: "new-eval-sha" } }), { status: 200 });
      }
      if (u.includes("/contents/")) {
        return new Response("Not Found", { status: 404 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    };

    try {
      const secret = "wave-a-test-secret";
      const payload = {
        action: "closed",
        repository: { name: "sso-core" },
        pull_request: {
          number: 77,
          merged: true,
          merged_at: "2026-12-22T15:00:00Z",
          merge_commit_sha: "abcdef1234567890abcdef1234567890abcdef12",
          title: "chore(promote): promote staging to main",
          body: "Automated staging to main promotion",
          html_url: "https://github.com/WORLD-OF-METARANG/sso-core/pull/77",
          user: { login: "hosseinqadiri" },
          base: { ref: "main" },
          head: { ref: "staging", sha: "abcdef1234567890abcdef1234567890abcdef12" },
          labels: [{ name: "promotion:staging-to-main" }],
        },
      };
      const bodyStr = JSON.stringify(payload);
      const sig = await signGithubBody(secret, bodyStr);
      const req = new Request("https://hub.metarang.com/api/github-webhook", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-GitHub-Event": "pull_request",
          "X-GitHub-Delivery": "wave-a-promo-77",
          "X-Hub-Signature-256": sig,
        },
        body: bodyStr,
      });
      const env = {
        GITHUB_WEBHOOK_SECRET: secret,
        GITHUB_TOKEN: "ghp_test",
        GITHUB_ORG: "WORLD-OF-METARANG",
        HUB_REPO: "task-hub",
        HUB_BRANCH: "main",
      };
      const res = await workerDefault.fetch(req, env, { waitUntil() {} });
      const data = await res.json();
      assert.equal(res.status, 200);
      assert.equal(data.status, "completion_recorded");
      assert.deepEqual(data.task_uids, ["MR-PROMO-77"]);
      assert.equal(data.stage11_promotion?.m3_notified, true);
      assert.ok(deletedLabels.some((u) => u.includes("/issues/55/labels/stage%3Astaging-qa")));
      assert.ok(postedComments.some((c) => c.body.includes("METARANG-STAGE11-M3-COMPLETE")));
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("hardens all 4 task-hub operational workflows with concurrency, DCO -s, [skip ci] & GH006 fallback PRs (GAP-GOV-008)", () => {
    const expected = [
      ["sync-master-google-sheet.yml", "chore/auto-sync-master-google-sheet"],
      ["rca-comment-to-milestone.yml", "chore/auto-rca-triage-ledger"],
      ["sla-watchdog.yml", "chore/auto-sla-watchdog"],
      ["capture-3d-preview.yml", "chore/auto-capture-3d-preview"],
    ];
    for (const [wfFile, branch] of expected) {
      const txt = fs.readFileSync(path.join(REPO_ROOT, ".github", "workflows", wfFile), "utf8");
      assert.ok(txt.includes("concurrency:"), `${wfFile} missing concurrency`);
      assert.ok(txt.includes("pull-requests: write"), `${wfFile} missing pull-requests: write`);
      assert.ok(txt.includes("git commit -s -m"), `${wfFile} missing DCO -s`);
      assert.ok(txt.includes("[skip ci]"), `${wfFile} missing [skip ci]`);
      assert.ok(txt.includes(branch), `${wfFile} missing GH006 fallback branch ${branch}`);
      assert.ok(txt.includes("GH006"), `${wfFile} missing GH006 detection`);
    }
  });
});
