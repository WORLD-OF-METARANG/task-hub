import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { applyAutoClaimToLedgers } from "../src/xp-notify.js";
import { claimUnclaimedProfileOnMerge } from "../src/index.js";

function utf8ToB64(str) {
  return Buffer.from(str, "utf8").toString("base64");
}

describe("MR-RESUME-PILOT-01: Auto-Claim Unclaimed -> Citizen-ID Migration in Task Hub Worker", () => {
  it("binds unclaimed historical-deliveries & accountability-log entries to a valid HM-ID via applyAutoClaimToLedgers", () => {
    const histDoc = {
      deliveries: [
        { delivery_uid: "HIST-WN-PR-0044", github: "parsabr80", citizen_id: "PENDING_CITIZEN_ID", awarded_xp: 350 },
        { delivery_uid: "HIST-WN-PR-0004", github: "warchief98", citizen_id: "PENDING_CITIZEN_ID", awarded_xp: 1200 },
      ],
    };
    const accDoc = {
      records: [
        {
          incident_id: "INC-2026-WN-006",
          responsible_author: { github_login: "@parsabr80", citizen_id: "PENDING_CITIZEN_ID" },
          preview_miss_reviewer: { applicable: false },
        },
        {
          incident_id: "INC-2026-WN-004",
          responsible_author: { github_login: "@warchief98", citizen_id: "PENDING_CITIZEN_ID" },
          preview_miss_reviewer: { applicable: true, github_login: "@parsabr80", citizen_id: "PENDING_CITIZEN_ID" },
        },
      ],
    };

    const res = applyAutoClaimToLedgers("@parsabr80", "HM-2000088", histDoc, accDoc);
    assert.equal(res.claimed, true);
    assert.equal(res.historicalUpdated, 1);
    assert.equal(res.accountabilityUpdated, 2);
    assert.equal(histDoc.deliveries[0].citizen_id, "HM-2000088");
    assert.equal(histDoc.deliveries[1].citizen_id, "PENDING_CITIZEN_ID");
    assert.equal(accDoc.records[0].responsible_author.citizen_id, "HM-2000088");
    assert.equal(accDoc.records[1].preview_miss_reviewer.citizen_id, "HM-2000088");
    assert.equal(accDoc.records[1].responsible_author.citizen_id, "PENDING_CITIZEN_ID");
  });

  it("migrates unclaimed/<github_login>.md & commits updated ledgers via claimUnclaimedProfileOnMerge", async () => {
    const repoFiles = new Map([
      [
        "ledger/historical-deliveries.json",
        {
          sha: "sha-hist-1",
          text: JSON.stringify({
            schema_version: "1.0.0",
            deliveries: [
              { delivery_uid: "HIST-WN-PR-0047", github: "parsabr80", citizen_id: "PENDING_CITIZEN_ID", awarded_xp: 700 },
            ],
          }),
        },
      ],
      [
        "ledger/accountability-log.json",
        {
          sha: "sha-acc-1",
          text: JSON.stringify({
            schema_version: "1.0.0",
            records: [
              {
                incident_id: "INC-2026-WN-007",
                responsible_author: { github_login: "@parsabr80", citizen_id: "PENDING_CITIZEN_ID" },
                preview_miss_reviewer: { applicable: false },
              },
            ],
          }),
        },
      ],
      [
        "contributors/profiles/unclaimed/parsabr80.md",
        {
          sha: "sha-unclaimed-1",
          text: "# Unclaimed (@parsabr80)\n",
        },
      ],
    ]);

    const deletedPaths = [];
    const origFetch = globalThis.fetch;
    globalThis.fetch = async (url, init = {}) => {
      const u = String(url);
      const m = u.match(/\/contents\/([^?]+)/);
      if (m) {
        const filePath = m[1];
        const method = init.method || "GET";
        if (method === "PUT") {
          const body = JSON.parse(init.body);
          repoFiles.set(filePath, {
            sha: `sha-updated-${Date.now()}`,
            text: Buffer.from(body.content, "base64").toString("utf8"),
          });
          return new Response(JSON.stringify({ content: { sha: "sha-new" } }), { status: 200 });
        }
        if (method === "DELETE") {
          deletedPaths.push(filePath);
          repoFiles.delete(filePath);
          return new Response(JSON.stringify({ commit: { sha: "sha-del" } }), { status: 200 });
        }
        const entry = repoFiles.get(filePath);
        if (!entry) return new Response(JSON.stringify({ message: "Not Found" }), { status: 404 });
        return new Response(
          JSON.stringify({ sha: entry.sha, content: utf8ToB64(entry.text), encoding: "base64" }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    };

    try {
      const env = {
        GITHUB_ORG: "WORLD-OF-METARANG",
        HUB_REPO: "task-hub",
        HUB_BRANCH: "main",
        GITHUB_TOKEN: "unit-test-token",
      };
      const out = await claimUnclaimedProfileOnMerge(env, "parsabr80", "HM-2000088");
      assert.equal(out.claimed, true);
      assert.equal(out.historical_updated, 1);
      assert.equal(out.accountability_updated, 1);
      assert.equal(out.removed_unclaimed_profile, true);
      assert.deepEqual(deletedPaths, ["contributors/profiles/unclaimed/parsabr80.md"]);

      const updatedHist = JSON.parse(repoFiles.get("ledger/historical-deliveries.json").text);
      const updatedAcc = JSON.parse(repoFiles.get("ledger/accountability-log.json").text);
      assert.equal(updatedHist.deliveries[0].citizen_id, "HM-2000088");
      assert.equal(updatedAcc.records[0].responsible_author.citizen_id, "HM-2000088");
      assert.equal(repoFiles.has("contributors/profiles/unclaimed/parsabr80.md"), false);
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("migrates flat contributors/profiles/<login>.md and binds supervisor-reviews.json on auto-claim", async () => {
    const repoFiles = new Map([
      [
        "ledger/historical-deliveries.json",
        {
          sha: "sha-hist-flat",
          text: JSON.stringify({
            schema_version: "3.0.0",
            deliveries: [
              { delivery_uid: "HIST-WN-PR-0081", historical_task_uid: "HT-WN-0138", github: "m6hdix", citizen_id: "PENDING_CITIZEN_ID", awarded_xp: 350 },
            ],
          }),
        },
      ],
      [
        "ledger/supervisor-reviews.json",
        {
          sha: "sha-sup-flat",
          text: JSON.stringify({
            schema_version: "1.0.0",
            reviews: [
              { review_uid: "SUP-AR-PR-0010-1", reviewer_login: "m6hdix", citizen_id: "PENDING_CITIZEN_ID", awarded_xp: 140, status: "AWARDED_DEFECT_FREE" },
            ],
          }),
        },
      ],
      [
        "contributors/profiles/m6hdix.md",
        {
          sha: "sha-flat-profile-1",
          text: "# Unclaimed (@m6hdix)\n",
        },
      ],
    ]);

    const deletedPaths = [];
    const origFetch = globalThis.fetch;
    globalThis.fetch = async (url, init = {}) => {
      const u = String(url);
      const m = u.match(/\/contents\/([^?]+)/);
      if (m) {
        const filePath = m[1];
        const method = init.method || "GET";
        if (method === "PUT") {
          const body = JSON.parse(init.body);
          repoFiles.set(filePath, {
            sha: `sha-updated-${Date.now()}`,
            text: Buffer.from(body.content, "base64").toString("utf8"),
          });
          return new Response(JSON.stringify({ content: { sha: "sha-new" } }), { status: 200 });
        }
        if (method === "DELETE") {
          deletedPaths.push(filePath);
          repoFiles.delete(filePath);
          return new Response(JSON.stringify({ commit: { sha: "sha-del" } }), { status: 200 });
        }
        const entry = repoFiles.get(filePath);
        if (!entry) return new Response(JSON.stringify({ message: "Not Found" }), { status: 404 });
        return new Response(
          JSON.stringify({ sha: entry.sha, content: utf8ToB64(entry.text), encoding: "base64" }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    };

    try {
      const env = {
        GITHUB_ORG: "WORLD-OF-METARANG",
        HUB_REPO: "task-hub",
        HUB_BRANCH: "main",
        GITHUB_TOKEN: "unit-test-token",
      };
      const out = await claimUnclaimedProfileOnMerge(env, "m6hdix", "HM-2000123");
      assert.equal(out.claimed, true);
      assert.equal(out.historical_updated, 1);
      assert.equal(out.supervisor_reviews_updated, 1);
      assert.equal(out.removed_unclaimed_profile, true);
      assert.equal(out.migrated_profile_path, "contributors/profiles/HM-2000123.md");
      assert.deepEqual(deletedPaths, ["contributors/profiles/m6hdix.md"]);

      const updatedSup = JSON.parse(repoFiles.get("ledger/supervisor-reviews.json").text);
      assert.equal(updatedSup.reviews[0].citizen_id, "HM-2000123");
      assert.equal(repoFiles.has("contributors/profiles/m6hdix.md"), false);
    } finally {
      globalThis.fetch = origFetch;
    }
  });
});

