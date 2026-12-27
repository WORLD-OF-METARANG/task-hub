import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { handleSheetsMergeDispatch } from "../src/sheets-merge-dispatcher.js";
import { evaluateLiveMergeGates } from "../src/sheets-merge-gates.js";

const SHA = "d4e5f60718293a4b5c6d7e8f90123456789abcde";
const MERGE_SHA = "e5f60718293a4b5c6d7e8f90123456789abcdef0";
const SEC = "unit-test-dao-stage11-hmac-key";

async function signedReq(bodyObj) {
  const ts = Math.floor(Date.now() / 1000), raw = JSON.stringify(bodyObj), enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(SEC), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const hex = Array.from(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(`${ts}.${raw}`))), (b) => b.toString(16).padStart(2, "0")).join("");
  return new Request("https://w.example/api/sheets-merge-dispatch", { method: "POST", body: raw, headers: { "Content-Type": "application/json", "X-MetaRang-Timestamp": String(ts), "X-MetaRang-Signature-256": `sha256=${hex}` } });
}
const CHECKS = ["governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata", "auto-ci / ci-summary-gate", "security-gate / security-summary-gate", "arbitration-gate / governance-arbitration-quorum", "ai-spec-gate / gemini-spec-hard-gate"].map((name, i) => ({ id: i + 1, name, status: "completed", conclusion: "success" }));
const b64Json = (obj) => ({ encoding: "base64", content: Buffer.from(JSON.stringify(obj), "utf8").toString("base64") });

