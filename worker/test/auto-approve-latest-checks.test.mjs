import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  buildLatestCheckRunsEndpoint,
  deduplicateLatestCheckRuns,
  evaluateAutoApproveCheckRuns,
} from "../src/auto-approve-check-gate.js";
import { handleAutoApproveGreenPr } from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HEAD_SHA = "bfd20e0093d2e34683848083a7a1fc1e7b9deaf5";

function baseGreenGates() {
  return [
    {
      id: 201,
      name: "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata",
      status: "completed",
      conclusion: "success",
      started_at: "2026-12-25T18:10:00Z",
      completed_at: "2026-12-25T18:11:00Z",
      html_url: "https://github.com/WORLD-OF-METARANG/task-hub/runs/201",
    },
    { id: 202, name: "auto-ci / ci-summary-gate", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:11:05Z", html_url: "https://github.com/runs/202" },
    { id: 203, name: "security-gate / security-summary-gate", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:11:10Z", html_url: "https://github.com/runs/203" },
    { id: 204, name: "ai-spec-gate / gemini-spec-hard-gate", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:11:15Z", html_url: "https://github.com/runs/204" },
    { id: 205, name: "auto-ci / ci-golang", status: "completed", conclusion: "skipped", completed_at: "2026-12-25T18:10:30Z", html_url: "https://github.com/runs/205" },
  ];
}

test("AE-MOD-01 & endpoint contract: <= 140 LOC, LF endings, and ?filter=latest&per_page=100", () => {
  assert.equal(
    buildLatestCheckRunsEndpoint("WORLD-OF-METARANG", "WORLD-OF-METARANG/task-hub", HEAD_SHA),
    `/repos/WORLD-OF-METARANG/task-hub/commits/${HEAD_SHA}/check-runs?filter=latest&per_page=100`
  );
  for (const rel of ["../src/auto-approve-check-gate.js", "./auto-approve-latest-checks.test.mjs"]) {
    const raw = fs.readFileSync(path.join(__dirname, rel), "utf8");
    assert.equal(raw.includes("\r\n"), false, `${rel} must use strict LF`);
    assert.ok(raw.trimEnd().split("\n").length <= 140, `${rel} must be <= 140 LOC`);
  }
});

test("approves same headSha when older failed governance run is superseded by newer green run + end-to-end APPROVE", async () => {
  const runs = [
    {
      id: 101,
      name: "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata",
      status: "completed",
      conclusion: "failure",
      started_at: "2026-12-25T18:00:00Z",
      completed_at: "2026-12-25T18:01:00Z",
      html_url: "https://github.com/WORLD-OF-METARANG/task-hub/runs/101",
    },
    ...baseGreenGates(),
    { id: 150, name: "Semgrep OSS", status: "completed", conclusion: "cancelled", completed_at: "2026-12-25T18:05:00Z" },
    { id: 159, name: "Semgrep OSS", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:05:00Z" },
  ];
  const deduped = deduplicateLatestCheckRuns(runs);
  assert.equal(deduped.length, 6);
  const res = evaluateAutoApproveCheckRuns(runs);
  assert.equal(res.eligible, true);
  assert.equal(res.verified.find((v) => v.gate === "governance")?.id, 201);

  const origFetch = globalThis.fetch;
  const seenUrls = [];
  const reviewsPosted = [];
  globalThis.fetch = async (url, init = {}) => {
    const u = String(url);
    seenUrls.push(u);
    if (u.endsWith("/pulls/198")) {
      return new Response(JSON.stringify({ number: 198, state: "open", user: { login: "hosseinqadiri" }, head: { sha: HEAD_SHA } }), { status: 200 });
    }
    if (u.includes("/check-runs?")) {
      return new Response(JSON.stringify({ check_runs: runs }), { status: 200 });
    }
    if (u.endsWith("/pulls/198/reviews") && init.method === "POST") {
      reviewsPosted.push(JSON.parse(init.body));
      return new Response(JSON.stringify({ id: 9901 }), { status: 200 });
    }
    return new Response("Not Found", { status: 404 });
  };
  try {
    const req = new Request("https://internal/api/auto-approve-pr", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: "Bearer secret-key" },
      body: JSON.stringify({ repo: "task-hub", pr_number: 198 }),
    });
    const resp = await handleAutoApproveGreenPr(req, { GITHUB_ORG: "WORLD-OF-METARANG", GITHUB_TOKEN: "tok", WORKER_API_KEY: "secret-key" });
    assert.equal(resp.status, 200);
    const body = await resp.json();
    assert.equal(body.ok, true);
    assert.ok(seenUrls.some((u) => u.endsWith(`/commits/${HEAD_SHA}/check-runs?filter=latest&per_page=100`)));
    assert.equal(reviewsPosted.length, 1);
    assert.equal(reviewsPosted[0].event, "APPROVE");
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("strictly blocks when latest run of any check is failure, cancelled, timed_out, or action_required", () => {
  for (const badConclusion of ["failure", "cancelled", "timed_out", "action_required"]) {
    const runs = [
      ...baseGreenGates(),
      { id: 300, name: "Semgrep OSS", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:01:00Z" },
      { id: 301, name: "Semgrep OSS", status: "completed", conclusion: badConclusion, completed_at: "2026-12-25T18:15:00Z" },
    ];
    const res = evaluateAutoApproveCheckRuns(runs);
    assert.equal(res.eligible, false, `latest ${badConclusion} must block`);
    assert.equal(res.statusCode, 412);
    assert.equal(res.payload.error, "GATES_NOT_ALL_GREEN");
  }
});

test("strictly blocks when any latest check is queued or in_progress, or when check_runs is empty", () => {
  assert.equal(evaluateAutoApproveCheckRuns([]).eligible, false);
  assert.equal(evaluateAutoApproveCheckRuns([]).statusCode, 412);
  for (const pendingStatus of ["queued", "in_progress"]) {
    const runs = [
      ...baseGreenGates(),
      { id: 400, name: "Semgrep OSS", status: "completed", conclusion: "success", completed_at: "2026-12-25T18:02:00Z" },
      { id: 401, name: "Semgrep OSS", status: pendingStatus, conclusion: null, started_at: "2026-12-25T18:16:00Z", completed_at: null },
    ];
    const res = evaluateAutoApproveCheckRuns(runs);
    assert.equal(res.eligible, false, `latest ${pendingStatus} must block`);
    assert.equal(res.statusCode, 412);
    assert.equal(res.payload.pending_checks.length, 1);
  }
});
