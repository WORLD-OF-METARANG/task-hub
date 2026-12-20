import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  APPEAL_ARBITRATION_QUEUE_LABEL,
  APPEAL_INITIAL_STATUS,
  APPEAL_UNAUTHORIZED_LABEL,
  APPEAL_VERIFIED_LABEL,
  UNAUTHORIZED_NOTICE_FA,
  handleAccountabilityAppealEvent,
  isAccountabilityAppealIssue,
  isAppealSlashCommand,
} from "../src/accountability-appeals.js";

function buildMockAccountabilityLog() {
  return {
    schema_version: "1.0.0",
    protocol_id: "GOV-PROTO-2026-001",
    updated_at: "2026-12-20T20:53:29Z",
    records: [
      {
        incident_id: "INC-2026-001",
        repository: "WORLD-OF-METARANG/sso-core",
        severity: "CRITICAL",
        base_xp_penalty: -800,
        effective_xp_penalty: -800,
        self_remediated: false,
        responsible_author: {
          github_login: "@mraura-dev",
          citizen_id: "PENDING_CITIZEN_BINDING",
        },
        preview_miss_reviewer: {
          applicable: true,
          github_login: "@hosseinqadiri",
          citizen_id: "HM-2000001",
          xp_penalty: -264,
        },
      },
      {
        incident_id: "INC-2026-WN-009",
        repository: "WORLD-OF-METARANG/web-nextjs",
        severity: "MEDIUM",
        base_xp_penalty: -150,
        effective_xp_penalty: -150,
        self_remediated: false,
        responsible_author: {
          github_login: "@hosseinqadiri",
          citizen_id: "HM-2000001",
        },
        preview_miss_reviewer: {
          applicable: false,
          github_login: null,
          xp_penalty: 0,
        },
      },
      {
        incident_id: "INC-2026-WN-001",
        repository: "WORLD-OF-METARANG/web-nextjs",
        severity: "CRITICAL",
        base_xp_penalty: -800,
        effective_xp_penalty: -800,
        self_remediated: false,
        attributed_author_login: "@theAwmin",
        responsible_author: {
          github_login: "@theAwmin",
          citizen_id: "HM-2000007",
        },
        preview_miss_reviewer: {
          applicable: false,
          github_login: null,
          xp_penalty: 0,
        },
      },
    ],
  };
}

function createHarness(initialAppeals = null) {
  const files = new Map();
  files.set("ledger/accountability-log.json", {
    sha: "sha-acc-1",
    text: JSON.stringify(buildMockAccountabilityLog(), null, 2),
  });
  if (initialAppeals) {
    files.set("ledger/accountability-appeals.json", {
      sha: "sha-app-1",
      text: JSON.stringify(initialAppeals, null, 2),
    });
  }

  const puts = [];
  const ghCalls = [];

  const env = {
    GITHUB_ORG: "WORLD-OF-METARANG",
    HUB_REPO: "task-hub",
    HUB_BRANCH: "main",
  };

  const helpers = {
    async getRepoFile(_env, _repo, path) {
      if (!files.has(path)) {
        throw new Error(`404 Not Found: ${path}`);
      }
      return files.get(path);
    },
    async putRepoFile(_env, repo, path, textContent, message, branch, sha) {
      puts.push({ repo, path, textContent, message, branch, sha });
      files.set(path, { sha: `sha-${puts.length}`, text: textContent });
      return { content: { path } };
    },
    async ghFetch(_env, endpoint, init) {
      const body = init?.body ? JSON.parse(init.body) : null;
      ghCalls.push({ endpoint, method: init?.method || "GET", body });
      return { ok: true };
    },
  };

  return { env, helpers, files, puts, ghCalls };
}

