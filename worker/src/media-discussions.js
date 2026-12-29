// WORLD-OF-METARANG Phase 4: Automated Bilingual Discussions, Live Credit Ledger & Tree Archival
import { resolveActiveRepoCount, toPersianDigits } from "./staged-publication-queue.js";

const MEDIA_REPO = "metarang-media";

function getIsoWeek(date) {
  const d = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  const weekNo = Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
  return `W${String(weekNo).padStart(2, "0")}`;
}

async function loadMediaConfig(env, helpers) {
  const [catFile, stateFile, weightsFile, channelsFile] = await Promise.all([
    helpers.getRepoFile(env, MEDIA_REPO, "config/discussion-categories.json", "main"),
    helpers.getRepoFile(env, MEDIA_REPO, "archives/state.json", "main"),
    helpers.getRepoFile(env, MEDIA_REPO, "config/scoring-weights.json", "main"),
    helpers.getRepoFile(env, MEDIA_REPO, "config/media-channels.json", "main"),
  ]);
  return {
    categoriesCfg: JSON.parse(catFile.text),
    state: JSON.parse(stateFile.text),
    stateSha: stateFile.sha,
    weights: JSON.parse(weightsFile.text).weights,
    channelsCfg: JSON.parse(channelsFile.text),
  };
}

async function createDiscussion(env, helpers, repositoryId, categoryId, title, body) {
  const mutation = `
    mutation($repoId: ID!, $catId: ID!, $title: String!, $body: String!) {
      createDiscussion(input: { repositoryId: $repoId, categoryId: $catId, title: $title, body: $body }) {
        discussion { id number url }
      }
    }
  `;
  const res = await helpers.ghGraphQL(env, mutation, {
    repoId: repositoryId,
    catId: categoryId,
    title,
    body,
  });
  return res?.createDiscussion?.discussion || null;
}

async function updateDiscussion(env, helpers, discussionId, title, body) {
  const mutation = `
    mutation($id: ID!, $title: String!, $body: String!) {
      updateDiscussion(input: { discussionId: $id, title: $title, body: $body }) {
        discussion { id url }
      }
    }
  `;
  const res = await helpers.ghGraphQL(env, mutation, { id: discussionId, title, body });
  return res?.updateDiscussion?.discussion || null;
}

export async function handleExternalMediaPublish(request, env, helpers) {
  if (String(env?.ALLOW_SHEET_TO_DISCUSSION_PUBLISH || "false").toLowerCase() !== "true") {
    return helpers.jsonResp({
      ok: false,
      error: "SHEET_TO_DISCUSSION_PUBLISH_LOCKED",
      message: "Direct publishing from Google Sheets to GitHub Discussions is temporarily disabled per governance policy."
    }, 423);
  }
  if (!helpers.verifyApiKey(request, env)) {
    return helpers.jsonResp({ error: "Unauthorized" }, 401);
  }
  const payload = await request.json();
  const { category_slug, title_en, summary_en, body_fa, source_url, tags = [] } = payload;
  if (!category_slug || !title_en) {
    return helpers.jsonResp({ error: "category_slug and title_en are required" }, 400);
  }

  const { categoriesCfg } = await loadMediaConfig(env, helpers);
  const catId = categoriesCfg.categories[category_slug];
  if (!catId) {
    return helpers.jsonResp({ error: `Unknown category_slug: ${category_slug}` }, 400);
  }

  const body = [
    `## 🌐 English Summary`,
    summary_en || title_en,
    "",
    source_url ? `🔗 **Reference / Source:** ${source_url}` : "",
    tags.length ? `🏷️ **Tags:** ${tags.map((t) => `\`${t}\``).join(" ")}` : "",
    "",
    "---",
    "",
    `## 🇮🇷 شرح فارسی`,
    body_fa || "جزئیات تکمیلی از طریق سامانه متارنگ منتشر شده است.",
    "",
    `> *Auto-published by WORLD-OF-METARANG Media Engine at ${new Date().toISOString()}*`,
  ].filter(Boolean).join("\n");

  const disc = await createDiscussion(env, helpers, categoriesCfg.repository_id, catId, title_en, body);
  return helpers.jsonResp({ status: "published", category: category_slug, discussion: disc });
}

