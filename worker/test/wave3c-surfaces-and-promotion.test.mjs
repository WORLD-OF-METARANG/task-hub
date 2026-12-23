import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { evaluateAutonomyGuard } from "../src/autonomy-identity-guard.js";
import { resolveResponderSurface } from "../src/bot-review-surfaces.js";
import {
  evaluatePromotionLifecycle,
  fetchLinkedStagingContext,
  latestTrustedK6Evidence,
  stageQaBranchName,
} from "../src/stage-qa-linkage.js";

const HUB_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHA = "a6e012529dc9b1c2d3e4f5061728394a5b6c7d8e";
const BOT = "metarang-bot-1001[bot]";
const k6 = (sha, passed = true) => `<!-- METARANG-STAGE-K6-EVIDENCE {"staging_sha":"${sha}","thresholds_passed":${passed}} -->`;
const evComment = (login, body) => ({ id: 900, created_at: "2026-12-23T12:00:00Z", user: { login, type: "Bot" }, body });
const human = (id, login, at) => ({ id, user: { login, type: "User" }, body: "please fix", created_at: at });

test("AE-MOD-01: Wave 3C worker modules <= 140 LOC", () => {
  for (const rel of ["bot-review-dispatcher", "bot-review-surfaces", "stage-qa-linkage", "tier1-reviewers", "unanswered-comments", "autonomy-identity-guard"]) {
    const n = fs.readFileSync(path.join(HUB_ROOT, `worker/src/${rel}.js`), "utf8").trimEnd().split("\n").length;
    assert.ok(n <= 140, `${rel}.js has ${n} LOC`);
  }
});

const prs = {
  feature: { state: "open", body: "Task-UID: T-1", base: { ref: "staging" }, head: { ref: "fix/x", sha: "f".repeat(40) }, labels: [] },
  promo: { state: "open", body: "Task-UID: T-1", base: { ref: "main" }, head: { ref: "staging", sha: SHA }, labels: [] },
  merged: { state: "closed", merged_at: "2026-12-23T01:00:00Z", body: "Task-UID: T-1", base: { ref: "staging" }, head: { ref: "fix/x" }, labels: [{ name: "stage:staging-qa" }] },
};
const fetcher = (pr, closedMain = []) => async (_env, url) => (/pulls\/\d+$/.test(url) ? pr : closedMain);
const resolve = (pr, closedMain) => resolveResponderSurface({}, fetcher(pr, closedMain), { org: "o", repo: "r", prNumber: 1, commentId: "42" });

test("surface resolver covers feature, stage_qa and promotion; skips tasks already on main", async () => {
  assert.equal((await resolve(prs.feature)).surface, "feature");
  assert.equal((await resolve(prs.promo)).surface, "promotion");
  const sq = await resolve(prs.merged);
  assert.equal(sq.surface, "stage_qa");
  assert.equal(sq.stageQaBranch, "fix/t-1-stage-qa-42");
  assert.equal(await resolve(prs.merged, [{ merged_at: "2026-12-23T02:00:00Z", body: "Task-UID: T-1" }]), null);
  assert.equal(await resolve({ ...prs.feature, state: "closed" }), null);
});

test("stage-qa branch naming is deterministic", () => {
  assert.equal(stageQaBranchName("MR-SEO-GSC-404-RCA-5226", 7995341433), "fix/mr-seo-gsc-404-rca-5226-stage-qa-7995341433");
});

test("promotion lifecycle passes only with trusted, SHA-matching, thresholds_passed evidence", () => {
  const ok = evaluatePromotionLifecycle({ stagingHeadSha: SHA, prComments: [evComment("github-actions[bot]", k6(SHA))] });
  assert.equal(ok.veto, false);
  for (const [name, comments] of [
    ["missing", []],
    ["wrong sha", [evComment("github-actions[bot]", k6("b".repeat(40)))]],
    ["untrusted author", [evComment("someone", k6(SHA))]],
    ["thresholds failed", [evComment("github-actions[bot]", k6(SHA, false))]],
  ]) {
    const r = evaluatePromotionLifecycle({ stagingHeadSha: SHA, prComments: comments });
    assert.equal(r.veto, true, name);
    assert.match(r.findings.join("\n"), /METARANG-STAGE-K6-EVIDENCE/, name);
  }
  assert.equal(latestTrustedK6Evidence([], SHA), null);
});

