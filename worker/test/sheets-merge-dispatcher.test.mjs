import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { buildSquashCommitTrailers, handleAppsScriptTelemetry, handleSheetsMergeDispatch } from "../src/sheets-merge-dispatcher.js";

const SHA = "c3d4e5f60718293a4b5c6d7e8f90123456789abc";
const MERGE_SHA = "f0e1d2c3b4a5968778695a4b3c2d1e0f12345678";
const SEC = "unit-test-dispatcher-hmac-key";

async function makeSignedRequest(url, bodyObj, secret = SEC) {
  const ts = Math.floor(Date.now() / 1000);
  const raw = JSON.stringify(bodyObj);
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(`${ts}.${raw}`)));
  const hex = Array.from(mac, (b) => b.toString(16).padStart(2, "0")).join("");
  return new Request(url, {
    method: "POST", body: raw,
    headers: { "Content-Type": "application/json", "X-MetaRang-Timestamp": String(ts), "X-MetaRang-Signature-256": `sha256=${hex}` },
  });
}

describe("sheets-merge-dispatcher — Acyclic Telemetry, Squash Trailers & Post-Merge Refresh", () => {
  it("keeps /api/apps-script-telemetry strictly acyclic without dispatching any workflow", async () => {
    const env = { XP_AWARD_HMAC_SECRET: SEC };
    const unauth = await handleAppsScriptTelemetry(new Request("https://w.example/api/apps-script-telemetry", { method: "POST", body: "{}" }), env);
    assert.equal(unauth.status, 401);
    const req = await makeSignedRequest("https://w.example/api/apps-script-telemetry", { event: "gas_ping" });
    const res = await handleAppsScriptTelemetry(req, env);
    assert.equal(res.status, 200);
    const doc = await res.json();
    assert.equal(doc.ok, true);
    assert.equal(doc.workflow_dispatched, false);
  });

  it("deduplicates DCO/Task-UID trailers, squash-merges without admin, deletes branch & dispatches refresh", async () => {
    const trailers = buildSquashCommitTrailers(
      { body: "Task-UID: MR-GOV-SHEETS-WAVES-MERGE-01\nCloses WORLD-OF-METARANG/task-hub#209" },
      "feat: add tab\n\nTask-UID: mr-gov-sheets-waves-merge-01\nSigned-off-by: Hossein Qadiri <hq@example.com>",
      "HM-2000001"
    );
    assert.equal((trailers.match(/Task-UID:/g) || []).length, 1);
    assert.ok(trailers.includes("Citizen-ID: HM-2000001"));
    assert.ok(trailers.includes("Closes WORLD-OF-METARANG/task-hub#209"));
    assert.ok(trailers.includes("Signed-off-by: Hossein Qadiri <hq@example.com>"));

    const calls = [], waited = [];
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main", XP_AWARD_HMAC_SECRET: SEC };
    const ghMock = async (_e, path, opts = {}) => {
      calls.push({ path, method: opts.method || "GET", body: opts.body ? JSON.parse(opts.body) : null });
      if (path.endsWith("/pulls/210")) return {
        number: 210, state: "open", draft: false, title: "feat(sheets): add 12-tab wave merge",
        body: "Task-UID: MR-GOV-SHEETS-WAVES-MERGE-01\nCitizen-ID: HM-2000001\nCloses WORLD-OF-METARANG/task-hub#209",
        user: { login: "hosseinqadiri", type: "User" }, base: { ref: "main" }, head: { ref: "feat/wave-01/fix", sha: SHA },
        mergeable: true, mergeable_state: "clean", labels: [],
      };
      if (path.includes("/check-runs")) return { check_runs: [
        "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata", "auto-ci / ci-summary-gate",
        "security-gate / security-summary-gate", "arbitration-gate / governance-arbitration-quorum", "ai-spec-gate / gemini-spec-hard-gate",
      ].map((name, i) => ({ id: i + 1, name, status: "completed", conclusion: "success" })) };
      if (path.endsWith("/status")) return { state: "success", statuses: [] };
      if (path.includes("/files")) return [{ filename: "docs/tasks/MR-GOV-SHEETS-WAVES-MERGE-01/README.md", status: "added", additions: 5, patch: "+# doc" }];
      if (path.includes("/reviews")) return [{ user: { login: "world-of-metarang-governance-app[bot]" }, state: "APPROVED", commit_id: SHA }];
      if (path.endsWith(`/commits/${SHA}`)) return { commit: { message: "feat: wave\n\nSigned-off-by: Hossein Qadiri <hq@example.com>" } };
      if (path.endsWith("/pulls/210/merge")) return { merged: true, sha: MERGE_SHA };
      return null;
    };
    const req = await makeSignedRequest("https://w.example/api/sheets-merge-dispatch", {
      wave_id: "WAVE-01", merge_seq: "1/3", target_repo: "task-hub", pr_number: 210, expected_head_sha: SHA,
    });
    const res = await handleSheetsMergeDispatch(req, env, { waitUntil: (p) => waited.push(p) }, ghMock);
    await Promise.all(waited);
    const out = await res.json();
    assert.equal(res.status, 200);
    assert.equal(out.used_admin, false);
    assert.equal(out.merge_commit_sha, MERGE_SHA);
    assert.ok(calls.some((c) => c.method === "PUT" && c.body?.merge_method === "squash"));
    assert.ok(calls.some((c) => c.method === "DELETE" && c.path.endsWith("/git/refs/heads/feat/wave-01/fix")));
    assert.ok(calls.some((c) => c.method === "POST" && c.path.includes("refresh-sheets-manifest.yml/dispatches") && c.body?.inputs?.merged_repo === "task-hub"));
  });
});
