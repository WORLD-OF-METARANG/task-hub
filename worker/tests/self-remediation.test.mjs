import test from "node:test";
import assert from "node:assert/strict";
import {
  applyRemediationToAccountabilityLog,
  hasRegressionTestFile,
  didCiCheckRunsPass,
  extractFindingIdFromTaskUid,
} from "../src/self-remediation.js";
import { handleGithubWebhook } from "../src/index.js";
import { signHmacSha256Hex } from "../src/xp-notify.js";

function makeAccountabilityDoc() {
  return {
    schema_version: "1.0.0",
    protocol_id: "GOV-PROTO-2026-001",
    updated_at: "2026-12-20T20:53:29Z",
    records: [
      {
        incident_id: "INC-2026-GITHUB-028",
        finding_id: "SEC-GH-01",
        task_uid: "MR-AUDIT-GITHUB-SEC-GH-01",
        repository: "WORLD-OF-METARANG/.github",
        severity: "CRITICAL",
        base_xp_penalty: -800.0,
        occurrence_in_category: 1,
        repeat_escalation_multiplier: 1.0,
        effective_xp_penalty: -800.0,
        self_remediation_forgiveness_pct: 75,
        self_remediated: false,
        responsible_author: {
          github_login: "@hosseinqadiri",
          citizen_id: "HM-2000001",
        },
      },
      {
        incident_id: "INC-2026-WN-001",
        finding_id: "SEC-WN-01",
        pilot_repo: "web-nextjs",
        task_uid: "MR-WN-01-LOCK-INSPECTOR-AND-HMAC",
        repository: "WORLD-OF-METARANG/web-nextjs",
        severity: "CRITICAL",
        base_xp_penalty: -800.0,
        occurrence_in_category: 1,
        repeat_escalation_multiplier: 1.0,
        effective_xp_penalty: -800.0,
        self_remediation_forgiveness_pct: 75,
        self_remediated: false,
        responsible_author: {
          github_login: "@theAwmin",
          citizen_id: "HM-2000007",
        },
      },
    ],
  };
}

function makeDispatchStateDoc() {
  return {
    dispatched: {
      "MR-FIX-GITHUB-SEC-GH-01": {
        task_uid: "MR-FIX-GITHUB-SEC-GH-01",
        finding_id: "SEC-GH-01",
        target_repo: ".github",
      },
      "MR-WN-01-LOCK-INSPECTOR": {
        task_uid: "MR-WN-01-LOCK-INSPECTOR",
        finding_id: "SEC-WN-01",
        target_repo: "web-nextjs",
      },
    },
  };
}

test("applyRemediationToAccountabilityLog transitions matching author with regression test to SELF_REMEDIATED (75% forgiveness)", () => {
  const accDoc = makeAccountabilityDoc();
  const dispDoc = makeDispatchStateDoc();

  const res = applyRemediationToAccountabilityLog({
    accountabilityDoc: accDoc,
    dispatchStateDoc: dispDoc,
    taskUids: ["MR-FIX-GITHUB-SEC-GH-01"],
    targetRepo: ".github",
    prAuthorLogin: "HosseinQadiri",
    prUrl: "https://github.com/WORLD-OF-METARANG/.github/pull/10",
    prNumber: 10,
    mergedAt: "2026-12-21T12:00:00Z",
    hasRegressionTest: true,
    ciPassed: true,
  });

  assert.equal(res.updatedCount, 1);
  assert.equal(res.selfRemediatedCount, 1);
  assert.equal(res.peerRemediatedCount, 0);
  assert.equal(res.totalForgivenXp, 600.0);

  const rec = accDoc.records[0];
  assert.equal(rec.remediation_status, "SELF_REMEDIATED");
  assert.equal(rec.self_remediated, true);
  assert.equal(rec.base_escalated_penalty_xp, -800.0);
  assert.equal(rec.effective_penalty_xp, -200.0);
  assert.equal(rec.forgiven_xp, 600.0);
  assert.equal(rec.regression_test_verified, true);
  assert.equal(rec.remediated_by, "@HosseinQadiri");

  // Re-running is strictly idempotent (never double-discounts to -50)
  const res2 = applyRemediationToAccountabilityLog({
    accountabilityDoc: accDoc,
    dispatchStateDoc: dispDoc,
    taskUids: ["MR-FIX-GITHUB-SEC-GH-01"],
    targetRepo: ".github",
    prAuthorLogin: "hosseinqadiri",
    prUrl: "https://github.com/WORLD-OF-METARANG/.github/pull/10",
    prNumber: 10,
    mergedAt: "2026-12-21T12:00:00Z",
    hasRegressionTest: true,
    ciPassed: true,
  });
  assert.equal(res2.updatedCount, 0);
  assert.equal(accDoc.records[0].effective_penalty_xp, -200.0);
  assert.equal(accDoc.records[0].forgiven_xp, 600.0);
});