export function isMediaRelevantWebhookEvent(event, payload, env) {
  const evt = String(event || "").trim().toLowerCase();
  const action = String(payload?.action || "").trim().toLowerCase();
  if (evt === "star" && action === "created") return true;
  if (evt === "discussion" && action === "created") return true;
  if (evt === "discussion_comment" && action === "created") return true;
  if (evt === "release" && action === "published") return true;
  if (evt === "issues" && action === "labeled") {
    const allLabels = (payload?.issue?.labels || []).map((l) => String(l?.name || l || "").toLowerCase());
    if (allLabels.includes("stage:triage")) return false;
    const labelName = String(payload?.label?.name || "").toLowerCase();
    return labelName.includes("bug") || labelName.includes("feature") || labelName === "status:approved";
  }
  return false;
}

export async function handleMediaWebhookEvent(event, payload, env, helpers) {
  const repoName = payload.repository?.name;
  const sender = payload.sender?.login;
  const isGovTaskPublish = event === "issues" && repoName === env.HUB_REPO && ["opened", "labeled"].includes(payload.action);
  if (!sender || (sender.endsWith("[bot]") && !isGovTaskPublish)) return null;

  // Short-circuit BEFORE 4 GitHub GETs (loadMediaConfig) unless event/label actually targets metarang-media publication or credit accrual
  if (!isMediaRelevantWebhookEvent(event, payload, env)) {
    return null;
  }

  const { categoriesCfg, state, stateSha, weights } = await loadMediaConfig(env, helpers);
  let pointsToAdd = 0;
  let activityType = null;

  // 1. Track Stars & Discussion engagement in Live Credit Ledger
  if (event === "star" && payload.action === "created") {
    pointsToAdd = weights.repo_star || 2;
    activityType = "repo_star";
  } else if (event === "discussion" && payload.action === "created") {
    pointsToAdd = weights.discussion_created || 10;
    activityType = "discussion_created";
  } else if (event === "discussion_comment" && payload.action === "created") {
    pointsToAdd = weights.discussion_comment || 4;
    activityType = "discussion_comment";
  }

  // 2. Milestone Publications (Release / Verified Bug / Feature)
  if (event === "release" && payload.action === "published") {
    pointsToAdd = weights.release_published || 30;
    activityType = "release_published";
    const rel = payload.release;
    const title = `[Release] ${repoName} ${rel.tag_name}: ${rel.name || "New Production Release"}`;
    const body = [
      `## 🚀 New Release in \`${env.GITHUB_ORG}/${repoName}\``,
      `- **Version:** \`${rel.tag_name}\``,
      `- **Published by:** @${sender}`,
      `- **Release Link:** ${rel.html_url}`,
      "",
      rel.body || "_No release notes provided._",
      "",
      "---",
      `## 🇮🇷 انتشار نسخه جدید`,
      `نسخه **\`${rel.tag_name}\`** از مخزن **\`${repoName}\`** با موفقیت منتشر شد.`,
    ].join("\n");
    await createDiscussion(env, helpers, categoriesCfg.repository_id, categoriesCfg.categories.technologies, title, body);
  }

  if (event === "issues" && payload.action === "labeled") {
    const labelName = (payload.label?.name || "").toLowerCase();
    const iss = payload.issue;
    let targetSlug = null;
    if (labelName.includes("bug")) {
      targetSlug = "bugs";
      pointsToAdd = weights.bug_reported_verified || 15;
      activityType = "bug_reported_verified";
    } else if (labelName.includes("feature") || labelName === "status:approved") {
      targetSlug = labelName === "status:approved" ? "tasks" : "features";
      pointsToAdd = weights.feature_proposed_approved || 20;
      activityType = "feature_proposed_approved";
    }
    if (targetSlug) {
      const title = `[${targetSlug.toUpperCase()}] ${repoName} (Issue-${iss.number}): ${iss.title}`;
      const body = [
        `## 🌐 Tracked ${targetSlug === "bugs" ? "Bug" : "Feature"} in \`${repoName}\``,
        `- **Issue:** ${iss.html_url}`,
        `- **Author:** @${iss.user?.login || sender}`,
        `- **Label:** \`${payload.label.name}\``,
        "",
        "---",
        `## 🇮🇷 گزارش ثبت‌شده`,
        `این مورد در مخزن **\`${repoName}\`** ثبت و تأیید شد. جزئیات کامل در لینک ایشو قابل مشاهده است.`,
      ].join("\n");
      await createDiscussion(env, helpers, categoriesCfg.repository_id, categoriesCfg.categories[targetSlug], title, body);
    }
  }

  if (pointsToAdd > 0 && activityType) {
    const userEntry = state.activity_events[sender] || { total: 0, breakdown: {}, last_activity: null };
    userEntry.total += pointsToAdd;
    userEntry.breakdown[activityType] = (userEntry.breakdown[activityType] || 0) + 1;
    userEntry.last_activity = `${activityType} on ${repoName || MEDIA_REPO} (${new Date().toISOString()})`;
    state.activity_events[sender] = userEntry;
    state.updated_at = new Date().toISOString();

    await helpers.putRepoFile(
      env,
      MEDIA_REPO,
      "archives/state.json",
      JSON.stringify(state, null, 2),
      `chore(ledger): +${pointsToAdd} pts for @${sender} (${activityType})`,
      "main",
      stateSha
    );
  }

  return { activityType, pointsToAdd };
}

