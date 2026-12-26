import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { evaluateLiveMergeGates, verifySheetsHmacRequest } from "../src/sheets-merge-gates.js";

const SHA = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678";
const UP_SHA = "b2c3d4e5f60718293a4b5c6d7e8f901234567891";
const SEC = "unit-test-hmac-secret-not-real";

async function signReq(bodyObj, secret = SEC, ts = Math.floor(Date.now() / 1000)) {
  const raw = JSON.stringify(bodyObj);
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(`${ts}.${raw}`)));
  const hex = Array.from(mac, (b) => b.toString(16).padStart(2, "0")).join("");
  return new Request("https://worker.example/api/sheets-merge-dispatch", {
    method: "POST", body: raw,
    headers: { "Content-Type": "application/json", "X-MetaRang-Timestamp": String(ts), "X-MetaRang-Signature-256": `sha256=${hex}` },
  });
}

function greenChecks() {
  return [
    "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata",
    "auto-ci / ci-summary-gate", "security-gate / security-summary-gate",
    "arbitration-gate / governance-arbitration-quorum", "ai-spec-gate / gemini-spec-hard-gate", "Semgrep OSS",
  ].map((name, i) => ({ id: i + 1, name, status: "completed", conclusion: "success" }));
}

describe("sheets-merge-gates — HMAC & Decentralized 5-Vault Live Merge Quorum", () => {
  it("verifies constant-time HMAC and rejects stale or tampered signatures", async () => {
    const now = Math.floor(Date.now() / 1000);
    const okRes = await verifySheetsHmacRequest(await signReq({ a: 1 }, SEC, now), SEC, now);
    assert.equal(okRes.ok, true);
    const badSig = await verifySheetsHmacRequest(await signReq({ a: 1 }, "wrong-key", now), SEC, now);
    assert.equal(badSig.ok, false);
    assert.equal(badSig.status, 401);
    const stale = await verifySheetsHmacRequest(await signReq({ a: 1 }, SEC, now - 400), SEC, now);
    assert.equal(stale.ok, false);
  });

  it("retries mergeable===null, enforces upstream main CI, 5 gates, 5-Vault + Consumer arbiters & bot approval", async () => {
    let prCalls = 0;
    const basePr = {
      number: 42, state: "open", draft: false, title: "fix(auth): harden redirect guard",
      body: "Task-UID: MR-GOV-SHEETS-WAVES-MERGE-01\nCitizen-ID: HM-2000001\nCloses WORLD-OF-METARANG/task-hub#209",
      user: { login: "hosseinqadiri", type: "User" }, base: { ref: "main" }, head: { ref: "fix/auth", sha: SHA },
      mergeable: true, mergeable_state: "clean", labels: [],
    };
    const mockGh = async (_env, path, opts) => {
      assert.equal(opts?.headers?.["User-Agent"], "world-of-metarang-governance-worker");
      if (path.includes("/repos/WORLD-OF-METARANG/task-hub/pulls/42") && !path.includes("/files") && !path.includes("/reviews")) {
        prCalls += 1;
        return prCalls === 1 ? { ...basePr, mergeable: null, mergeable_state: "unknown" } : basePr;
      }
      if (path.includes("/repos/WORLD-OF-METARANG/sso-core/pulls/10")) return { merged: true, merge_commit_sha: UP_SHA };
      if (path.includes(`/commits/${UP_SHA}/check-runs`)) return { check_runs: [{ id: 1, name: "ci", status: "completed", conclusion: "success" }] };
      if (path.includes(`/commits/${SHA}/check-runs`)) return { check_runs: greenChecks() };
      if (path.includes(`/commits/${SHA}/status`)) return { state: "success", statuses: [{ state: "success" }] };
      if (path.includes("/files")) return [
        { filename: "worker/src/helper.js", status: "modified", additions: 2, patch: "+export const ok = 1;" },
        { filename: "worker/test/helper.test.mjs", status: "modified", additions: 2, patch: "+// regression test" },
      ];
      if (path.includes("/reviews")) return [{ user: { login: "world-of-metarang-governance-app[bot]" }, state: "APPROVED", commit_id: SHA }];
      return {};
    };
    const pass = await evaluateLiveMergeGates({ GITHUB_ORG: "WORLD-OF-METARANG" }, mockGh, {
      target_repo: "task-hub", pr_number: 42, expected_head_sha: SHA, merge_seq: "2/3",
      upstream_peers: [{ target_repo: "sso-core", pr_number: 10 }],
    }, { sleepFn: async () => {} });
    assert.equal(pass.ok, true);
    assert.equal(prCalls, 2);

    const dirty = await evaluateLiveMergeGates({}, async () => ({ ...basePr, mergeable_state: "blocked" }), {
      target_repo: "task-hub", pr_number: 42, expected_head_sha: SHA,
    });
    assert.equal(dirty.ok, false);
    assert.equal(dirty.status, 409);

    const veto = await evaluateLiveMergeGates({}, async (_e, p) => p.includes("/files") ? [{ filename: "worker/src/bad.js", status: "modified", additions: 1, patch: "+// nosemgrep" }] : mockGh(_e, p, { headers: { "User-Agent": "world-of-metarang-governance-worker" } }), {
      target_repo: "task-hub", pr_number: 42, expected_head_sha: SHA,
    });
    assert.equal(veto.ok, false);
    assert.equal(veto.error, "FIVE_VAULT_OR_CONSUMER_VETO");
  });
});
