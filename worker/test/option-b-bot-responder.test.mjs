import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { evaluateAutonomyGuard } from "../src/autonomy-identity-guard.js";
import {
  evaluateOptionBTrigger,
  dispatchBot1001PrResponder,
  parseCodeownersHandles,
  MAX_BOT_REPLIES_PER_PR_PER_HOUR,
} from "../src/bot-review-dispatcher.js";
import { shouldFastPruneTaskHubEvent } from "../src/github-ledger-io.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");

test("AE-MOD-01: Option B responder modules strictly <= 140 LOC", () => {
  for (const rel of [
    "worker/src/bot-review-dispatcher.js",
    "worker/src/autonomy-identity-guard.js",
    "scripts/bot_1001_review_responder.py",
  ]) {
    const lines = fs.readFileSync(path.join(HUB_ROOT, rel), "utf8").trimEnd().split("\n").length;
    assert.ok(lines <= 140, `${rel} exceeds 140 LOC (${lines})`);
  }
});

test("Option B webhook allowlist permits issue_comment, pull_request_review, and pull_request_review_comment", () => {
  assert.equal(shouldFastPruneTaskHubEvent("issue_comment"), false);
  assert.equal(shouldFastPruneTaskHubEvent("pull_request_review"), false);
  assert.equal(shouldFastPruneTaskHubEvent("pull_request_review_comment"), false);
});

test("Option B drops bots, external public users, and other-team org members with 0 dispatch and 0 AUTON-06 block", () => {
  const mkPayload = (repo, login, type = "User") => ({
    action: "created",
    repository: { name: repo, owner: { login: "WORLD-OF-METARANG" } },
    issue: { number: 265, pull_request: { url: "https://api.github.com/repos/WORLD-OF-METARANG/web-nextjs/pulls/265" } },
    comment: { id: 9001, user: { login, type }, body: "Please check this." },
  });
  const common = {
    event: "issue_comment",
    rosterVerifiedLogins: ["theAwmin", "abbasajorlou1371", "hosseinqadiri"],
    codeownersLogins: ["hosseinqadiri"],
    domainTeamLogins: ["theAwmin"],
  };

  assert.equal(evaluateOptionBTrigger({ ...common, payload: mkPayload("web-nextjs", "dependabot[bot]", "Bot") }).allowed, false);
  assert.equal(evaluateOptionBTrigger({ ...common, payload: mkPayload("web-nextjs", "metarang-bot-1001[bot]", "Bot") }).allowed, false);
  assert.equal(evaluateOptionBTrigger({ ...common, payload: mkPayload("web-nextjs", "random-external-dev", "User") }).allowed, false);
  assert.equal(evaluateOptionBTrigger({ ...common, payload: mkPayload("web-nextjs", "abbasajorlou1371", "User") }).allowed, false);

  const autGuard = evaluateAutonomyGuard({
    repo: "web-nextjs",
    prAuthor: "metarang-bot-1001[bot]",
    prAuthorType: "Bot",
    prBody: "Citizen-ID: BOT-1001\nRefs WORLD-OF-METARANG/task-hub#186",
    baseRef: "staging",
    rosterVerifiedLogins: ["theAwmin", "abbasajorlou1371"],
    domainTeamLogins: ["theAwmin"],
    prComments: [
      { id: 11, user: { login: "random-external-dev", type: "User" }, body: "public spam", created_at: "2026-12-23T10:00:00Z" },
      { id: 12, user: { login: "abbasajorlou1371", type: "User" }, body: "other team", created_at: "2026-12-23T10:01:00Z" },
    ],
  });
  assert.equal(autGuard.veto, false);
});

test("Option B dispatches eyes reaction + workflow_dispatch for authorized Tier-1 specialists and enforces 3/hr rate limit", async () => {
  const calls = [];
  const ghFetch = async (_env, apiPath, init) => {
    calls.push({ apiPath, method: init?.method || "GET", body: init?.body ? JSON.parse(init.body) : null });
    return { ok: true };
  };
  const rateStore = new Map();
  const nowMs = Date.parse("2026-12-23T12:00:00Z");

  const mkComment = (repo, prNum, cid, login) => ({
    action: "created",
    repository: { name: repo, owner: { login: "WORLD-OF-METARANG" } },
    issue: { number: prNum, pull_request: { url: `https://api.github.com/repos/WORLD-OF-METARANG/${repo}/pulls/${prNum}` } },
    comment: { id: cid, user: { login, type: "User" }, body: "Please fix redirect chain." },
  });

  // 1. @theAwmin on web-nextjs -> dispatched
  const r1 = await dispatchBot1001PrResponder(
    { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
    mkComment("web-nextjs", 265, 7991670149, "theAwmin"),
    "issue_comment",
    { ghFetch, rateStore, nowMs, rosterVerifiedLogins: ["theAwmin", "abbasajorlou1371"], domainTeamLogins: ["theAwmin"] }
  );
  assert.equal(r1.dispatched, true);
  assert.ok(calls.some((c) => c.apiPath.endsWith("/issues/comments/7991670149/reactions") && c.body?.content === "eyes"));
  assert.ok(calls.some((c) => c.apiPath.endsWith("/actions/workflows/bot-1001-pr-responder.yml/dispatches") && c.body?.inputs?.reviewer_login === "theAwmin"));

  // 2. @abbasajorlou1371 on core-microservices -> dispatched
  const r2 = await dispatchBot1001PrResponder(
    { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
    mkComment("core-microservices", 270, 8881, "abbasajorlou1371"),
    "issue_comment",
    { ghFetch, rateStore, nowMs, rosterVerifiedLogins: ["theAwmin", "abbasajorlou1371"], domainTeamLogins: ["abbasajorlou1371"] }
  );
  assert.equal(r2.dispatched, true);

  // 3. Rate limit > 3/hr on web-nextjs#265
  for (let i = 2; i <= MAX_BOT_REPLIES_PER_PR_PER_HOUR; i += 1) {
    const ri = await dispatchBot1001PrResponder(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
      mkComment("web-nextjs", 265, 9000 + i, "hosseinqadiri"),
      "issue_comment",
      { ghFetch, rateStore, nowMs: nowMs + i * 1000, rosterVerifiedLogins: ["theAwmin"], domainTeamLogins: ["theAwmin"] }
    );
    assert.equal(ri.dispatched, true);
  }
  const r4 = await dispatchBot1001PrResponder(
    { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
    mkComment("web-nextjs", 265, 9999, "hosseinqadiri"),
    "issue_comment",
    { ghFetch, rateStore, nowMs: nowMs + 10000, rosterVerifiedLogins: ["theAwmin"], domainTeamLogins: ["theAwmin"] }
  );
  assert.equal(r4.dispatched, false);
  assert.equal(r4.reason, "rate_limited_ping_pong");

  const parsed = parseCodeownersHandles("* @hosseinqadiri @WORLD-OF-METARANG/eng-frontend\n# comment");
  assert.deepEqual(parsed.logins, ["hosseinqadiri"]);
  assert.deepEqual(parsed.teamSlugs, ["eng-frontend"]);
});