export function invalidateMediaDigestCache() {
  if (globalThis.__METARANG_TASK_HUB_STATE?.mediaDigestCache) {
    globalThis.__METARANG_TASK_HUB_STATE.mediaDigestCache = { lastDigest: "", checkedAt: 0 };
  }
  globalThis.__METARANG_MEDIA_DIGEST_CACHE = { lastDigest: "", checkedAt: 0 };
}

export async function runMediaCronTick(env, helpers) {
  const now = new Date();
  const yyyy = String(now.getUTCFullYear());
  const mm = String(now.getUTCMonth() + 1).padStart(2, "0");
  const dd = String(now.getUTCDate()).padStart(2, "0");
  const week = getIsoWeek(now);
  const archiveDir = `archives/${yyyy}/${mm}/${week}/${dd}`;

  const { categoriesCfg, state, stateSha, channelsCfg } = await loadMediaConfig(env, helpers);

  // 1. Read verified completions from task-hub
  let completions = [];
  try {
    const compFile = await helpers.getRepoFile(env, env.HUB_REPO, "ledger/verified-completions.json", env.HUB_BRANCH);
    completions = JSON.parse(compFile.text).completions || [];
  } catch (_) {}

  // 2. Aggregate Specialist Rankings (KPI Ledger + All Org Activities)
  const board = {};
  for (const c of completions) {
    const u = c.github;
    if (!board[u]) board[u] = { github: u, citizen_id: c.citizen_id || "—", score: 0, last_activity: c.merged_at };
    board[u].score += Number(c.final_score || 0);
    if (c.merged_at && (!board[u].last_activity || c.merged_at > board[u].last_activity)) {
      board[u].last_activity = `PR merged on ${c.target_repo} (${c.merged_at})`;
    }
  }
  for (const [u, act] of Object.entries(state.activity_events || {})) {
    if (!board[u]) board[u] = { github: u, citizen_id: "—", score: 0, last_activity: act.last_activity };
    board[u].score += Number(act.total || 0);
    if (act.last_activity) board[u].last_activity = act.last_activity;
  }

  const ranked = Object.values(board).sort((a, b) => b.score - a.score);
  const rankRows = ranked.length
    ? ranked.map((r, i) => `| #${i + 1} | @${r.github} | \`${r.citizen_id}\` | **${Math.round(r.score)}** | ${r.last_activity || "—"} |`).join("\n")
    : "| — | _Awaiting first verified activity_ | — | 0 | — |";

  const activeRepoCount = await resolveActiveRepoCount(env, helpers);
  const activeRepoCountFa = toPersianDigits(activeRepoCount);
  const rankTitle = "🏅 Live Specialist Rankings & International Credit Leaderboard | رتبه‌بندی زنده متخصصان";
  const rankBody = [
    `## 🌐 WORLD OF METARANG — Live Specialist Rankings`,
    `> Updated automatically every 30 minutes | Last sync: \`${now.toISOString()}\``,
    "",
    "| Rank | Specialist | Citizen ID | Total Credit | Last Verified Activity |",
    "| :---: | :--- | :---: | :---: | :--- |",
    rankRows,
    "",
    "---",
    "## 🇮🇷 رتبه‌بندی تخصصی و اعتبار زنده شهروندان",
    `این جدول هر ۳۰ دقیقه بر اساس کل فعالیت‌های تأییدشده در ${activeRepoCountFa} مخزن (مرج کد، رفع باگ، فیچر، انتشار نسخه، دیسکاشن و ستاره‌گذاری) بروزرسانی و در ساختار درختی بایگانی می‌شود.`,
  ].join("\n");

  // 3. Probe Active Media & External API health
  const mediaStatuses = [];
  const defaultHeaders = {
    "User-Agent": "Mozilla/5.0 (compatible; MetaRangBot/2.1; +https://metarang.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
  };

  for (const ch of channelsCfg.channels || []) {
    if (!ch.enabled) continue;
    let status = "CONFIGURED";
    let latest_post = null;

    if (ch.platform === "medium" && ch.handle) {
      try {
        const rssUrl = `https://medium.com/feed/${ch.handle}`;
        const res = await fetch(rssUrl, {
          method: "GET",
          headers: { ...defaultHeaders, Accept: "application/rss+xml, application/xml, text/xml" }
        });
        if (res.ok) {
          const xml = await res.text();
          const m = xml.match(/<item>[\s\S]*?<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?<\/title>/i);
          latest_post = m ? m[1].trim() : null;
          status = `ONLINE (RSS ${res.status})`;
        } else {
          status = `DEGRADED (${res.status})`;
        }
      } catch {
        status = "UNREACHABLE";
      }
    } else if (ch.platform === "linkedin" && ch.url) {
      try {
        const res = await fetch(ch.url, { method: "GET", headers: defaultHeaders });
        if (res.ok) {
          status = `ONLINE (${res.status})`;
        } else if (res.status === 999) {
          status = "ONLINE (Protected 999)";
        } else {
          status = `DEGRADED (${res.status})`;
        }
      } catch {
        status = "UNREACHABLE";
      }
    } else if (ch.url) {
      try {
        const res = await fetch(ch.url, { method: "HEAD", headers: defaultHeaders });
        status = res.ok ? `ONLINE (${res.status})` : `DEGRADED (${res.status})`;
      } catch {
        status = "UNREACHABLE";
      }
    }

    const entry = { ...ch, status, checked_at: now.toISOString() };
    if (latest_post) entry.latest_post = latest_post;
    mediaStatuses.push(entry);
  }

  const mediaRows = mediaStatuses
    .map((m) => `| **${m.id}** | ${m.platform} | ${m.url || m.handle || "—"} | \`${m.status}\` |`)
    .join("\n");

  const mediaTitle = "📡 Active Media Channels & Real-Time Health Status | وضعیت لحظه‌ای رسانه‌های فعال";
  const mediaBody = [
    `## 🌐 Active Media & Ecosystem Reach Status`,
    `> Updated automatically every 30 minutes | Last sync: \`${now.toISOString()}\``,
    "",
    "| Channel | Platform | Endpoint / Handle | Status |",
    "| :--- | :---: | :--- | :---: |",
    mediaRows,
    "",
    "---",
    "## 🇮🇷 وضعیت رسانه‌های فعال متارنگ",
    "آمار سلامت و انتشار رسانه‌های رسمی هر ۳۰ دقیقه پایش شده و در `archives/YYYY/MM/Wxx/DD/` بایگانی می‌گردد.",
  ].join("\n");

  // 4. Digest-First Guard: skip live Discussion edits & commits when snapshot is unchanged
  const stableMediaStatuses = mediaStatuses.map(({ checked_at, ...rest }) => rest);
  const snapshotPayload = JSON.stringify({ ranked, mediaStatuses: stableMediaStatuses });
  const hasBothLiveThreads = Boolean(
    state.live_threads?.specialist_rankings_id && state.live_threads?.active_media_status_id
  );
  if (snapshotPayload === state.last_archive_hash && hasBothLiveThreads) {
    return {
      ok: true,
      status: "MEDIA_SNAPSHOT_UNCHANGED_IDLE",
      archive_dir: archiveDir,
      specialists: ranked.length,
      channels: mediaStatuses.length,
      kv_writes: 0,
      kv_lists: 0,
    };
  }

  // 5. Upsert (Edit in-place) Live Discussion Threads ONLY when state/snapshot changed
  let stateChanged = false;
  if (state.live_threads.specialist_rankings_id) {
    await updateDiscussion(env, helpers, state.live_threads.specialist_rankings_id, rankTitle, rankBody);
  } else {
    const d = await createDiscussion(env, helpers, categoriesCfg.repository_id, categoriesCfg.categories["specialist-rankings"], rankTitle, rankBody);
    if (d?.id) {
      state.live_threads.specialist_rankings_id = d.id;
      stateChanged = true;
    }
  }

  if (state.live_threads.active_media_status_id) {
    await updateDiscussion(env, helpers, state.live_threads.active_media_status_id, mediaTitle, mediaBody);
  } else {
    const d = await createDiscussion(env, helpers, categoriesCfg.repository_id, categoriesCfg.categories["active-media-status"], mediaTitle, mediaBody);
    if (d?.id) {
      state.live_threads.active_media_status_id = d.id;
      stateChanged = true;
    }
  }

  // 6. Tree-Structured Archival (only commit if snapshot changed)
  if (snapshotPayload !== state.last_archive_hash) {
    const putSafe = async (path, obj, msg) => {
      let sha;
      try {
        sha = (await helpers.getRepoFile(env, MEDIA_REPO, path, "main")).sha;
      } catch (_) {}
      await helpers.putRepoFile(env, MEDIA_REPO, path, JSON.stringify(obj, null, 2), msg, "main", sha);
    };

    await putSafe(
      `${archiveDir}/specialist-rankings.json`,
      { timestamp: now.toISOString(), total_specialists: ranked.length, rankings: ranked },
      `chore(archive): update ${archiveDir}/specialist-rankings.json`
    );
    await putSafe(
      `${archiveDir}/media-status.json`,
      { timestamp: now.toISOString(), channels: mediaStatuses },
      `chore(archive): update ${archiveDir}/media-status.json`
    );

    state.last_archive_hash = snapshotPayload;
    state.updated_at = now.toISOString();
    stateChanged = true;
  }

  if (stateChanged) {
    await helpers.putRepoFile(
      env,
      MEDIA_REPO,
      "archives/state.json",
      JSON.stringify(state, null, 2),
      `chore(state): sync live discussion IDs & archive hash (${yyyy}-${mm}-${dd})`,
      "main",
      stateSha
    );
  }

  return { ok: true, archive_dir: archiveDir, specialists: ranked.length, channels: mediaStatuses.length };
}