test("applyRemediationToAccountabilityLog refuses SELF_REMEDIATED without regression test or passing CI", () => {
  const accDoc = makeAccountabilityDoc();
  const dispDoc = makeDispatchStateDoc();

  const noTest = applyRemediationToAccountabilityLog({
    accountabilityDoc: accDoc,
    dispatchStateDoc: dispDoc,
    taskUids: ["MR-FIX-GITHUB-SEC-GH-01"],
    targetRepo: ".github",
    prAuthorLogin: "hosseinqadiri",
    hasRegressionTest: false,
    ciPassed: true,
  });
  assert.equal(noTest.updatedCount, 0);
  assert.equal(accDoc.records[0].self_remediated, false);

  const failedCi = applyRemediationToAccountabilityLog({
    accountabilityDoc: accDoc,
    dispatchStateDoc: dispDoc,
    taskUids: ["MR-FIX-GITHUB-SEC-GH-01"],
    targetRepo: ".github",
    prAuthorLogin: "hosseinqadiri",
    hasRegressionTest: true,
    ciPassed: false,
  });
  assert.equal(failedCi.updatedCount, 0);
  assert.equal(accDoc.records[0].self_remediated, false);
});

test("applyRemediationToAccountabilityLog transitions peer solver to REMEDIATED_BY_PEER without forgiving original author", () => {
  const accDoc = makeAccountabilityDoc();
  const dispDoc = makeDispatchStateDoc();

  const res = applyRemediationToAccountabilityLog({
    accountabilityDoc: accDoc,
    dispatchStateDoc: dispDoc,
    taskUids: ["MR-WN-01-LOCK-INSPECTOR"],
    targetRepo: "web-nextjs",
    prAuthorLogin: "hosseinqadiri",
    prUrl: "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/260",
    prNumber: 260,
    mergedAt: "2026-12-21T12:10:00Z",
    hasRegressionTest: true,
    ciPassed: true,
  });

  assert.equal(res.updatedCount, 1);
  assert.equal(res.selfRemediatedCount, 0);
  assert.equal(res.peerRemediatedCount, 1);
  assert.equal(res.totalForgivenXp, 0);

  const rec = accDoc.records[1];
  assert.equal(rec.remediation_status, "REMEDIATED_BY_PEER");
  assert.equal(rec.self_remediated, false);
  assert.equal(rec.base_escalated_penalty_xp, -800.0);
  assert.equal(rec.effective_penalty_xp, -800.0);
  assert.equal(rec.forgiven_xp, 0.0);
  assert.equal(rec.remediated_by, "@hosseinqadiri");
});

test("helper utilities detect regression test files, CI outcomes, and finding IDs", () => {
  assert.equal(hasRegressionTestFile([{ filename: "tests/test_workflows.py", status: "added" }]), true);
  assert.equal(hasRegressionTestFile([{ filename: "src/app/route.ts", status: "modified" }]), false);
  assert.equal(hasRegressionTestFile([{ filename: "tests/old.test.ts", status: "removed" }]), false);
  assert.equal(didCiCheckRunsPass([{ name: "auto-ci", status: "completed", conclusion: "success" }]), true);
  assert.equal(didCiCheckRunsPass([{ name: "auto-ci", status: "completed", conclusion: "failure" }]), false);
  assert.equal(
    didCiCheckRunsPass([
      { id: 1, name: "security-gate", status: "completed", conclusion: "cancelled", completed_at: "2026-12-21T11:58:00Z" },
      { id: 2, name: "security-gate", status: "completed", conclusion: "success", completed_at: "2026-12-21T12:00:00Z" },
    ]),
    true
  );
  assert.equal(
    didCiCheckRunsPass([
      { id: 1, name: "auto-ci", status: "completed", conclusion: "failure", completed_at: "2026-12-21T11:58:00Z" },
      { id: 2, name: "auto-ci", status: "completed", conclusion: "success", completed_at: "2026-12-21T12:00:00Z" },
    ]),
    true
  );
  assert.equal(extractFindingIdFromTaskUid("MR-FIX-GITHUB-SEC-GH-01"), "SEC-GH-01");
});

