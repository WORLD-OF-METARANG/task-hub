import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  normalizeRepoSlug,
  resolveFanoutTargets,
  computeProgressRatio,
  buildMirroredSubIssueBody,
} from "../src/fanout-utils.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");

describe("WORLD-OF-METARANG Task Hub 39-Repo Sub-Issue Fan-Out Engine", () => {
  const registry = JSON.parse(
    fs.readFileSync(path.join(HUB_ROOT, "schema/repo-registry.json"), "utf8")
  );

  it("normalizes org-prefixed slugs, backticks, URLs, and NONE sentinel cleanly", () => {
    assert.equal(normalizeRepoSlug("WORLD-OF-METARANG/ci-actions"), "ci-actions");
    assert.equal(normalizeRepoSlug("`WORLD-OF-METARANG/security-http3-api`"), "security-http3-api");
    assert.equal(normalizeRepoSlug("NONE"), "");
    assert.equal(normalizeRepoSlug("all-39-repos"), "ALL-39-REPOS");
  });

  it("resolves SPLIT_PER_REPO and ALL-39-REPOS targets excluding task-hub master container", () => {
    const dual = resolveFanoutTargets({
      targetRepo: "WORLD-OF-METARANG/github-bale-router",
      sharedRepos: "WORLD-OF-METARANG/task-hub, NONE",
      fanoutMode: "SPLIT_PER_REPO",
      hubRepo: "task-hub",
      repoRegistry: registry,
    });
    assert.deepEqual(dual, ["github-bale-router"]);

    const all38Peers = resolveFanoutTargets({
      targetRepo: "WORLD-OF-METARANG/task-hub",
      sharedRepos: "ALL-39-REPOS",
      fanoutMode: "SPLIT_PER_REPO",
      hubRepo: "task-hub",
      repoRegistry: registry,
    });
    assert.equal(all38Peers.length, registry.repositories.length - 1);
    assert.ok(!all38Peers.includes("task-hub"));
    assert.ok(all38Peers.includes("code-graph"));
    assert.ok(all38Peers.includes("github-bale-router"));
    assert.ok(all38Peers.includes("multiverse-foundation"));
  });

  it("builds structured METARANG-HUB-META sub-issue body and proportional base_score", () => {
    const body = buildMirroredSubIssueBody({
      hubRepo: "task-hub",
      orgName: "WORLD-OF-METARANG",
      hubIssue: {
        number: 20,
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/20",
        body: "<!-- METARANG-HUB-META {\"task_uid\":\"MR-INFRA-04-WORKER\"} -->\n### الزامات\nتست توزیع",
      },
      parentMeta: {
        task_uid: "MR-INFRA-04-WORKER",
        epic_uid: "EP-INFRA-00",
        target_repo: "github-bale-router",
        shared_repos: "task-hub",
        tier: "L4-architect",
        base_score: 1900,
      },
      repoSlug: "github-bale-router",
      peerList: ["github-bale-router"],
      fanoutMode: "SPLIT_PER_REPO",
    });

    assert.ok(body.includes('"task_uid":"MR-INFRA-04-WORKER"'));
    assert.ok(body.includes('"parent_hub_issue":20'));
    assert.ok(body.includes('"base_score":950'));
    assert.equal(computeProgressRatio(0, 2), "0/2");
  });
});

import { test as stageQueueTest } from "node:test";
import stageAssert from "node:assert/strict";
import {
  computeSlaDeliveryBadge,
  renderBacklinkMarkdownCard,
  renderBilingualDiscussionPayload,
} from "../src/staged-publication-queue.js";

stageQueueTest("computeSlaDeliveryBadge classifies On-Time vs Delayed deliveries accurately", () => {
  stageAssert.equal(computeSlaDeliveryBadge("2026-12-17T08:00:00Z", "2026-12-18T08:00:00Z", "", 3).status, "ON_TIME");
  stageAssert.equal(computeSlaDeliveryBadge("2026-12-10T08:00:00Z", "2026-12-18T08:00:00Z", "", 2).status, "DELAYED");
});

stageQueueTest("renderBilingualDiscussionPayload embeds EN/FA sections, XP, SLA & Schema.org JSON-LD + backlink card", () => {
  const out = renderBilingualDiscussionPayload({
    canonicalId: "DELIVERY:MR-INFRA-07-CONTRACTS",
    eventKind: "TASK_DELIVERY",
    badgePrefix: "TASK DELIVERY",
    uid: "MR-INFRA-07-CONTRACTS",
    targetRepo: "shared-contracts",
    titleEn: "11-Contract ABI & 7-Language Registry Completed",
    titleFa: "تکمیل پایپ‌لاین ABI و موتور ۷ زبانه",
    specialistGithub: "hosseinqadiri",
    citizenId: "HM-2000001",
    baseScore: 1900,
    qExec: 1.24,
    finalXp: 4106.6,
    createdAt: "2026-12-17T08:00:00Z",
    mergedAt: "2026-12-18T08:30:00Z",
    estimatedDays: 3,
    summaryEn: "All 4 repositories passed security gates.",
    summaryFa: "هر ۴ مخزن با موفقیت از گیت‌های چهارگانه عبور کردند.",
  });
  stageAssert.ok(out.body.includes('"@type": "TechArticle"'));
  stageAssert.ok(renderBacklinkMarkdownCard("https://github.com/WORLD-OF-METARANG/metarang-media/discussions/30", 30, "MR-INFRA-07-CONTRACTS", "shared-contracts").includes("metarang-media#30"));
});

