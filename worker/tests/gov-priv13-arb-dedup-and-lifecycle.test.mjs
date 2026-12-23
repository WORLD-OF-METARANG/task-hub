import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  ARBITRATION_CHECK_NAME,
  evaluateFiveVaultArbitration,
  runPullRequestArbitration,
  handlePullRequestClosedUnblockQueue,
} from "../src/arbitration-council.js";
import {
  CENTRAL_SECURITY_CHANNEL_ID,
  GIT_MANAGER_BALE_MENTION,
  scanPrFilesForPrivilegeEscalation,
} from "../src/privilege-escalation-guard.js";
import {
  ARB_DIGEST_RE,
  computeArbitrationDigest,
  formatArbitrationDigestMarker,
  shouldSuppressDuplicateArbitrationPost,
} from "../src/arbitration-comment-dedup.js";
import worker from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SRC_DIR = path.resolve(__dirname, "../src");

async function signWebhook(secret, bodyText) {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(bodyText));
  return "sha256=" + [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

describe("GOV-PRIV-13 Parity, ARB-DIGEST 4-Trigger Idempotency & Lifecycle Hardening", () => {
  it("keeps new modular helpers strictly <= 140 LOC per AE-MOD-01", () => {
    for (const file of ["privilege-escalation-guard.js", "arbitration-comment-dedup.js"]) {
      const lines = fs.readFileSync(path.join(SRC_DIR, file), "utf8").split(/\r?\n/).length;
      assert.ok(lines <= 140, `${file} exceeded 140 LOC (${lines})`);
    }
  });

  it("4-trigger idempotency: posts exactly 1 comment/review with ARB-DIGEST, 0 PATCHes, refreshes Check-Run/labels, and appends only on genuine transition", async () => {
    const postedReviews = [];
    const postedComments = [];
    const checkRunCalls = [];
    const patchCalls = [];
    const headSha = "9999aaaabbbbccccdddd11112222333344445555";
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };

    const helpers = {
      async ghFetch(_env, endpoint, init) {
        const method = String(init?.method || "GET").toUpperCase();
        const body = init?.body ? JSON.parse(init.body) : null;
        if (method === "PATCH") patchCalls.push({ endpoint, body });
        if (endpoint.includes("/pulls/242/reviews") && method === "GET") return [...postedReviews];
        if (endpoint.includes("/issues/242/comments") && method === "GET") return [...postedComments];
        if (endpoint.endsWith("/pulls/242/reviews") && method === "POST") {
          const item = { id: 500 + postedReviews.length, submitted_at: new Date().toISOString(), ...body };
          postedReviews.push(item);
          return item;
        }
        if (endpoint.endsWith("/issues/242/comments") && method === "POST") {
          const item = { id: 800 + postedComments.length, created_at: new Date().toISOString(), ...body };
          postedComments.push(item);
          return item;
        }
        if (endpoint.endsWith("/check-runs") && method === "POST") {
          checkRunCalls.push(body);
          return { id: 900 + checkRunCalls.length };
        }
        if (endpoint.includes("/commits/") && endpoint.includes("/check-runs")) {
          return { check_runs: [{ name: "auto-ci / ci-summary-gate", status: "completed", conclusion: "success" }] };
        }
        return { ok: true };
      },
    };

    const basePayload = {
      repository: { name: "core-microservices" },
      pull_request: {
        number: 242,
        title: "fix(auth): allow multiple OAuth return URLs",
        body: "Original summary without Task-UID or Refs.",
        base: { ref: "main" },
        head: { ref: "codex/auth-redirect-allowlist", sha: headSha },
        user: { login: "abbasajorlou1371", type: "User" },
        labels: [],
        assignees: [],
      },
    };
    const opts = {
      repoRegistry: { repositories: [{ name: "core-microservices", dokploy_stage_enabled: true, stage_branch: "staging" }] },
      files: [{ filename: "services/auth-service/internal/service/oauth_redirect.go", status: "modified", additions: 5, deletions: 1, patch: "+// ok" }],
      concurrentOverlaps: [],
    };

    // Simulate 4 triggers with identical VETO state (pull_request, workflow_run, TH-04 unblock, manual rerun)
    for (const kind of ["arbitration-quorum", "workflow_run_completed", "arbitration-quorum-unblock-241", "manual_rerun"]) {
      const res = await runPullRequestArbitration(env, basePayload, helpers, { ...opts, evaluationKind: kind });
      assert.equal(res.verdict, "VETO");
      assert.match(res.digestMarker, ARB_DIGEST_RE);
    }

    assert.equal(postedReviews.length + postedComments.length, 1, "4 identical triggers MUST emit exactly 1 comment/review");
    assert.equal(patchCalls.length, 0, "Zero PATCH edits allowed");
    assert.equal(checkRunCalls.length, 4, "Check-Run MUST still update on every trigger");

    // Genuine state transition: retarget to staging + link Task-UID + add regression test -> APPROVE appends 2nd item
    const updatedPayload = {
      repository: { name: "core-microservices" },
      pull_request: {
        ...basePayload.pull_request,
        base: { ref: "staging" },
        body: "- Task-UID: `MR-AUTH-REDIRECT-242`\n- Refs WORLD-OF-METARANG/task-hub#181\n- Citizen-ID: HM-2000005",
      },
    };
    const transRes = await runPullRequestArbitration(env, updatedPayload, helpers, {
      ...opts,
      files: [
        ...opts.files,
        { filename: "tests/auth-service/oauth_test.go", status: "modified", additions: 10, deletions: 0, patch: "+func TestOK(t *testing.T) {}" },
      ],
    });
    assert.equal(transRes.verdict, "APPROVE");
    assert.equal(postedReviews.length + postedComments.length, 2, "Genuine VETO->APPROVE transition MUST append 1 new item");
    assert.equal(patchCalls.length, 0);
  });

  it("prevents premature APPROVE review while CI/Security/Spec gates are pending", async () => {
    const reviews = [];
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };
    const helpers = {
      async ghFetch(_env, endpoint, init) {
        const method = String(init?.method || "GET").toUpperCase();
        const body = init?.body ? JSON.parse(init.body) : null;
        if (endpoint.includes("/commits/") && endpoint.includes("/check-runs")) {
          return {
            check_runs: [
              { name: "security-gate / scan-sast", status: "in_progress", conclusion: null },
            ],
          };
        }
        if (endpoint.includes("/reviews") && method === "GET") return [];
        if (endpoint.includes("/comments") && method === "GET") return [];
        if (endpoint.endsWith("/reviews") && method === "POST") {
          reviews.push(body);
          return { id: 701 };
        }
        return { id: 901 };
      },
    };
    const res = await runPullRequestArbitration(
      env,
      {
        repository: { name: "executive-specs" },
        pull_request: {
          number: 99,
          title: "docs: update spec",
          body: "Task-UID: MR-GOV-PRIV13-ARB-DEDUP-PR242\nRefs WORLD-OF-METARANG/task-hub#180\nCitizen-ID: HM-2000001",
          base: { ref: "main" },
          head: { ref: "docs/spec", sha: "aaaa1111bbbb2222cccc3333dddd4444eeee5555" },
          user: { login: "hosseinqadiri", type: "User" },
          labels: [],
          assignees: [],
        },
      },
      helpers,
      {
        repoRegistry: { repositories: [{ name: "executive-specs" }] },
        files: [{ filename: "docs/guide.md", status: "modified", additions: 2, deletions: 0, patch: "+hello" }],
        concurrentOverlaps: [],
      }
    );
    assert.equal(res.verdict, "APPROVE");
    assert.equal(res.ci_gates_ready, false);
    assert.equal(reviews.length, 1);
    assert.equal(reviews[0].event, "COMMENT", "Must post COMMENT rather than premature APPROVE while CI is pending");
  });

  it("avoids TH-04 double-arbitration immediately after update-branch succeeds", async () => {
    const apiCalls = [];
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" };
    const helpers = {
      async ghFetch(_env, endpoint, init) {
        apiCalls.push({ endpoint, method: init?.method || "GET" });
        return { ok: true };
      },
    };
    const res = await handlePullRequestClosedUnblockQueue(
      env,
      {
        repository: { name: "core-microservices" },
        pull_request: { number: 241, merged: true },
      },
      helpers,
      {
        openPrs: [
          {
            number: 242,
            title: "fix(auth): allow redirects",
            head: { ref: "codex/auth", sha: "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef" },
            user: { login: "abbasajorlou1371", type: "User" },
            labels: [{ name: "arbitration:veto" }],
          },
        ],
      }
    );
    assert.equal(res.unblocked.length, 1);
    assert.equal(res.unblocked[0].branch_action, "update_branch");
    assert.equal(res.unblocked[0].deferred_to_synchronize, true);
    assert.equal(
      apiCalls.filter((c) => c.endpoint.endsWith("/reviews") && c.method === "POST").length,
      0,
      "Must NOT synchronously double-arbitrate right after update-branch"
    );
  });

  it("enforces GOV-PRIV-13 (PRIV-01..04) parity and dispatches deduplicated P0 Bale Cyber-Security alert to 5598386950", async () => {
    const baleSecurityAlerts = [];
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      BALE_ROUTER: {
        async notifyRepo(repoName, text, meta) {
          baleSecurityAlerts.push({ repoName, text, meta });
          return { ok: true, chat_id: CENTRAL_SECURITY_CHANNEL_ID };
        },
        async notifyArbitrationVerdict() {
          return { ok: true };
        },
      },
    };
    const helpers = {
      async ghFetch(_env, endpoint, init) {
        if ((init?.method || "GET") === "GET") return [];
        return { id: 910 };
      },
    };

    const maliciousFiles = [
      {
        filename: "database/seeders/SuperAdminSeeder.php",
        status: "added",
        patch: "@@ -0,0 +1,3 @@\n+$user->assignRole('super_admin');\n+UPDATE users SET role='super_admin' WHERE code='HM-2000099';\n",
      },
      {
        filename: ".github/workflows/evil-tinker.yml",
        status: "added",
        patch: "@@ -0,0 +1,2 @@\n+      run: php artisan tinker --execute=\"User::find(1)->assignRole('admin')\"\n",
      },
    ];
    const res = await runPullRequestArbitration(
      env,
      {
        repository: { name: "admin-panel" },
        pull_request: {
          number: 777,
          title: "feat(panel): seed super admin",
          body: "Task-UID: MR-TEST-PRIV\nRefs WORLD-OF-METARANG/task-hub#180\nCitizen-ID: HM-2000001",
          base: { ref: "staging" },
          head: { ref: "feat/bad-priv", sha: "1234567890abcdef1234567890abcdef12345678" },
          user: { login: "badactor", type: "User" },
          labels: [],
          assignees: [],
        },
      },
      helpers,
      {
        repoRegistry: { repositories: [{ name: "admin-panel" }] },
        files: maliciousFiles,
        concurrentOverlaps: [],
      }
    );

    assert.equal(res.verdict, "VETO");
    assert.ok(res.failedRuleCodes.includes("PRIV-01"));
    assert.ok(res.failedRuleCodes.includes("PRIV-02"));
    assert.ok(res.failedRuleCodes.includes("PRIV-03"));
    assert.ok(res.failedRuleCodes.includes("PRIV-04"));
    assert.equal(res.priv04_security_alert_sent, true);
    assert.equal(baleSecurityAlerts.length, 1);
    assert.equal(baleSecurityAlerts[0].meta.chat_id, CENTRAL_SECURITY_CHANNEL_ID);
    assert.ok(baleSecurityAlerts[0].text.includes(GIT_MANAGER_BALE_MENTION));
    assert.ok(baleSecurityAlerts[0].text.includes("admin-panel"));

    // Clean read-only guards & isolated tests MUST pass with 0 violations
    const safeFiles = [
      {
        filename: "services/auth-service/internal/middleware/guard.go",
        status: "modified",
        patch: "@@ -1,0 +2,2 @@\n+if user.Role != \"admin\" { http.Error(w, \"forbidden\", 403); return }\n+whereClause := \"WHERE LOWER(u.code) != ?\"\n",
      },
      {
        filename: "tests/auth/guard_test.go",
        status: "added",
        patch: "@@ -0,0 +1,1 @@\n+u := User{IsAdmin: true}\n",
      },
    ];
    assert.deepEqual(scanPrFilesForPrivilegeEscalation(safeFiles), []);
  });

  it("rejects HM-* Citizen-ID spoofing with HTTP 403 ID_SPOOF_VETO on merged PR webhook", async () => {
    const secret = "test-priv13-secret";
    const rosterJson = JSON.stringify({
      citizens: [
        { citizen_id: "HM-2000001", github_login: "hosseinqadiri", status: "CLAIMED", anti_spoof_locked: true },
        { citizen_id: "HM-2000005", github_login: "abbasajorlou1371", status: "ROSTER_VERIFIED", anti_spoof_locked: true },
      ],
    });
    const origFetch = globalThis.fetch;
    globalThis.fetch = async (url) => {
      const u = String(url);
      if (u.includes("schema/citizen-roster.json")) {
        return new Response(
          JSON.stringify({ sha: "roster-sha", content: Buffer.from(rosterJson, "utf8").toString("base64"), encoding: "base64" }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    };
    try {
      const payload = {
        action: "closed",
        repository: { name: "executive-specs" },
        pull_request: {
          number: 999,
          merged: true,
          title: "docs: spoofed claim",
          body: "- Task-UID: `MR-GOV-PRIV13-ARB-DEDUP-PR242`\n- Citizen-ID: `HM-2000001`\n- Refs WORLD-OF-METARANG/task-hub#180",
          base: { ref: "main" },
          head: { ref: "feat/spoof", sha: "abcd1234abcd1234abcd1234abcd1234abcd1234" },
          user: { login: "imposter-user", type: "User" },
          labels: [],
        },
      };
      const raw = JSON.stringify(payload);
      const sig = await signWebhook(secret, raw);
      const req = new Request("https://hub.metarang.com/api/github-webhook", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-GitHub-Event": "pull_request",
          "X-GitHub-Delivery": "deliv-spoof-1",
          "X-Hub-Signature-256": sig,
        },
        body: raw,
      });
      const resp = await worker.fetch(
        req,
        {
          GITHUB_ORG: "WORLD-OF-METARANG",
          HUB_REPO: "task-hub",
          HUB_BRANCH: "main",
          GITHUB_TOKEN: "unit-test-token",
          GITHUB_WEBHOOK_SECRET: secret,
        },
        { waitUntil() {} }
      );
      assert.equal(resp.status, 403);
      const body = await resp.json();
      assert.equal(body.reason, "ID_SPOOF_VETO");
      assert.equal(body.registered_owner, "hosseinqadiri");
    } finally {
      globalThis.fetch = origFetch;
    }
  });
});