test("promotion lifecycle fails closed on unanswered Tier-1 comment, open delta PR, and link failure", () => {
  const base = { stagingHeadSha: SHA, prComments: [evComment("github-actions[bot]", k6(SHA))], rosterVerifiedLogins: ["theAwmin"], domainTeamLogins: ["theAwmin"] };
  const unanswered = evaluatePromotionLifecycle({ ...base, linkedStagingPrs: [{ number: 265, comments: [human(5, "theAwmin", "2026-12-23T10:00:00Z")], reviewComments: [] }] });
  assert.match(unanswered.findings.join("\n"), /#265 has unanswered Tier-1/);
  const answered = evaluatePromotionLifecycle({
    ...base,
    linkedStagingPrs: [{ number: 265, comments: [human(5, "theAwmin", "2026-12-23T10:00:00Z"), { id: 6, user: { login: BOT, type: "Bot" }, body: "<!-- METARANG-BOT-REVIEW-REPLY: 5 -->", created_at: "2026-12-23T10:05:00Z" }], reviewComments: [] }],
  });
  assert.equal(answered.veto, false);
  assert.match(evaluatePromotionLifecycle({ ...base, openStageQaDeltaPrs: [{ number: 300, head_ref: "fix/t-1-stage-qa-5" }] }).findings.join(), /delta PR #300/);
  assert.match(evaluatePromotionLifecycle({ ...base, linkFailed: true }).findings.join(), /unverifiable/);
});

test("evaluateAutonomyGuard wires promotion lifecycle for BOT-1001 staging->main only", () => {
  const ctx = { repo: "web-nextjs", prAuthor: BOT, prAuthorType: "Bot", prBody: "Citizen-ID: BOT-1001", baseRef: "main", headRef: "staging", headSha: SHA, rosterVerifiedLogins: ["theAwmin"], prComments: [] };
  const veto = evaluateAutonomyGuard(ctx);
  assert.equal(veto.veto, true);
  assert.ok(veto.findings.some((f) => f.includes("METARANG-STAGE-K6-EVIDENCE")));
  const clean = evaluateAutonomyGuard({ ...ctx, prComments: [evComment("github-actions[bot]", k6(SHA))], prReviews: [{ user: { login: "theAwmin", type: "User" }, state: "APPROVED", commit_id: SHA }] });
  assert.equal(clean.veto, false);
  const feature = evaluateAutonomyGuard({ ...ctx, headRef: "fix/x" });
  assert.ok(!feature.findings.some((f) => f.includes("METARANG-STAGE-K6-EVIDENCE")));
});

test("fetchLinkedStagingContext collects labelled merged staging PRs and open delta PRs; throws on GitHub failure", async () => {
  const gh = async (_e, url) => {
    if (url.includes("state=closed")) return [{ number: 265, merged_at: "x", base: { ref: "staging" }, body: "Task-UID: T-1", labels: [{ name: "stage:staging-qa" }] }, { number: 9, merged_at: "x", base: { ref: "staging" }, body: "Task-UID: T-1", labels: [] }];
    if (url.includes("state=open")) return [{ number: 301, head: { ref: "fix/t-1-stage-qa-77" } }, { number: 302, head: { ref: "fix/other-stage-qa-1" } }];
    return [];
  };
  const ctx = await fetchLinkedStagingContext({}, gh, { org: "o", repo: "r", taskUid: "T-1" });
  assert.deepEqual(ctx.linkedStagingPrs.map((p) => p.number), [265]);
  assert.deepEqual(ctx.openStageQaDeltaPrs.map((p) => p.number), [301]);
  await assert.rejects(fetchLinkedStagingContext({}, async () => { throw new Error("403"); }, { org: "o", repo: "r", taskUid: "T-1" }));
});
