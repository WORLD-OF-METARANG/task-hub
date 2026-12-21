import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  METARANG_USER_AGENT,
  SCIENCE_BRANCH_LABELS,
  resolveRepoScienceBranch,
  resolveScienceBranchMeta,
  buildXpAwardPayload,
  dispatchXpAwardNotification,
} from "../src/xp-notify.js";
import {
  inferIssueTaxonomyLabels,
  ensureAndApplyIssueTaxonomyLabels,
} from "../src/taxonomy-labels.js";
import {
  MIN_PROSE_WORDS_PER_LANG,
  countPureProseWords,
  buildAutoLongformBilingualProse,
  syncCompletedTaskToDiscussionsQueue,
} from "../src/staged-publication-queue.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");

describe("MR-GOV-OPS-HARDEN-01: User-Agent 1010, 40-Repo Science Branches, Taxonomy Auto-Labeling & Sheets Sync", () => {
  const registry = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/repo-registry.json"), "utf8"));

  it("sends explicit MetaRang User-Agent header on HMAC HTTP fallback to prevent Cloudflare error 1010", async () => {
    const captured = [];
    const payload = buildXpAwardPayload({
      repoSlug: "shared-sdk",
      taskUid: "MR-README-01-WAVE1",
      activityTitle: "docs(i18n-readme): 7-language README & GEMINI.md",
      xpAwarded: 2500,
      baseScore: 2000,
      qExec: 1.25,
      githubLogin: "hosseinqadiri",
      citizenId: "HM-2000001",
      scienceBranch: "shared-client-runtime-sdk",
      prOrIssueUrl: "https://github.com/WORLD-OF-METARANG/shared-sdk/pull/5",
      eventKind: "pr",
      eventNumber: 5,
      completions: [{ citizen_id: "HM-2000001", final_score: 2500, science_branch: "shared-client-runtime-sdk" }],
    });

    const res = await dispatchXpAwardNotification(
      {
        BALE_ROUTER_XP_WEBHOOK_URL: "https://router.metarang.com/api/xp-award",
        XP_AWARD_HMAC_SECRET: "unit-test-hmac-key",
      },
      payload,
      {
        nowSec: 1797750000,
        fetchImpl: async (url, init) => {
          captured.push({ url, headers: init.headers });
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        },
      }
    );

    assert.equal(res.ok, true);
    assert.equal(captured.length, 1);
    assert.equal(captured[0].headers["User-Agent"], METARANG_USER_AGENT);
    assert.equal(
      captured[0].headers["User-Agent"],
      "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)"
    );
  });

  it("maps all active repositories (41+) to canonical bilingual science branches with zero DevSecOps fallback on shared-sdk", () => {
    assert.ok(registry.repositories.length >= 41);
    for (const r of registry.repositories) {
      const br = resolveRepoScienceBranch(r.name, registry, null);
      assert.ok(br, `Missing science_branch for ${r.name}`);
      assert.ok(SCIENCE_BRANCH_LABELS[br], `Missing SCIENCE_BRANCH_LABELS entry for ${r.name} -> ${br}`);
      const meta = resolveScienceBranchMeta(br);
      assert.notEqual(meta.fa, br);
      assert.notEqual(meta.en, br);
    }

    const sdkBranch = resolveRepoScienceBranch("shared-sdk", registry, null);
    assert.equal(sdkBranch, "shared-client-runtime-sdk");
    const sdkMeta = resolveScienceBranchMeta(sdkBranch);
    assert.ok(sdkMeta.fa.includes("Shared SDK"));
    assert.ok(!sdkMeta.fa.includes("DevSecOps"));
  });

  it("infers full canonical taxonomy labels and auto-creates missing target:<repo> labels via GitHub API", async () => {
    const issue = {
      number: 105,
      state: "open",
      title: "[MR-AUDIT-09] ارتقای ممیزی در audit-engine (3 مخزن) | رزومه بین الملل متن باز",
      body: "Targets `WORLD-OF-METARANG/audit-engine`, `task-hub`, and `code-graph` at `L4-architect`.",
      labels: [],
      assignees: [{ login: "hosseinqadiri" }],
    };

    const plan = inferIssueTaxonomyLabels(issue, registry, null, "task-hub");
    assert.equal(plan.targetRepo, "audit-engine");
    for (const lbl of [
      "domain:devops",
      "target:audit-engine",
      "tier:L4-architect",
      "track:open-source",
      "tech:aligned",
      "stage:in-progress",
      "cross:multi-repo",
    ]) {
      assert.ok(plan.labelsToAdd.includes(lbl), `Expected label ${lbl} in ${JSON.stringify(plan.labelsToAdd)}`);
    }

    const apiCalls = [];
    const applied = await ensureAndApplyIssueTaxonomyLabels(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
      issue,
      registry,
      null,
      {
        async ghFetch(_env, endpoint, init) {
          apiCalls.push({ endpoint, method: init?.method || "GET", body: init?.body ? JSON.parse(init.body) : null });
          return { ok: true };
        },
      }
    );
    assert.equal(applied.applied, true);
    assert.ok(apiCalls.some((c) => c.endpoint === "/repos/WORLD-OF-METARANG/task-hub/labels" && c.body?.name === "target:audit-engine"));
    assert.ok(apiCalls.some((c) => c.endpoint === "/repos/WORLD-OF-METARANG/task-hub/issues/105/labels"));
  });

  it("synthesizes non-boilerplate task-specific bilingual prose (>351w/lang) and transitions TASK:<UID> rows + Discussions from [OPEN TASK] to [COMPLETED]", async () => {
    const prose = buildAutoLongformBilingualProse({
      uid: "MR-XP-BALE-NOTIFY-01",
      targetRepo: "task-hub",
      sharedRepos: "github-bale-router",
      tier: "L4-architect",
      epicUid: "EP-INFRA-00",
      scienceBranch: "governance-task-ledger",
      titleEn: "[OPEN TASK] MR-XP-BALE-NOTIFY-01: Signed 11-field Bale XP Notification Card",
      titleFa: "[MR-XP-BALE-NOTIFY-01] اعلان غنی ۱۱ فیلدی واریز XP در بله",
      issueBody: "- Implement `worker/src/xp-notify.js` HMAC-SHA256 signing and `scripts/rebuild_ledgers.py` callback\n- Expose `POST /api/xp-award` in `github-bale-router/worker.js`",
      sourceUrl: "https://github.com/WORLD-OF-METARANG/task-hub/issues/102",
    });

    assert.ok(countPureProseWords(prose.proseEn) >= MIN_PROSE_WORDS_PER_LANG);
    assert.ok(countPureProseWords(prose.proseFa) >= MIN_PROSE_WORDS_PER_LANG);
    assert.ok(prose.proseEn.includes("worker/src/xp-notify.js"));
    assert.ok(!prose.proseEn.includes("Within the forty-repository WORLD-OF-METARANG international open-source metaverse ecosystem,"));

    // Verify lifecycle completion sync updates TASK:<UID> row AND live GraphQL Discussion
    let savedQueueJson = null;
    const graphqlCalls = [];
    const queueSeed = {
      schema_version: "2.4.0",
      total_events: 1,
      items: [
        {
          canonicalId: "TASK:MR-README-01-WAVE1",
          discussionNumber: 125,
          sheetRow: 113,
          status: "PUBLISHED",
          badgePrefix: "OPEN TASK",
          eventKind: "TASK_REGISTERED",
          categorySlug: "tasks",
          uid: "MR-README-01-WAVE1",
          targetRepo: "audit-engine",
          specialistGithub: "",
          citizenId: "",
          baseScore: 2000,
          finalXp: null,
          titleEn: "[OPEN TASK] MR-README-01-WAVE1: Architecture, Implementation & CI Gate Verification in audit-engine (L4-architect)",
          titleFa: "[MR-README-01-WAVE1] موج ۱ همگام‌سازی README هفت‌زبانه",
          sourceUrl: "https://github.com/WORLD-OF-METARANG/task-hub/issues/98",
        },
      ],
    };

    const syncRes = await syncCompletedTaskToDiscussionsQueue(
      { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub", HUB_BRANCH: "main" },
      {
        async getRepoFile() {
          return { sha: "sha-q-1", text: JSON.stringify(queueSeed) };
        },
        async putRepoFile(_env, _repo, _path, content) {
          savedQueueJson = JSON.parse(content);
          return { ok: true };
        },
        async ghGraphQL(_env, query, vars) {
          graphqlCalls.push({ query, vars });
          if (query.includes("discussion(number:")) {
            return { repository: { discussion: { id: "D_kwDO_TEST_125" } } };
          }
          return { updateDiscussion: { discussion: { id: "D_kwDO_TEST_125", number: 125, url: "https://github.com/WORLD-OF-METARANG/metarang-media/discussions/125" } } };
        },
      },
      {
        taskUid: "MR-README-01-WAVE1",
        repoSlug: "shared-sdk",
        activityTitle: "docs(i18n-readme): 7-language README, GEMINI.md & AUDIT-v2026.12.19-R3 sync",
        githubLogin: "hosseinqadiri",
        citizenId: "HM-2000001",
        baseScore: 2000,
        qExec: 1.25,
        finalXp: 2500,
        prUrl: "https://github.com/WORLD-OF-METARANG/shared-sdk/pull/5",
        prBody: "- Synced `README.md` and `docs/i18n/README.fa.md` across 7 locales",
        scienceBranch: "shared-client-runtime-sdk",
      }
    );

    assert.equal(syncRes.ok, true);
    assert.equal(syncRes.discussionUpdated, true);
    assert.equal(graphqlCalls.length, 2);
    const updatedItem = savedQueueJson.items[0];
    assert.equal(updatedItem.badgePrefix, "COMPLETED");
    assert.equal(updatedItem.specialistGithub, "hosseinqadiri");
    assert.equal(updatedItem.citizenId, "HM-2000001");
    assert.equal(updatedItem.finalXp, 2500);
    assert.equal(updatedItem.sourceUrl, "https://github.com/WORLD-OF-METARANG/shared-sdk/pull/5");
    assert.ok(updatedItem.titleEn.startsWith("[COMPLETED]"));
    assert.ok(updatedItem.summaryEn.includes("shared-client-runtime-sdk"));
  });
});