test("handleGithubWebhook pull_request.closed triggers 75% Self-Remediated update in accountability-log.json", async () => {
  const secret = "test-webhook-secret-999";
  const accDoc = makeAccountabilityDoc();
  const dispDoc = makeDispatchStateDoc();
  const writtenFiles = new Map();

  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, init = {}) => {
    const u = String(url);
    const method = (init.method || "GET").toUpperCase();
    const okJson = (obj) => new Response(JSON.stringify(obj), { status: 200, headers: { "Content-Type": "application/json" } });
    const encodeContent = (obj) => Buffer.from(JSON.stringify(obj, null, 2), "utf8").toString("base64");

    if (method === "GET" && u.includes("/pulls/10/reviews")) return okJson([]);
    if (method === "GET" && u.includes("/pulls/10/files")) {
      return okJson([
        { filename: "templates/metarang-core.yml", status: "modified" },
        { filename: "tests/test_workflows.py", status: "added" },
      ]);
    }
    if (method === "GET" && u.includes("/commits/abc12345/check-runs")) {
      return okJson({ check_runs: [{ status: "completed", conclusion: "success", name: "auto-ci" }] });
    }
    if (method === "GET" && u.includes("/issues/10/comments")) return okJson([]);
    if (method === "GET" && u.includes("/contents/ledger/tasks-index.json")) {
      return okJson({ sha: "sha-tasks", content: encodeContent({ tasks: [{ task_uid: "MR-FIX-GITHUB-SEC-GH-01", target_repo: ".github", base_score: 800, science_branch: "devops-cybersecurity" }] }) });
    }
    if (method === "GET" && u.includes("/contents/schema/repo-registry.json")) {
      return okJson({ sha: "sha-reg", content: encodeContent({ repositories: [{ name: ".github", science_branch: "devops-cybersecurity" }] }) });
    }
    if (method === "GET" && u.includes("/contents/ledger/verified-completions.json")) {
      return okJson({ sha: "sha-comp", content: encodeContent({ completions: [] }) });
    }
    if (method === "GET" && u.includes("/contents/ledger/forensic-bug-dispatch-state.json")) {
      return okJson({ sha: "sha-disp", content: encodeContent(dispDoc) });
    }
    if (method === "GET" && u.includes("/contents/ledger/accountability-log.json")) {
      return okJson({ sha: "sha-acc", content: encodeContent(accDoc) });
    }
    if (method === "GET" && u.includes("/contents/")) {
      return new Response(JSON.stringify({ message: "Not Found" }), { status: 404 });
    }
    if (method === "PUT" && u.includes("/contents/")) {
      const bodyObj = JSON.parse(init.body);
      const pathMatch = u.match(/\/contents\/(.+)$/);
      const decoded = Buffer.from(bodyObj.content, "base64").toString("utf8");
      writtenFiles.set(pathMatch[1], decoded);
      return okJson({ content: { sha: "new-sha" } });
    }
    return okJson({});
  };

  try {
    const payload = {
      action: "closed",
      repository: { name: ".github" },
      pull_request: {
        number: 10,
        merged: true,
        merged_at: "2026-12-21T12:05:00Z",
        title: "fix(ci): resolve SEC-GH-01 workflow expressions",
        html_url: "https://github.com/WORLD-OF-METARANG/.github/pull/10",
        user: { login: "hosseinqadiri" },
        head: { sha: "abc12345" },
        body: "Task-UID: MR-FIX-GITHUB-SEC-GH-01\nCitizen-ID: HM-2000001\nCloses #5\nRefs WORLD-OF-METARANG/task-hub#79",
      },
    };
    const raw = JSON.stringify(payload);
    const sigHex = await signHmacSha256Hex(raw, secret);
    const req = new Request("https://worker.local/api/github-webhook", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": "deliv-self-remed-1",
        "X-Hub-Signature-256": `sha256=${sigHex}`,
      },
      body: raw,
    });
    const env = {
      GITHUB_ORG: "WORLD-OF-METARANG",
      HUB_REPO: "task-hub",
      HUB_BRANCH: "main",
      GITHUB_TOKEN: "ghp_test",
      GITHUB_WEBHOOK_SECRET: secret,
    };

    const resp = await handleGithubWebhook(req, env, null);
    assert.equal(resp.status, 200);
    const json = await resp.json();
    assert.equal(json.status, "completion_recorded");
    assert.equal(json.accountability_remediation.selfRemediatedCount, 1);
    assert.equal(json.accountability_remediation.totalForgivenXp, 600.0);

    const updatedAcc = JSON.parse(writtenFiles.get("ledger/accountability-log.json"));
    assert.equal(updatedAcc.records[0].remediation_status, "SELF_REMEDIATED");
    assert.equal(updatedAcc.records[0].effective_penalty_xp, -200.0);
    assert.equal(updatedAcc.records[0].forgiven_xp, 600.0);

    const updatedComp = JSON.parse(writtenFiles.get("ledger/verified-completions.json"));
    assert.equal(updatedComp.completions[0].has_regression_test, true);
    assert.equal(updatedComp.completions[0].ci_passed, true);
  } finally {
    globalThis.fetch = origFetch;
  }
});