import { handleExternalMediaPublish } from "../src/media-discussions.js";

stageQueueTest("handleExternalMediaPublish blocks Sheet-to-Discussion publishing with HTTP 423 Locked by default", async () => {
  const req = new Request("https://worker.metarang.com/api/media/publish", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: "Bearer test_key" },
    body: JSON.stringify({ category_slug: "news", title_en: "Attempt from sheet" }),
  });
  const helpers = {
    verifyApiKey: () => true,
    jsonResp: (obj, status = 200) => new Response(JSON.stringify(obj), { status }),
  };
  const res = await handleExternalMediaPublish(req, {}, helpers);
  stageAssert.equal(res.status, 423);
  const data = await res.json();
  stageAssert.equal(data.error, "SHEET_TO_DISCUSSION_PUBLISH_LOCKED");
});

import { processNextQueuedDiscussionTick, enqueueStagedMediaDiscussionItem } from "../src/staged-publication-queue.js";

stageQueueTest("processNextQueuedDiscussionTick publishes next QUEUED item with >350w/lang & posts backlink via ghFetch", async () => {
  const words400En = Array.from({ length: 390 }, (_, i) => `architecture_module_${i}`).join(" ");
  const words400Fa = Array.from({ length: 390 }, (_, i) => `معماری_میکروسرویس_${i}`).join(" ");
  const mockQueue = {
    items: [
      {
        canonicalId: "DELIVERY:MR-INFRA-12-DEEP-DISC",
        categorySlug: "task-deliveries",
        eventKind: "TASK_DELIVERY",
        badgePrefix: "TASK DELIVERY",
        uid: "MR-INFRA-12-DEEP-DISC",
        targetRepo: "metarang-media",
        titleEn: "Uncapped Long-Form Discussion Engine",
        titleFa: "موتور دیسکاشن عمیق مستندمحور",
        summaryEn: words400En,
        summaryFa: words400Fa,
        status: "QUEUED",
        sheetRow: 28,
        specialistGithub: "hosseinqadiri",
        citizenId: "HM-2000001",
        baseScore: 1950,
        qExec: 1.24,
        finalXp: 2418,
        hubIssueNumber: 68,
      }
    ]
  };
  let savedQueue = null;
  let commentedPaths = [];
  const helpers = {
    getRepoFile: async (_env, repo) => {
      if (repo === "metarang-media") {
        return { sha: "s1", text: JSON.stringify({ repository_id: "R_1", categories: { "task-deliveries": "DIC_1" } }) };
      }
      return { sha: "qsha1", text: JSON.stringify(mockQueue) };
    },
    ghGraphQL: async () => ({
      createDiscussion: { discussion: { id: "D_32", number: 32, url: "https://github.com/WORLD-OF-METARANG/metarang-media/discussions/32" } }
    }),
    putRepoFile: async (_env, _repo, _path, content) => { savedQueue = JSON.parse(content); },
    ghFetch: async (_env, apiPath) => {
      if (String(apiPath).includes("/comments")) commentedPaths.push(apiPath);
      return { ok: true };
    },
  };
  const out = await processNextQueuedDiscussionTick({ GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" }, helpers);
  stageAssert.equal(out.ok, true);
  stageAssert.equal(out.discussion.number, 32);
  stageAssert.equal(savedQueue.items[0].status, "PUBLISHED");
  stageAssert.equal(commentedPaths.length, 1);
});

stageQueueTest("enqueueStagedMediaDiscussionItem appends new task/delivery idempotently at next sheetRow with >350w/lang", async () => {
  let stored = { items: [{ canonicalId: "EXISTING:1", sheetRow: 2, status: "PUBLISHED" }] };
  const helpers = {
    getRepoFile: async () => ({ sha: "s1", text: JSON.stringify(stored) }),
    putRepoFile: async (_e, _r, _p, txt) => { stored = JSON.parse(txt); },
  };
  const r1 = await enqueueStagedMediaDiscussionItem({ HUB_REPO: "task-hub" }, helpers, {
    canonicalId: "TASK:MR-TEST-99",
    categorySlug: "tasks",
    uid: "MR-TEST-99",
    targetRepo: "audit-engine",
    titleEn: "[OPEN TASK] MR-TEST-99: Sample Audit Verification Task",
    titleFa: "[MR-TEST-99] تسک آزمایشی راستی‌آزمایی موتور بازرسی",
    baseScore: 950,
    sourceUrl: "https://github.com/WORLD-OF-METARANG/task-hub/issues/99",
  });
  stageAssert.equal(r1.ok, true);
  stageAssert.equal(r1.sheetRow, 3);
  stageAssert.equal(stored.items.length, 2);
  stageAssert.ok(stored.items[1].proseWordsEn >= 355);
  stageAssert.ok(stored.items[1].proseWordsFa >= 355);
});