describe("Owner-Authenticated Specialist Defense & Penalty Appeal Gate", () => {
  it("accepts verified profile owner issue submission, writes appeals ledger, updates accountability log, labels & triggers rebuild", async () => {
    const { env, helpers, puts, ghCalls } = createHarness({
      schema_version: "1.0.0",
      protocol_id: "GOV-PROTO-2026-001",
      schema_ref: "schema/accountability-appeals.schema.json",
      updated_at: "2026-12-20T21:45:00Z",
      policy: {
        authentication_mode: "STRICT_GITHUB_WEBHOOK_OWNER_MATCH",
        allowed_remedies: [
          "ANNUL_PENALTY",
          "RECLASSIFY_BASELINE_OR_TEMPLATE",
          "RECALCULATE_WEIGHT",
        ],
        default_initial_status: APPEAL_INITIAL_STATUS,
      },
      appeals: {},
    });

    const issueBody = [
      "### نام کاربری گیت‌هاب صاحب کارنامه (Target Profile GitHub Login)",
      "",
      "hosseinqadiri",
      "",
      "### شناسه شهروندی در صورت ثبت (Citizen-ID — Optional if Unclaimed)",
      "",
      "HM-2000001",
      "",
      "### شناسه حادثه یا فهرست حوادث مورد اعتراض (Contested Incident ID(s))",
      "",
      "INC-2026-WN-009, INC-2026-001",
      "",
      "### درخواست اصلاحی / جبرانی (Requested Remedy)",
      "",
      "RECLASSIFY_BASELINE_OR_TEMPLATE",
      "",
      "### متن دفاعیه و توضیحات فنی مستند (Defense & Technical Explanation)",
      "",
      "Legacy workflow template predated the ci-actions@v2 sequential gate update and was remediated cleanly.",
      "",
      "### لینک مستندات، کامیت‌ها، PRها و شواهد پشتیبان (Supporting Evidence Links / Commits / PRs / Docs)",
      "",
      "- https://github.com/WORLD-OF-METARANG/web-nextjs/pull/249",
      "- https://github.com/WORLD-OF-METARANG/ci-actions/pull/19",
    ].join("\n");

    const payload = {
      action: "opened",
      repository: { name: "task-hub" },
      sender: { login: "hosseinqadiri", id: 777001 },
      issue: {
        number: 215,
        title: "[APPEAL-DEFENSE] ثبت دفاعیه و اعتراض مستند به کسورات کارنامه پاسخگویی (@hosseinqadiri)",
        body: issueBody,
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/215",
        labels: [{ name: "appeal:accountability-defense" }],
      },
    };

    assert.equal(isAccountabilityAppealIssue(payload.issue), true);

    const res = await handleAccountabilityAppealEvent("issues", payload, env, helpers);
    assert.equal(res.handled, true);
    assert.equal(res.accepted, true);
    assert.equal(res.ledger_written, true);
    assert.equal(res.profile_owner_login, "hosseinqadiri");
    assert.equal(res.citizen_id, "HM-2000001");
    assert.equal(res.contested_xp, -414);
    assert.equal(res.updated_incidents, 2);
    assert.equal(res.rebuild_triggered, true);

    // Must have written both accountability-appeals.json and accountability-log.json
    const appealsPut = puts.find((p) => p.path === "ledger/accountability-appeals.json");
    assert.ok(appealsPut);
    const savedAppeals = JSON.parse(appealsPut.textContent);
    const savedRec = savedAppeals.appeals[res.appeal_id];
    assert.ok(savedRec);
    assert.equal(savedRec.submitted_by_github_id, 777001);
    assert.equal(savedRec.requested_remedy, "RECLASSIFY_BASELINE_OR_TEMPLATE");
    assert.equal(savedRec.status, APPEAL_INITIAL_STATUS);
    assert.deepEqual(savedRec.incident_ids, ["INC-2026-WN-009", "INC-2026-001"]);
    assert.deepEqual(savedRec.smart_arbitration_verdict, {
      council_votes: [],
      had_e_tasar_quorum: null,
      final_ruling: null,
    });

    const accPut = puts.find((p) => p.path === "ledger/accountability-log.json");
    assert.ok(accPut);
    const savedAcc = JSON.parse(accPut.textContent);
    const incWn9 = savedAcc.records.find((r) => r.incident_id === "INC-2026-WN-009");
    const inc001 = savedAcc.records.find((r) => r.incident_id === "INC-2026-001");
    assert.equal(incWn9.appeal_status, APPEAL_INITIAL_STATUS);
    assert.equal(inc001.appeal_status, APPEAL_INITIAL_STATUS);

    const labelCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/215/labels"));
    assert.deepEqual(labelCall.body.labels, [APPEAL_VERIFIED_LABEL, APPEAL_ARBITRATION_QUEUE_LABEL]);

    const dispatchCall = ghCalls.find((c) => c.endpoint.includes("build-science-resume.yml/dispatches"));
    assert.ok(dispatchCall);

    const commentCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/215/comments"));
    assert.ok(commentCall.body.body.includes(res.appeal_id));
  });

  it("strictly rejects non-owner GitHub account, posts bilingual notice, labels appeal:unauthorized-actor, closes issue, and writes NOTHING to ledgers", async () => {
    const { env, helpers, puts, ghCalls } = createHarness();

    const payload = {
      action: "opened",
      repository: { name: "task-hub" },
      sender: { login: "unauthorized-stranger", id: 999888 },
      issue: {
        number: 216,
        title: "[APPEAL-DEFENSE] ثبت دفاعیه و اعتراض مستند به کسورات کارنامه پاسخگویی (@hosseinqadiri)",
        body: [
          "### نام کاربری گیت‌هاب صاحب کارنامه (Target Profile GitHub Login)",
          "hosseinqadiri",
          "### شناسه حادثه یا فهرست حوادث مورد اعتراض (Contested Incident ID(s))",
          "INC-2026-WN-009",
          "### متن دفاعیه و توضیحات فنی مستند (Defense & Technical Explanation)",
          "Trying to submit an appeal on behalf of another specialist.",
        ].join("\n"),
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/216",
        labels: [{ name: "appeal:accountability-defense" }],
      },
    };

    const res = await handleAccountabilityAppealEvent("issues", payload, env, helpers);
    assert.equal(res.handled, true);
    assert.equal(res.accepted, false);
    assert.equal(res.status, "rejected_unauthorized_actor");
    assert.equal(res.ledger_written, false);
    assert.equal(puts.length, 0);

    const commentCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/216/comments"));
    assert.ok(commentCall);
    assert.ok(commentCall.body.body.includes(UNAUTHORIZED_NOTICE_FA));

    const labelCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/216/labels"));
    assert.deepEqual(labelCall.body.labels, [APPEAL_UNAUTHORIZED_LABEL]);

    const closeCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/216") && c.method === "PATCH");
    assert.ok(closeCall);
    assert.equal(closeCall.body.state, "closed");
  });

  it("rejects cross-owner incident spoofing even when sender matches declared target_profile_login", async () => {
    const { env, helpers, puts, ghCalls } = createHarness();

    const payload = {
      action: "created",
      repository: { name: "task-hub" },
      sender: { login: "hosseinqadiri", id: 777001 },
      issue: {
        number: 217,
        title: "[APPEAL-DEFENSE] Cross-owner test",
        body: "",
        labels: [{ name: "appeal:accountability-defense" }],
      },
      comment: {
        id: 88001,
        body: "/appeal INC-2026-WN-001 owner=@hosseinqadiri remedy=ANNUL_PENALTY\nAttempting to contest @theAwmin incident.",
      },
    };

    assert.equal(isAppealSlashCommand(payload.comment.body), true);
    const res = await handleAccountabilityAppealEvent("issue_comment", payload, env, helpers);
    assert.equal(res.accepted, false);
    assert.equal(res.status, "rejected_unauthorized_actor");
    assert.equal(res.expected_owner_login, "theAwmin");
    assert.equal(puts.length, 0);

    const commentCall = ghCalls.find((c) => c.endpoint.endsWith("/issues/217/comments"));
    assert.ok(commentCall.body.body.includes(UNAUTHORIZED_NOTICE_FA));
  });

  it("accepts /appeal slash command when authenticated sender owns the contested incident", async () => {
    const { env, helpers, puts } = createHarness();

    const payload = {
      action: "created",
      repository: { name: "task-hub" },
      sender: { login: "theAwmin", id: 110162936 },
      issue: {
        number: 218,
        title: "Accountability review thread",
        body: "",
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/218",
        labels: [],
      },
      comment: {
        id: 88002,
        body: [
          "/appeal INC-2026-WN-001 remedy=RECALCULATE_WEIGHT",
          "Dev inspector route was gated by environment flag on local development only and disabled in production.",
          "Evidence: https://github.com/WORLD-OF-METARANG/web-nextjs/pull/218",
        ].join("\n"),
      },
    };

    const res = await handleAccountabilityAppealEvent("issue_comment", payload, env, helpers);
    assert.equal(res.accepted, true);
    assert.equal(res.profile_owner_login, "theAwmin");
    assert.equal(res.citizen_id, "HM-2000007");
    assert.equal(res.contested_xp, -800);
    assert.equal(puts.length, 2);
  });
});