describe("dao-prompt-voting & GOV-STAGE-11 live merge gates", () => {
  it("blocks unapproved/vetoed DAO prompts and blocking PR labels fail-closed with 412", async () => {
    const prBase = {
      number: 55, state: "open", draft: false, title: "fix(sso): harden token check",
      body: "Task-UID: MR-GOV-DAO-PROMPT-VOTING-01\nCitizen-ID: HM-2000001\nCloses WORLD-OF-METARANG/sso-core#55",
      user: { login: "hosseinqadiri", type: "User" }, base: { ref: "staging" }, head: { ref: "fix/sso", sha: SHA },
      mergeable: true, mergeable_state: "clean", labels: [],
    };
    const mkGh = (verdict, labels = []) => async (_e, p) => {
      if (p.endsWith("/pulls/55")) return { ...prBase, labels };
      if (p.includes("/check-runs")) return { check_runs: CHECKS };
      if (p.endsWith("/status")) return { state: "success", statuses: [] };
      if (p.includes("dao_prompt_votes.json")) return b64Json({ prompts: { "WAVE-01": { verdict, developer_plus_net_units: verdict === "BLOCKED_BY_DAO_IMPACT" ? -18 : 0 } } });
      if (p.includes("repo-registry.json")) return b64Json({ repositories: [{ name: "sso-core", dokploy_stage_enabled: true, stage_branch: "staging" }] });
      if (p.includes("/files")) return [{ filename: "src/a.go", status: "modified", additions: 1, patch: "+// fix" }, { filename: "src/a_test.go", status: "modified", additions: 1, patch: "+// test" }];
      if (p.includes("/reviews")) return [{ user: { login: "world-of-metarang-governance-app[bot]" }, state: "APPROVED", commit_id: SHA }];
      return [];
    };
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", GITHUB_APP_ID: "123", XP_AWARD_HMAC_SECRET: SEC };
    const lblBlock = await evaluateLiveMergeGates(env, mkGh("APPROVED_FAST_TRACK", [{ name: "stage:blocked" }]), { wave_id: "WAVE-01", target_repo: "sso-core", pr_number: 55, expected_head_sha: SHA });
    assert.equal(lblBlock.status, 412);
    assert.match(lblBlock.error, /PR_BLOCKED_BY_LABEL/);
    const daoVeto = await evaluateLiveMergeGates(env, mkGh("BLOCKED_BY_DAO_IMPACT"), { wave_id: "WAVE-01", target_repo: "sso-core", pr_number: 55, expected_head_sha: SHA });
    assert.equal(daoVeto.status, 412);
    assert.equal(daoVeto.error, "BLOCKED_BY_DAO_IMPACT");
    const daoPend = await evaluateLiveMergeGates(env, mkGh("PENDING_24H_DAO_VOTE"), { wave_id: "WAVE-01", target_repo: "sso-core", pr_number: 55, expected_head_sha: SHA });
    assert.equal(daoPend.status, 412);
    assert.match(daoPend.error, /DAO_VOTE_NOT_APPROVED/);
  });

  it("enforces GOV-STAGE-11 staging squash + AUD-05 trusted-bot k6 prComments on staging->main merge", async () => {
    const calls = [];
    const mkPromoGh = (comments, baseRef = "main", headRef = "staging") => async (_e, p, opts = {}) => {
      calls.push({ p, method: opts.method || "GET", body: opts.body ? JSON.parse(opts.body) : null });
      if (p.endsWith("/pulls/88")) return {
        number: 88, state: "open", draft: false, title: "chore(release): promote staging to main",
        body: "Task-UID: MR-GOV-DAO-PROMPT-VOTING-01\nCitizen-ID: HM-2000001\nRefs WORLD-OF-METARANG/sso-core#55",
        user: { login: "hosseinqadiri", type: "User" }, base: { ref: baseRef }, head: { ref: headRef, sha: SHA },
        mergeable: true, mergeable_state: "clean", labels: [{ name: "promotion:staging-to-main" }],
      };
      if (p.includes("/check-runs")) return { check_runs: CHECKS };
      if (p.endsWith("/status")) return { state: "success", statuses: [] };
      if (p.includes("dao_prompt_votes.json")) return b64Json({ prompts: { "WAVE-01": { verdict: "APPROVED_FAST_TRACK", developer_plus_net_units: 16369 } } });
      if (p.includes("repo-registry.json")) return b64Json({ repositories: [{ name: "sso-core", dokploy_stage_enabled: true, stage_branch: "staging" }] });
      if (p.includes("/issues/88/comments")) return comments;
      if (p.includes("/files")) return [{ filename: "src/a.go", status: "modified", additions: 1, patch: "+// ok" }, { filename: "src/a_test.go", status: "modified", additions: 1, patch: "+// test" }];
      if (p.includes("/reviews")) return [{ user: { login: "world-of-metarang-governance-app[bot]" }, state: "APPROVED", commit_id: SHA }];
      if (p.endsWith("/pulls/88/merge")) return { merged: true, sha: MERGE_SHA };
      return {};
    };
    const env = { GITHUB_ORG: "WORLD-OF-METARANG", GITHUB_APP_ID: "123", XP_AWARD_HMAC_SECRET: SEC };
    const noK6 = await evaluateLiveMergeGates(env, mkPromoGh([]), { wave_id: "WAVE-01", target_repo: "sso-core", pr_number: 88, expected_head_sha: SHA });
    assert.equal(noK6.ok, false);
    assert.equal(noK6.error, "FIVE_VAULT_OR_CONSUMER_VETO");

    const k6Comment = [{ user: { login: "github-actions[bot]" }, body: `<!-- METARANG-STAGE-K6-EVIDENCE {"thresholds_passed":true,"unexpected_403":0,"unexpected_5xx":0,"workflow_run_id":987654,"staging_sha":"${SHA}"} -->` }];
    const res = await handleSheetsMergeDispatch(await signedReq({ wave_id: "WAVE-01", target_repo: "sso-core", pr_number: 88, expected_head_sha: SHA }), env, null, mkPromoGh(k6Comment));
    const doc = await res.json();
    assert.equal(res.status, 200);
    assert.equal(doc.merged_base_branch, "main");
    assert.ok(calls.some((c) => c.method === "PUT" && c.body?.merge_method === "merge"));
  });
});
