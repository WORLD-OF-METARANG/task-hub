// MR-INFRA-12-DEEP-DISC: Uncapped (>350 Words/Lang) Evidence-Driven Gemini Synthesis Engine, 10-Min Queue & Back-Links
import {
  appendSkipCi,
  isConflict409Error,
  slimQueueDocForOperationalWrite,
} from "./github-ledger-io.js";
import { triggerSheetsManifestRefresh } from "./sheets-manifest-dispatch.js";
import { withMediaDispatchIdempotency } from "./media-dispatch-idempotency.js";

export const MIN_PROSE_WORDS_PER_LANG = 351;
const PUBLISHING_CLAIM_TTL_MS = 15 * 60 * 1000;

export const METARANG_LOCKED_GLOSSARY = Object.freeze({
  "WORLD-OF-METARANG": "WORLD-OF-METARANG",
  "Metaverse Rang": "متاورس رنگ (Metaverse Rang)",
  "MetaRang": "متارنگ (MetaRang)",
  "Time-Tunnel SSO": "احراز هویت تونل زمان (Time-Tunnel SSO)",
  "Stability Share": "واحد سهم پایداری (Stability Share)",
  "Task-Hub": "Task-Hub",
  "CodeGraphRPC": "CodeGraphRPC",
  "Zero-Override": "Zero-Override",
  "PSC": "PSC",
  "PSD": "PSD",
  "Arbitrum One": "Arbitrum One",
});

export function countPureProseWords(markdownText) {
  const stripped = String(markdownText || "")
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/<!--[\s\S]*?-->/g, " ")
    .replace(/^\|.*\|$/gm, " ")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/[#>*_`~\[\]()]/g, " ");
  return stripped.trim().split(/\s+/).filter((tok) => tok.length > 1).length;
}

export function computeSlaDeliveryBadge(createdAtIso, mergedAtIso, slaDueIso, estimatedDays = 3) {
  const mergedMs = mergedAtIso ? Date.parse(mergedAtIso) : Date.now();
  let budgetDeadlineMs = slaDueIso ? Date.parse(slaDueIso) : NaN;
  if (Number.isNaN(budgetDeadlineMs)) {
    const startMs = createdAtIso ? Date.parse(createdAtIso) : mergedMs;
    budgetDeadlineMs = startMs + Math.max(1, Number(estimatedDays || 3)) * 86400 * 1000;
  }
  const varianceHours = Math.round(((mergedMs - budgetDeadlineMs) / 3600000) * 10) / 10;
  const onTime = varianceHours <= 0;
  return {
    status: onTime ? "ON_TIME" : "DELAYED",
    labelEn: onTime ? `ON-TIME (${Math.abs(varianceHours)}h ahead of SLA)` : `DELAYED (+${varianceHours}h past SLA)`,
    labelFa: onTime ? `بدون تأخیر (${Math.abs(varianceHours)} ساعت زودتر از مهلت SLA)` : `با تأخیر (${varianceHours} ساعت پس از مهلت SLA)`,
    varianceHours,
  };
}

export async function enrichWithGeminiEvidenceEngine(item, env, helpers) {
  const enWords = countPureProseWords(item.summaryEn);
  const faWords = countPureProseWords(item.summaryFa);
  if (enWords >= MIN_PROSE_WORDS_PER_LANG && faWords >= MIN_PROSE_WORDS_PER_LANG && !item.forceGeminiRefresh) {
    return item;
  }
  if (!env?.GEMINI_API_KEY) {
    return item;
  }

  // Harvest real GitHub evidence (handoff README + PR diff metadata if URL exists)
  let handoffText = "";
  try {
    const hf = await helpers.getRepoFile(env, item.targetRepo, `docs/tasks/${item.uid}/README.md`, "main");
    handoffText = String(hf?.text || "").slice(0, 3500);
  } catch {}

  const glossaryLines = Object.entries(METARANG_LOCKED_GLOSSARY)
    .map(([k, v]) => `- ${k} -> ${v}`)
    .join("\n");

  const { buildPublicationSystemInstruction, wrapUntrustedSource, sanitizePublicationText } = await import("./publication-prompt-sanitizer.js");
  const systemInstruction = buildPublicationSystemInstruction(glossaryLines);
  const userTurn = wrapUntrustedSource({
    uid: item.uid,
    category: item.categorySlug,
    targetRepo: item.targetRepo,
    titleEn: item.titleEn,
    titleFa: item.titleFa,
    seedEn: item.summaryEn,
    seedFa: item.summaryFa,
    specialistGithub: item.specialistGithub,
    citizenId: item.citizenId,
    finalXp: item.finalXp,
    sourceUrl: item.sourceUrl,
    handoffReadme: handoffText,
  });

  try {
    const apiUrl = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent";
    const resp = await fetch(apiUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": String(env.GEMINI_API_KEY),
      },
      body: JSON.stringify({
        system_instruction: { parts: [{ text: systemInstruction }] },
        contents: [{ role: "user", parts: [{ text: userTurn }] }],
        generationConfig: { responseMimeType: "application/json", temperature: 0.25 },
      }),
    });
    if (resp.ok) {
      const data = await resp.json();
      const rawJson = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
      const parsed = JSON.parse(rawJson);
      const cleanEn = sanitizePublicationText(parsed.summaryEn);
      const cleanFa = sanitizePublicationText(parsed.summaryFa);
      if (
        countPureProseWords(cleanEn) >= MIN_PROSE_WORDS_PER_LANG &&
        countPureProseWords(cleanFa) >= MIN_PROSE_WORDS_PER_LANG
      ) {
        item.summaryEn = cleanEn;
        item.summaryFa = cleanFa;
      }
    }
  } catch {}
  return item;
}

export function formatHubIssueRef(issueNumber, verb = "Refs", org = "WORLD-OF-METARANG", hubRepo = "task-hub") {
  const num = Number(issueNumber);
  if (!Number.isInteger(num) || num <= 0) {
    throw new Error(`Invalid hub issue number: ${issueNumber}`);
  }
  const cleanVerb = ["Refs", "Closes", "Fixes", "Resolves"].includes(verb) ? verb : "Refs";
  return `${cleanVerb} ${org}/${hubRepo}#${num}`;
}

export function buildCanonicalDeliveryId(repoSlug, taskUid, prNumber = null) {
  const cleanRepo = String(repoSlug || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const cleanUid = String(taskUid || "TASK").trim().toUpperCase();
  const num = Number(prNumber || 0);
  if (Number.isInteger(num) && num > 0) {
    return `DELIVERY:${cleanRepo}:${cleanUid}:PR-${num}`;
  }
  return `DELIVERY:${cleanRepo}:${cleanUid}`;
}

export function formatCleanEntityRef(repoSlug, number, kind = "PR") {
  const cleanRepo = String(repoSlug || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const num = Number(number);
  const label = String(kind || "PR").trim().toLowerCase() === "issue" ? "Issue" : "PR";
  if (!Number.isInteger(num) || num <= 0) {
    return cleanRepo;
  }
  return `${cleanRepo} (${label}-${num})`;
}

export function sanitizeHashEntityRefs(text, defaultKind = "PR") {
  if (!text) return "";
  const label = String(defaultKind || "PR").trim().toLowerCase() === "issue" ? "Issue" : "PR";
  return String(text)
    .replace(
      /(issue|issues|closes|fixes|resolves|refs|ایشو)\s+((?:[a-zA-Z0-9._-]+\/)?[a-zA-Z0-9._-]+)#(\d+)\b/gi,
      (_m, verb, repoRef, num) => `${verb} ${repoRef} (Issue-${num})`
    )
    .replace(
      /\b([a-zA-Z0-9][a-zA-Z0-9._-]*)#(\d+)\b/g,
      (_m, repoRef, num) => `${repoRef} (${label}-${num})`
    )
    .replace(
      /(تحویل مخزن\s+[a-zA-Z0-9._-]+)\s*\(#(\d+)\)/g,
      (_m, prefix, num) => `${prefix} (PR-${num})`
    );
}

export function normalizeDiscussionTitleParts(rawTitleEn, rawTitleFa, badgePrefix, uid) {
  const cleanBadge = String(badgePrefix || "OPEN TASK").trim().toUpperCase();
  const cleanUid = String(uid || "").trim().toUpperCase();
  const escapedUid = cleanUid.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const defaultRefKind = cleanBadge === "OPEN TASK" ? "Issue" : "PR";

  let cleanEn = sanitizeHashEntityRefs(String(rawTitleEn || cleanUid).trim(), defaultRefKind);
  let prevEn = "";
  while (cleanEn !== prevEn) {
    prevEn = cleanEn;
    cleanEn = cleanEn
      .replace(/^\[(?:OPEN TASK|COMPLETED|TASK DELIVERY|DELIVERY|RELEASE)\]\s*/i, "")
      .trim();
    if (escapedUid) {
      cleanEn = cleanEn.replace(new RegExp(`^\\[?${escapedUid}\\]?\\s*[:\\-–—]?\\s*`, "i"), "").trim();
    }
  }
  if (!cleanEn) cleanEn = cleanUid;

  let cleanFa = sanitizeHashEntityRefs(String(rawTitleFa || cleanUid).trim(), defaultRefKind);
  let prevFa = "";
  while (cleanFa !== prevFa) {
    prevFa = cleanFa;
    cleanFa = cleanFa
      .replace(/^\[(?:تکمیل‌شده|تسک باز|تحویل تسک)\]\s*/i, "")
      .trim();
    if (escapedUid) {
      cleanFa = cleanFa.replace(new RegExp(`^\\[${escapedUid}\\]\\s*`, "i"), "").trim();
    }
  }
  if (!cleanFa) cleanFa = cleanEn;

  const displayFa = cleanBadge === "COMPLETED" || cleanBadge === "TASK DELIVERY"
    ? `[تکمیل‌شده] [${cleanUid}] ${cleanFa}`
    : `[${cleanUid}] ${cleanFa}`;
  const fullDiscussionTitle = `[${cleanBadge}] ${cleanUid}: ${cleanEn} | ${displayFa}`.slice(0, 240);

  return {
    cleanEn,
    cleanFa,
    displayFa,
    fullDiscussionTitle,
  };
}

export function renderBilingualDiscussionPayload(item) {
  const sla = item.eventKind === "TASK_DELIVERY"
    ? computeSlaDeliveryBadge(item.createdAt, item.mergedAt, item.slaDue, item.estimatedDays)
    : null;

  const wordsEn = countPureProseWords(item.summaryEn);
  const wordsFa = countPureProseWords(item.summaryFa);
  const totalProseWords = wordsEn + wordsFa;
  const readMinEn = Math.max(2, Math.ceil(wordsEn / 190));
  const readMinFa = Math.max(2, Math.ceil(wordsFa / 190));
  const readMinTotal = readMinEn + readMinFa;

  if (item.enforceDepthGate && (wordsEn < MIN_PROSE_WORDS_PER_LANG || wordsFa < MIN_PROSE_WORDS_PER_LANG)) {
    throw new Error(`Discussion depth gate failed for ${item.uid}: EN=${wordsEn}w, FA=${wordsFa}w (<${MIN_PROSE_WORDS_PER_LANG}w)`);
  }

  const normalized = normalizeDiscussionTitleParts(item.titleEn, item.titleFa, item.badgePrefix, item.uid);

  const schemaJsonLd = {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    identifier: item.canonicalId,
    headline: `${normalized.cleanEn} | ${normalized.displayFa}`,
    inLanguage: ["en", "fa"],
    wordCount: totalProseWords,
    timeRequired: `PT${readMinTotal}M`,
    datePublished: item.timestampIso || new Date().toISOString(),
    isPartOf: {
      "@type": "SoftwareSourceCode",
      name: `WORLD-OF-METARANG/${item.targetRepo}`,
      codeRepository: `https://github.com/WORLD-OF-METARANG/${item.targetRepo}`,
    },
    ...(item.specialistGithub
      ? {
          author: {
            "@type": "Person",
            name: item.specialistGithub,
            identifier: item.citizenId || "HM-CONTRIBUTOR",
            url: `https://github.com/${item.specialistGithub}`,
          },
        }
      : {}),
  };

  const body = [
    `<!-- METARANG-CANONICAL-DISC-ID: ${item.canonicalId} -->`,
    `<!-- METARANG-SHEET-ROW: ${item.sheetRow || ""} -->`,
    `# 🌐 ${normalized.cleanEn}`,
    `## 🇮🇷 ${normalized.displayFa}`,
    "",
    `> ⏱️ **Estimated Technical Reading Time / زمان مطالعه تخصصی:** ~${readMinEn} min (English: ${wordsEn} words) | ~${readMinFa} دقیقه (فارسی: ${wordsFa} کلمه) — **Total Analytical Depth:** ${totalProseWords} words (Uncapped Standard)`,
    "",
    "| Metric / شاخص | Verified Value / مقدار تأییدشده |",
    "| :--- | :--- |",
    `| **Event Type / نوع فرآیند** | \`${item.eventKind}\` (\`${item.categorySlug || "engineering"}\`) |`,
    `| **Canonical ID / شناسه یکتا** | \`${item.uid}\` (\`${item.canonicalId}\`) |`,
    `| **Repository / مخزن هدف** | [\`WORLD-OF-METARANG/${item.targetRepo}\`](https://github.com/WORLD-OF-METARANG/${item.targetRepo}) |`,
    ...(item.specialistGithub && sla
      ? [
          `| **Specialist / متخصص مجری** | @${item.specialistGithub} (\`${item.citizenId}\`) |`,
          `| **SLA Delivery / وضعیت تحویل زمانی** | **${sla.labelEn}** — **${sla.labelFa}** |`,
          `| **Verified Score / امتیاز ممیزی‌شده** | **\`+${item.finalXp} XP\`** (Base: \`${item.baseScore}\` × KPI \`${item.qExec}\`) |`,
        ]
      : [
          `| **Base Score / امتیاز پایه** | **\`${item.baseScore || "—"} XP\`** (\`${item.tier || "L4-architect"}\`) |`,
        ]),
    ...(item.sourceUrl ? [`| **Primary GitHub Link / لینک مرجع** | ${item.sourceUrl} |`] : []),
    "",
    "---",
    "",
    "## 🇬🇧 Comprehensive Engineering & Operational Analysis (English)",
    "",
    item.summaryEn,
    "",
    "---",
    "",
    "## 🇮🇷 گزارش جامع مهندسی، مکانیزم‌های اجرایی و دستاورد عملیاتی (فارسی)",
    "",
    item.summaryFa,
    "",
    "---",
    "",
    "### 🤖 Structured Crawler Metadata (Schema.org TechArticle JSON-LD for Search & AI Engines)",
    "```json",
    JSON.stringify(schemaJsonLd, null, 2),
    "```",
  ].join("\n");

  return {
    title: normalized.fullDiscussionTitle,
    body,
    sla,
    wordsEn,
    wordsFa,
    totalProseWords,
    schemaJsonLd,
  };
}

export function renderBacklinkMarkdownCard(discussionUrl, discussionNumber, uid, targetRepo) {
  return [
    `### 🔗 ثبت در دیسکاشن رسمی سازمان و رسانه | Official Organization Discussion Back-Link`,
    `- **Canonical Long-Form Discussion:** [WORLD-OF-METARANG/metarang-media#${discussionNumber}](${discussionUrl})`,
    `- **Organization Feed:** [View on WORLD-OF-METARANG Discussions](https://github.com/orgs/WORLD-OF-METARANG/discussions)`,
    `- **Tracked Identifier:** \`${uid}\` (\`WORLD-OF-METARANG/${targetRepo}\`)`,
  ].join("\n");
}

function getQueueIdleCache() {
  if (!globalThis.__METARANG_QUEUE_CRON_CACHE) {
    globalThis.__METARANG_QUEUE_CRON_CACHE = { etag: "", sha: "", empty: false, checkedAt: 0 };
  }
  return globalThis.__METARANG_QUEUE_CRON_CACHE;
}

export function invalidateQueueIdleCache() {
  globalThis.__METARANG_QUEUE_CRON_CACHE = { etag: "", sha: "", empty: false, checkedAt: 0 };
  if (globalThis.__METARANG_TASK_HUB_STATE?.queueIdleCache) {
    globalThis.__METARANG_TASK_HUB_STATE.queueIdleCache = { etag: "", sha: "", empty: false, checkedAt: 0 };
  }
}

export function toPersianDigits(val) {
  const map = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
  return String(val ?? "").replace(/\d/g, (d) => map[Number(d)]);
}

const ACTIVE_REPO_COUNT_CACHE_TTL_MS = 30 * 60 * 1000;

export function invalidateActiveRepoCountCache() {
  globalThis.__METARANG_ACTIVE_REPO_COUNT_CACHE = { count: null, exp: 0 };
}

export async function resolveActiveRepoCount(env, helpers, fallbackCount = 40) {
  if (env && Number.isInteger(Number(env.ACTIVE_REPO_COUNT_OVERRIDE)) && Number(env.ACTIVE_REPO_COUNT_OVERRIDE) > 0) {
    return Number(env.ACTIVE_REPO_COUNT_OVERRIDE);
  }
  const now = Date.now();
  const cached = globalThis.__METARANG_ACTIVE_REPO_COUNT_CACHE;
  if (cached && Number.isInteger(cached.count) && cached.count > 0 && cached.exp > now && !helpers?.bypassRepoCountCache) {
    return cached.count;
  }
  if (helpers && typeof helpers.getRepoFile === "function") {
    try {
      const regFile = await helpers.getRepoFile(
        env,
        env?.HUB_REPO || "task-hub",
        "schema/repo-registry.json",
        env?.HUB_BRANCH || "main"
      );
      if (regFile?.text) {
        const parsed = JSON.parse(regFile.text);
        let count = 0;
        if (Array.isArray(parsed?.repositories) && parsed.repositories.length > 0) {
          count = parsed.repositories.filter(
            (r) => String(r?.migration_status || "active").toLowerCase() !== "archived"
          ).length;
        } else if (Number.isInteger(Number(parsed?.total_repositories)) && Number(parsed.total_repositories) > 0) {
          count = Number(parsed.total_repositories);
        }
        if (count > 0) {
          globalThis.__METARANG_ACTIVE_REPO_COUNT_CACHE = {
            count,
            exp: now + ACTIVE_REPO_COUNT_CACHE_TTL_MS,
          };
          return count;
        }
      }
    } catch {}
  }
  return Number(fallbackCount) || 40;
}

export function resolveQueueItemLifecycleStage(item = {}) {
  const badge = String(item?.badgePrefix || "").toUpperCase();
  const kind = String(item?.eventKind || "").toUpperCase();
  const cat = String(item?.categorySlug || "").toLowerCase();
  const canonical = String(item?.canonicalId || "").toUpperCase();
  if (
    kind === "TASK_DELIVERY" ||
    cat === "task-deliveries" ||
    canonical.startsWith("DELIVERY:") ||
    badge.includes("COMPLETED") ||
    badge.includes("DELIVERY") ||
    Number(item?.finalXp || 0) > 0
  ) {
    return "COMPLETED";
  }
  return "OPEN_TASK";
}

export function normalizeCompletedTaskLifecycleState(item) {
  if (!item || typeof item !== "object") return { changed: false, item };
  if (resolveQueueItemLifecycleStage(item) !== "COMPLETED") {
    return { changed: false, item };
  }
  const uid = String(item.uid || String(item.canonicalId || "").split(":").pop() || "").trim().toUpperCase();
  const norm = normalizeDiscussionTitleParts(item.titleEn, item.titleFa, "COMPLETED", uid);
  const nextTitleEn = `[COMPLETED] ${uid}: ${norm.cleanEn}`.slice(0, 220);
  const nextTitleFa = norm.displayFa.slice(0, 220);

  let changed = false;
  if (item.categorySlug !== "task-deliveries") {
    item.categorySlug = "task-deliveries";
    changed = true;
  }
  if (item.categoryName && String(item.categoryName).trim().toLowerCase() === "tasks") {
    item.categoryName = "Task Deliveries";
    changed = true;
  }
  if (String(item.badgePrefix || "").toUpperCase() !== "COMPLETED") {
    item.badgePrefix = "COMPLETED";
    changed = true;
  }
  if (String(item.eventKind || "").toUpperCase() !== "TASK_DELIVERY") {
    item.eventKind = "TASK_DELIVERY";
    changed = true;
  }
  if (!String(item.titleEn || "").trim().startsWith("[COMPLETED]")) {
    item.titleEn = nextTitleEn;
    changed = true;
  }
  if (!String(item.titleFa || "").trim().startsWith("[تکمیل‌شده]")) {
    item.titleFa = nextTitleFa;
    changed = true;
  }
  return { changed, item };
}

export async function dispatchMediaCardToBale(item, env, helpers, options = {}) {
  const probe = item && typeof item === "object" ? { ...item } : {};
  normalizeCompletedTaskLifecycleState(probe);
  const stage = options?.lifecycleStage || resolveQueueItemLifecycleStage(probe);
  return withMediaDispatchIdempotency(item, env, stage, () => sendMediaCardToBale(item, env, helpers, options));
}

async function sendMediaCardToBale(item, env, helpers, options = {}) {
  const effectiveItem = item && typeof item === "object" ? { ...item } : {};
  normalizeCompletedTaskLifecycleState(effectiveItem);
  const discNum = Number(effectiveItem?.discussionNumber || 0) || null;
  const lifecycleStage = options?.lifecycleStage || resolveQueueItemLifecycleStage(effectiveItem);
  const rendered = options?.rendered || null;
  const effectiveBadge = lifecycleStage === "COMPLETED" ? "COMPLETED" : (effectiveItem?.badgePrefix || "OPEN TASK");
  const normalizedTitle = rendered?.title
    || normalizeDiscussionTitleParts(effectiveItem?.titleEn, effectiveItem?.titleFa, effectiveBadge, effectiveItem?.uid).fullDiscussionTitle;
  const wordsEn = Number(effectiveItem?.proseWordsEn || rendered?.wordsEn || countPureProseWords(effectiveItem?.summaryEn));
  const wordsFa = Number(effectiveItem?.proseWordsFa || rendered?.wordsFa || countPureProseWords(effectiveItem?.summaryFa));
  const totalProseWords = Number(rendered?.totalProseWords || effectiveItem?.totalProseWords || (wordsEn + wordsFa) || 0);
  const slaObj = rendered?.sla || (lifecycleStage === "COMPLETED"
    ? computeSlaDeliveryBadge(effectiveItem?.createdAt, effectiveItem?.mergedAt, effectiveItem?.slaDue, effectiveItem?.estimatedDays)
    : null);
  const faFirstParaMatch = String(effectiveItem?.summaryFa || "").match(/###\s*۱\.[^\n]*\n+([^\n#]+)/);
  const summaryFaExcerpt = (faFirstParaMatch && faFirstParaMatch[1] ? faFirstParaMatch[1] : String(effectiveItem?.summaryFa || ""))
    .replace(/[*_`]/g, "")
    .trim()
    .slice(0, 360);

  const payload = {
    canonical_id: effectiveItem?.canonicalId || `DISC-${discNum || "NEW"}`,
    discussion_number: discNum,
    discussion_url: effectiveItem?.discussionUrl || "",
    category_slug: lifecycleStage === "COMPLETED" ? "task-deliveries" : (effectiveItem?.categorySlug || "news"),
    category_name: lifecycleStage === "COMPLETED"
      ? (effectiveItem?.categoryName && String(effectiveItem.categoryName).toLowerCase() !== "tasks" ? effectiveItem.categoryName : "task-deliveries")
      : (effectiveItem?.categoryName || effectiveItem?.categorySlug || "news"),
    target_repo: effectiveItem?.targetRepo || "metarang-media",
    sheet_row: Number(effectiveItem?.sheetRow || 0),
    lifecycle_stage: lifecycleStage,
    event_kind: lifecycleStage === "COMPLETED" ? "TASK_DELIVERY" : (effectiveItem?.eventKind || ""),
    badge_prefix: effectiveBadge,
    title: normalizedTitle,
    title_en: effectiveItem?.titleEn || "",
    title_fa: effectiveItem?.titleFa || "",
    specialist_github: effectiveItem?.specialistGithub || "",
    citizen_id: effectiveItem?.citizenId || "",
    base_score: effectiveItem?.baseScore || null,
    final_xp: effectiveItem?.finalXp || null,
    q_exec: effectiveItem?.qExec || null,
    sla_status: slaObj?.status || "",
    sla_label_fa: slaObj?.status === "ON_TIME"
      ? "✅ بدون تأخیر (On-Time SLA)"
      : slaObj?.status === "DELAYED"
        ? "⚠️ با تأخیر (Delayed)"
        : "",
    total_prose_words: totalProseWords || null,
    summary_fa_excerpt: summaryFaExcerpt,
    force_retry: Boolean(options?.forceRetry),
  };

  try {
    if (helpers && typeof helpers.notifyMediaBale === "function") {
      const res = await helpers.notifyMediaBale(env, payload);
      return { ok: Boolean(res?.ok), response: res || null, error: res?.ok ? null : String(res?.error || "BALE_HELPER_FAILED") };
    }
    if (env?.BALE_ROUTER && typeof env.BALE_ROUTER.notifyMediaPackage === "function") {
      const res = await env.BALE_ROUTER.notifyMediaPackage(payload);
      return { ok: Boolean(res?.ok), response: res || null, error: res?.ok ? null : String(res?.error || "BALE_RPC_FAILED") };
    }
    if (env?.BALE_ROUTER && typeof env.BALE_ROUTER.notifyRepo === "function") {
      const row = payload.sheet_row;
      const cardText = [
        `📣🎬 بسته خبری آماده بازنشر در رسانه‌ها | دیسکاشن #${discNum || "NEW"}`,
        `━━━━━━━━━━━━━━━━━━━━`,
        `📂 دسته‌بندی: ${payload.category_name} (${payload.category_slug}) | 📦 مخزن: WORLD-OF-METARANG/${payload.target_repo}`,
        `📌 عنوان: ${payload.title}`,
        `━━━━━━━━━━━━━━━━━━━━`,
        `📊 موقعیت دقیق برداشت و ثبت در گوگل شیت مرکزی:`,
        `🗂 نام شیت: WORLD-OF-METARANG — Task Hub V2 (Master Registry & Issues Queue)`,
        `📑 نام تب (کاربرگ): Discussions_Queue`,
        row > 1
          ? `📍 شماره سطر: سطر ${row} (کد رهگیری سلول A${row}: ${payload.canonical_id})`
          : `📍 شماره سطر: کد رهگیری ستون A: ${payload.canonical_id}`,
        row > 1
          ? `📥 سلول‌های برداشت محتوا: عنوان EN/FA در K${row} و L${row} | متن کامل انگلیسی در M${row} | متن کامل فارسی در N${row} | لینک مرجع کد در O${row}`
          : `📥 سلول‌های برداشت محتوا: ستون‌های K تا O`,
        row > 1
          ? `📤 سلول‌های ثبت لینک بازنشر: لینکدین در P${row} | مدیوم/ساب‌استک در Q${row} | اینستاگرام در R${row} | پرتال سایت در S${row} | یوتیوب در T${row} | دانشگاه متاورس در U${row}`
          : `📤 سلول‌های ثبت لینک بازنشر: ستون‌های P تا U`,
        `━━━━━━━━━━━━━━━━━━━━`,
        `🔗 لینک مستقیم دیسکاشن در صفحه اصلی سازمان (FA/EN + JSON-LD):`,
        payload.discussion_url,
      ].join("\n");
      const res = await env.BALE_ROUTER.notifyRepo("metarang-media", cardText, {
        event: "discussion",
        task_uid: item?.uid || payload.canonical_id,
        disc_number: discNum,
      });
      return { ok: Boolean(res?.ok !== false), response: res || null, error: null };
    }
    return { ok: false, skipped: true, error: "BALE_ROUTER_NOT_BOUND" };
  } catch (err) {
    return { ok: false, error: String(err?.message || err).slice(0, 220) };
  }
}

async function findExistingOrgDiscussion(env, helpers, { canonicalId = "", title = "" } = {}) {
  if (!helpers || typeof helpers.ghGraphQL !== "function") return null;
  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const query = `
    query($owner: String!, $repo: String!) {
      repository(owner: $owner, name: $repo) {
        discussions(first: 25, orderBy: { field: CREATED_AT, direction: DESC }) {
          nodes { id number url title body }
        }
      }
    }
  `;
  try {
    const res = await helpers.ghGraphQL(env, query, { owner: org, repo: "metarang-media" });
    const nodes =
      res?.repository?.discussions?.nodes ||
      res?.data?.repository?.discussions?.nodes ||
      [];
    if (!Array.isArray(nodes) || nodes.length === 0) return null;
    const normTitle = String(title || "").trim().toLowerCase();
    const normCid = String(canonicalId || "").trim();
    const match = nodes.find((d) => {
      if (!d?.url) return false;
      const dTitle = String(d.title || "").trim().toLowerCase();
      const dBody = String(d.body || "");
      return (normTitle && dTitle === normTitle) || (normCid && dBody.includes(normCid));
    });
    return match ? { id: match.id, number: match.number, url: match.url, title: match.title } : null;
  } catch (err) {
    console.warn(JSON.stringify({ component: "discussion_idempotency_lookup", canonicalId, error: err?.message || String(err) }));
    return null;
  }
}

function isStalePublishingClaim(item, nowMs = Date.now()) {
  if (!item || item.status !== "PUBLISHING") return false;
  const startedMs = Date.parse(item.publishingStartedAt || "");
  return !Number.isFinite(startedMs) || nowMs - startedMs > PUBLISHING_CLAIM_TTL_MS;
}

export async function processNextQueuedDiscussionTick(env, helpers, options = {}) {
  const forceRefresh = Boolean(options?.forceRefresh);
  const hubRepo = env.HUB_REPO || "task-hub";
  const hubBranch = env.HUB_BRANCH || "main";
  const queuePath = "ledger/discussions-publication-queue.json";
  if (forceRefresh) {
    invalidateQueueIdleCache();
  }
  const idleCache = getQueueIdleCache();
  let qFile;
  try {
    if (typeof helpers.getRepoFileIfChanged === "function") {
      const probe = await helpers.getRepoFileIfChanged(
        env,
        hubRepo,
        queuePath,
        hubBranch,
        !forceRefresh && idleCache.empty ? idleCache.etag : ""
      );
      if (!forceRefresh && probe.notModified && idleCache.empty) {
        idleCache.checkedAt = Date.now();
        return { ok: true, status: "QUEUE_EMPTY_CACHED_IDLE", cached: true, kv_writes: 0, kv_lists: 0 };
      }
      qFile = probe;
      if (probe.etag) idleCache.etag = probe.etag;
    } else {
      qFile = await helpers.getRepoFile(env, hubRepo, queuePath, hubBranch);
    }
  } catch (readErr) {
    console.warn(JSON.stringify({ component: "queue_tick_read", error: readErr?.message || String(readErr) }));
    return { ok: false, reason: "QUEUE_FILE_NOT_FOUND" };
  }

  if (!forceRefresh && idleCache.empty && qFile?.sha && qFile.sha === idleCache.sha) {
    idleCache.checkedAt = Date.now();
    return { ok: true, status: "QUEUE_EMPTY_CACHED_IDLE", cached: true, kv_writes: 0, kv_lists: 0 };
  }

  const qDoc = JSON.parse(qFile.text);
  const items = Array.isArray(qDoc.items) ? qDoc.items : [];

  // 1. Post-Reset Bale Media Card Retry Recovery (`status === "PUBLISHED" && bale_notified === false`)
  // Automatically retries missing Bale media cards without creating a duplicate GitHub Discussion.
  const canDispatchBale = Boolean(
    (helpers && typeof helpers.notifyMediaBale === "function") ||
    (env?.BALE_ROUTER && (typeof env.BALE_ROUTER.notifyMediaPackage === "function" || typeof env.BALE_ROUTER.notifyRepo === "function"))
  );
  const pendingBaleRetry = canDispatchBale
    ? items.find((x) => x.status === "PUBLISHED" && x.bale_notified === false && Boolean(x.discussionUrl || x.discussionNumber))
    : null;

  if (pendingBaleRetry) {
    idleCache.empty = false;
    idleCache.sha = qFile?.sha || "";
    normalizeCompletedTaskLifecycleState(pendingBaleRetry);
    const retryRes = await dispatchMediaCardToBale(pendingBaleRetry, env, helpers, { forceRetry: true });
    const nowIso = new Date().toISOString();
    if (retryRes.ok) {
      let curFile = qFile;
      let curDoc = qDoc;
      for (let attempt = 1; attempt <= 4; attempt += 1) {
        if (attempt > 1) {
          curFile = await helpers.getRepoFile(env, hubRepo, queuePath, hubBranch);
          curDoc = JSON.parse(curFile.text);
        }
        const curItems = Array.isArray(curDoc.items) ? curDoc.items : [];
        const target = curItems.find((x) => x.canonicalId === pendingBaleRetry.canonicalId) || pendingBaleRetry;
        normalizeCompletedTaskLifecycleState(target);
        target.bale_notified = true;
        target.bale_notified_at = nowIso;
        if (Array.isArray(pendingBaleRetry.bale_dispatch_keys)) target.bale_dispatch_keys = pendingBaleRetry.bale_dispatch_keys;
        delete target.bale_last_error;
        curDoc.updated_at = nowIso;
        try {
          await helpers.putRepoFile(
            env,
            hubRepo,
            queuePath,
            slimQueueDocForOperationalWrite(curDoc),
            appendSkipCi(`chore(media-queue): mark bale_notified=true after recovery retry for ${pendingBaleRetry.canonicalId}`),
            hubBranch,
            curFile.sha
          );
          break;
        } catch (err) {
          if (attempt === 4 || !isConflict409Error(err)) throw err;
        }
      }
      invalidateQueueIdleCache();
      await triggerSheetsManifestRefresh(env, helpers, { reason: "media-queue-bale-retry" });
      return {
        ok: true,
        status: "BALE_MEDIA_CARD_RETRIED",
        retried: pendingBaleRetry.canonicalId,
        bale_notified: true,
        discussionNumber: pendingBaleRetry.discussionNumber || null,
        discussionUrl: pendingBaleRetry.discussionUrl || "",
        duplicate_discussion_created: false,
      };
    }

    pendingBaleRetry.bale_notified = false;
    pendingBaleRetry.bale_retry_count = Number(pendingBaleRetry.bale_retry_count || 0) + 1;
    pendingBaleRetry.bale_last_error = retryRes.error || "BALE_DISPATCH_FAILED";
    return {
      ok: false,
      status: "BALE_MEDIA_CARD_RETRY_FAILED",
      canonicalId: pendingBaleRetry.canonicalId,
      bale_notified: false,
      duplicate_discussion_created: false,
      error: pendingBaleRetry.bale_last_error,
    };
  }

  // 2. Claim & Lock next QUEUED (or stale PUBLISHING) item with bounded 409 retry BEFORE calling createDiscussion
  const initialCandidate = items.find((x) => x.status === "QUEUED" || isStalePublishingClaim(x));
  if (!initialCandidate) {
    idleCache.sha = qFile?.sha || "";
    idleCache.empty = true;
    idleCache.checkedAt = Date.now();
    return { ok: true, status: "QUEUE_EMPTY_ALL_PUBLISHED", kv_writes: 0, kv_lists: 0 };
  }
  idleCache.empty = false;
  idleCache.sha = qFile?.sha || "";

  const targetCid = initialCandidate.canonicalId;
  const wasStaleClaim = isStalePublishingClaim(initialCandidate);
  const claimToken = `claim-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  let claimedItem = null;
  let claimedDoc = null;
  let claimedSha = qFile.sha;
  let curFile = qFile;
  let curDoc = qDoc;

  for (let attempt = 1; attempt <= 4; attempt += 1) {
    if (attempt > 1) {
      curFile = await helpers.getRepoFile(env, hubRepo, queuePath, hubBranch);
      curDoc = JSON.parse(curFile.text);
    }
    const curItems = Array.isArray(curDoc.items) ? curDoc.items : [];
    const candidate = curItems.find((x) => x.canonicalId === targetCid);
    if (!candidate || candidate.status === "PUBLISHED") {
      return { ok: true, status: "ALREADY_PUBLISHED", canonicalId: targetCid, duplicate_discussion_created: false };
    }
    if (candidate.status === "PUBLISHING" && !isStalePublishingClaim(candidate)) {
      return { ok: true, status: "ALREADY_CLAIMED_PUBLISHING", canonicalId: targetCid, duplicate_discussion_created: false };
    }
    const claimIso = new Date().toISOString();
    candidate.status = "PUBLISHING";
    candidate.publishingStartedAt = claimIso;
    candidate.publishClaimToken = claimToken;
    curDoc.updated_at = claimIso;
    try {
      const putRes = await helpers.putRepoFile(
        env,
        hubRepo,
        queuePath,
        slimQueueDocForOperationalWrite(curDoc),
        appendSkipCi(`chore(media-queue): claim lock for ${targetCid} before discussion publish`),
        hubBranch,
        curFile.sha
      );
      claimedItem = candidate;
      claimedDoc = curDoc;
      claimedSha = putRes?.content?.sha || curFile.sha;
      break;
    } catch (err) {
      if (attempt === 4 || !isConflict409Error(err)) throw err;
      console.warn(JSON.stringify({ component: "queue_claim_retry", canonicalId: targetCid, attempt, error: err?.message || String(err) }));
    }
  }

  if (!claimedItem) {
    return { ok: false, reason: "CLAIM_LOCK_FAILED", canonicalId: targetCid, duplicate_discussion_created: false };
  }

  normalizeCompletedTaskLifecycleState(claimedItem);
  await enrichWithGeminiEvidenceEngine(claimedItem, env, helpers);
  const rendered = renderBilingualDiscussionPayload({ ...claimedItem, enforceDepthGate: true });

  const catFile = await helpers.getRepoFile(env, "metarang-media", "config/discussion-categories.json", "main");
  const catCfg = JSON.parse(catFile.text);
  const repoId = catCfg.repository_id;
  const catId = catCfg.categories[claimedItem.categorySlug] || catCfg.categories.news;

  // On stale claim recovery (or explicit check), verify org Discussions to prevent duplicates across crashed ticks
  let disc =
    wasStaleClaim || options?.checkExistingDiscussions
      ? await findExistingOrgDiscussion(env, helpers, {
          canonicalId: claimedItem.canonicalId,
          title: rendered.title,
        })
      : null;
  let reusedExistingDiscussion = Boolean(disc);

  if (!disc) {
    const mutation = `
      mutation($repoId: ID!, $catId: ID!, $title: String!, $body: String!) {
        createDiscussion(input: { repositoryId: $repoId, categoryId: $catId, title: $title, body: $body }) {
          discussion { id number url title body category { slug name } }
        }
      }
    `;
    const res = await helpers.ghGraphQL(env, mutation, {
      repoId,
      catId,
      title: rendered.title,
      body: rendered.body,
    });
    disc = res?.createDiscussion?.discussion || res?.data?.createDiscussion?.discussion;
  }

  if (!disc?.url) {
    return { ok: false, reason: "CREATE_DISCUSSION_FAILED" };
  }

  const nowIso = new Date().toISOString();
  claimedItem.status = "PUBLISHED";
  claimedItem.discussionNumber = disc.number;
  claimedItem.discussionUrl = disc.url;
  claimedItem.publishedAt = nowIso;
  delete claimedItem.publishingStartedAt;
  delete claimedItem.publishClaimToken;

  // Dispatch Bale media card & track `bale_notified` independently of `status: "PUBLISHED"`
  if (canDispatchBale) {
    const baleRes = await dispatchMediaCardToBale(claimedItem, env, helpers, { forceRetry: false, rendered });
    if (baleRes.ok) {
      claimedItem.bale_notified = true;
      claimedItem.bale_notified_at = nowIso;
      delete claimedItem.bale_last_error;
    } else {
      claimedItem.bale_notified = false;
      claimedItem.bale_last_error = baleRes.error || "BALE_DISPATCH_FAILED";
    }
  } else {
    claimedItem.bale_notified = false;
  }

  // Persist PUBLISHED state with bounded 409 refetch-and-retry
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    let writeDoc = claimedDoc;
    let writeSha = claimedSha;
    if (attempt > 1) {
      const freshFile = await helpers.getRepoFile(env, hubRepo, queuePath, hubBranch);
      writeDoc = JSON.parse(freshFile.text);
      writeSha = freshFile.sha;
      const freshItems = Array.isArray(writeDoc.items) ? writeDoc.items : [];
      const freshTarget = freshItems.find((x) => x.canonicalId === targetCid);
      if (freshTarget) {
        Object.assign(freshTarget, {
          status: "PUBLISHED",
          categorySlug: claimedItem.categorySlug,
          badgePrefix: claimedItem.badgePrefix,
          eventKind: claimedItem.eventKind,
          titleEn: claimedItem.titleEn,
          titleFa: claimedItem.titleFa,
          discussionNumber: disc.number,
          discussionUrl: disc.url,
          publishedAt: nowIso,
          bale_notified: claimedItem.bale_notified,
          ...(Array.isArray(claimedItem.bale_dispatch_keys) ? { bale_dispatch_keys: claimedItem.bale_dispatch_keys } : {}),
          ...(claimedItem.bale_notified_at ? { bale_notified_at: claimedItem.bale_notified_at } : {}),
          ...(claimedItem.bale_last_error ? { bale_last_error: claimedItem.bale_last_error } : {}),
        });
        delete freshTarget.publishingStartedAt;
        delete freshTarget.publishClaimToken;
      }
    }
    writeDoc.updated_at = nowIso;
    try {
      await helpers.putRepoFile(
        env,
        hubRepo,
        queuePath,
        slimQueueDocForOperationalWrite(writeDoc),
        appendSkipCi(`chore(media-queue): record published long-form discussion #${disc.number} for ${claimedItem.canonicalId}`),
        hubBranch,
        writeSha
      );
      break;
    } catch (err) {
      if (attempt === 4 || !isConflict409Error(err)) throw err;
      console.warn(JSON.stringify({ component: "queue_publish_commit_retry", canonicalId: targetCid, attempt, error: err?.message || String(err) }));
    }
  }
  invalidateQueueIdleCache();
  await triggerSheetsManifestRefresh(env, helpers, { reason: "media-queue-discussion-published" });

  const card = renderBacklinkMarkdownCard(disc.url, disc.number, claimedItem.uid, claimedItem.targetRepo);
  if (claimedItem.hubIssueNumber) {
    await helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${hubRepo}/issues/${claimedItem.hubIssueNumber}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: card }),
    }).catch((err) => {
      console.warn(JSON.stringify({ component: "discussion_backlink_hub", issue: claimedItem.hubIssueNumber, error: err?.message || String(err) }));
    });
  }
  const prMatch = String(claimedItem.sourceUrl || "").match(/github\.com\/[^/]+\/([^/]+)\/pull\/(\d+)/);
  if (prMatch) {
    await helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${prMatch[1]}/issues/${prMatch[2]}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: card }),
    }).catch((err) => {
      console.warn(JSON.stringify({ component: "discussion_backlink_pr", repo: prMatch[1], pr: prMatch[2], error: err?.message || String(err) }));
    });
  }

  return {
    ok: true,
    published: claimedItem.canonicalId,
    bale_notified: claimedItem.bale_notified,
    reused_existing_discussion: reusedExistingDiscussion,
    duplicate_discussion_created: false,
    words: rendered.totalProseWords,
    discussion: disc,
  };
}

function extractGroundTruthSignals(seed) {
  const rawBody = String(seed.issueBody || seed.prBody || seed.summaryEn || "");
  const cleanText = rawBody
    .replace(/<!--[\s\S]*?-->/g, " ")
    .replace(/```[\s\S]*?```/g, " ");

  // Extract concrete file paths, modules, workflows, and API routes mentioned in the Issue/PR
  const artifactMatches = [
    ...cleanText.matchAll(/`([a-zA-Z0-9_./:-]+(?:\.(?:js|mjs|ts|tsx|py|go|php|sol|yml|yaml|json|gs|md|sh|proto)|\/[a-zA-Z0-9_./:-]+))`/g),
  ].map((m) => m[1]);
  const explicitModules = Array.isArray(seed.changedModules) ? seed.changedModules : [];
  const modules = [...new Set([...explicitModules, ...artifactMatches])].slice(0, 12);

  // Extract concrete bullet points / acceptance criteria lines
  const criteria = [];
  for (const line of cleanText.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (/^(?:[-*]|\d+\.)\s+\S/.test(trimmed)) {
      const cleaned = trimmed
        .replace(/^(?:[-*]|\d+\.)\s+/, "")
        .replace(/^\[\s*[xX ]?\s*\]\s*/, "")
        .replace(/[*_`]/g, "")
        .trim();
      if (cleaned.length >= 16 && !/^Closes\s+WORLD-OF-METARANG/i.test(cleaned) && !/^DCO Sign-Off/i.test(cleaned)) {
        criteria.push(cleaned.slice(0, 200));
      }
    }
    if (criteria.length >= 6) break;
  }

  const stackList = Array.isArray(seed.repoStack) && seed.repoStack.length
    ? seed.repoStack
    : (seed.repoEntry?.detected_stack || (seed.repoEntry?.raw_tech_summary ? String(seed.repoEntry.raw_tech_summary).split("|").map((s) => s.trim()).filter(Boolean) : []));
  const ciProfile = seed.ciProfile || seed.repoEntry?.ci_profile || "multi-stack";
  const layer = seed.layer || seed.repoEntry?.layer || "core";
  const scienceBranch = seed.scienceBranch || seed.repoEntry?.science_branch || "governance-task-ledger";
  const sharedRepos = (Array.isArray(seed.sharedRepos)
    ? seed.sharedRepos
    : String(seed.sharedRepos || "").split(/[,;]+/))
    .map((s) => String(s || "").trim().replace(/^WORLD-OF-METARANG\//i, ""))
    .filter((s) => s && !["NONE", "N/A", "-"].includes(s.toUpperCase()));

  return { modules, criteria, stackList, ciProfile, layer, scienceBranch, sharedRepos };
}

export function buildAutoLongformBilingualProse(seed) {
  const uid = String(seed.uid || "META-EVENT").toUpperCase();
  const repo = String(seed.targetRepo || "task-hub").replace(/^WORLD-OF-METARANG\//i, "");
  const isCompleted =
    seed.categorySlug === "task-deliveries" ||
    seed.eventKind === "TASK_DELIVERY" ||
    String(seed.badgePrefix || "").toUpperCase().includes("COMPLETED") ||
    Boolean(seed.finalXp && Number(seed.finalXp) > 0);
  const tier = seed.tier || "L4-architect";
  const epicUid = String(seed.epicUid || (uid.startsWith("EP-") ? uid : "EP-INFRA-00")).trim().toUpperCase();
  const isTopLevelEpic = uid === epicUid;
  const activeRepoCount =
    Number.isInteger(Number(seed.activeRepoCount)) && Number(seed.activeRepoCount) > 0
      ? Number(seed.activeRepoCount)
      : 40;
  const activeRepoCountFa = toPersianDigits(activeRepoCount);
  const { modules, criteria, stackList, ciProfile, layer, scienceBranch, sharedRepos } = extractGroundTruthSignals(seed);

  const stackSummaryEn = stackList.length
    ? stackList.slice(0, 8).join(", ")
    : `${ciProfile} runtime stack`;
  const modulesEn = modules.length
    ? modules.map((m) => `\`${m}\``).join(", ")
    : `\`WORLD-OF-METARANG/${repo}\` primary runtime modules, CI workflows, and task handoff docs (\`docs/tasks/${uid}/README.md\`)`;
  const modulesFa = modules.length
    ? modules.map((m) => `\`${m}\``).join("، ")
    : `ماژول‌های اجرایی مخزن \`WORLD-OF-METARANG/${repo}\` و مستند تحویل \`docs/tasks/${uid}/README.md\``;
  const peersEn = sharedRepos.length
    ? sharedRepos.map((r) => `\`WORLD-OF-METARANG/${r}\``).join(", ")
    : `\`WORLD-OF-METARANG/task-hub\` and \`WORLD-OF-METARANG/ci-actions\``;
  const peersFa = sharedRepos.length
    ? sharedRepos.map((r) => `\`WORLD-OF-METARANG/${r}\``).join("، ")
    : `\`WORLD-OF-METARANG/task-hub\` و \`WORLD-OF-METARANG/ci-actions\``;

  const cleanTitleEn = String(seed.titleEn || uid).replace(/^\[[^\]]+\]\s*/, "").trim();
  const cleanTitleFa = String(seed.titleFa || uid).replace(/^\[[^\]]+\]\s*/, "").trim();
  const criteriaSummaryEn = criteria.length
    ? `Specific engineering deliverables and acceptance criteria captured from the authoritative GitHub record include: ${criteria.map((c, idx) => `(${idx + 1}) ${c}`).join("; ")}.`
    : `Authoritative scope for \`${uid}\` centers on ${cleanTitleEn}, targeting deterministic implementation, unit test verification, and full documentation parity inside \`WORLD-OF-METARANG/${repo}\`.`;
  const criteriaSummaryFa = criteria.length
    ? `الزامات فنی و معیارهای پذیرش استخراج‌شده از سند مرجع گیت‌هاب برای شناسه \`${uid}\` شامل موارد زیر است: ${criteria.map((c, idx) => `(${idx + 1}) ${c}`).join("؛ ")}.`
    : `دامنه اجرایی مصوب برای شناسه \`${uid}\` بر تحقق دقیق «${cleanTitleFa}» در مخزن \`WORLD-OF-METARANG/${repo}\` همراه با پوشش تست خودکار و مستندسازی کامل متمرکز است.`;

  const specialistHandle = seed.specialistGithub || "hosseinqadiri";
  const citizenId = seed.citizenId || "HM-2000001";
  const finalXp = Number(seed.finalXp || 0);
  const baseScore = Number(seed.baseScore || 950);
  const qExec = Number(seed.qExec || 1.25);
  const sourceLink = seed.sourceUrl || `https://github.com/WORLD-OF-METARANG/${repo}`;
  const prListEn = Array.isArray(seed.prUrls) && seed.prUrls.length
    ? seed.prUrls.join(", ")
    : sourceLink;

  const subjectIntroEn = isTopLevelEpic
    ? `Top-level Epic \`${uid}\` (master cross-repository initiative, qualification tier \`${tier}\`)`
    : `Task \`${uid}\` (Epic \`${epicUid}\`, qualification tier \`${tier}\`)`;
  const subjectIntroFa = isTopLevelEpic
    ? `اپیک کلان \`${uid}\` (برنامه مادر میان‌مخزنی در سطح تخصصی \`${tier}\`)`
    : `تسک \`${uid}\` (زیرمجموعه اپیک \`${epicUid}\` در سطح تخصصی \`${tier}\`)`;

  const proseEn = [
    `### 1. Task Scope, Target Repository & Architectural Context`,
    `${subjectIntroEn} targets \`WORLD-OF-METARANG/${repo}\` inside the \`${layer}\` architectural layer and \`${scienceBranch}\` science branch of the ${activeRepoCount}-repository WORLD-OF-METARANG ecosystem. Technical mandate: ${cleanTitleEn}. The repository operates on the ${stackSummaryEn} toolchain (CI profile: \`${ciProfile}\`) with cross-repository coordination across ${peersEn}.`,
    `### 2. Ground-Truth Deliverables, Affected Modules & Acceptance Criteria`,
    `${criteriaSummaryEn} Concrete code, configuration, and contract artifacts in scope span ${modulesEn}. Every modified interface is anchored to deterministic tests and bilingual task handoff notes under \`docs/tasks/${uid}/README.md\` so downstream services and Gemini CLI agents can inspect exact behavior without ambiguity.`,
    `### 3. CI/CD Hard Gates, Security Hygiene & Blast-Radius Verification`,
    `Before any commit for \`${uid}\` reaches the protected \`main\` branch of \`WORLD-OF-METARANG/${repo}\`, \`WORLD-OF-METARANG/ci-actions@v2\` executes four Zero-Override gates: (1) \`governance\` verifying Conventional Commit semantics, DCO sign-off, \`Citizen-ID\`, and \`task-hub\` issue linkage; (2) \`auto-ci\` running the \`${ciProfile}\` native test and build suite; (3) \`security-gate\` enforcing Gitleaks secret scanning, Semgrep SAST, Trivy dependency checks, and 40-character GitHub Action SHA pinning; and (4) \`gemini-spec-hard-gate\` auditing diffs line-by-line against the declared acceptance criteria.`,
    `### 4. Operational Synchronization, 22-Column Sheet Mirror & Cross-Repo Traceability`,
    `Lifecycle transitions for \`${uid}\` synchronize automatically from \`WORLD-OF-METARANG/task-hub\` into \`ledger/discussions-publication-queue.json\`, Organization Discussions in \`WORLD-OF-METARANG/metarang-media\`, and the one-way 22-column \`Discussions_Queue\` Google Sheet under \`SHEET_PUBLISH_LOCKED\` protection (preserving human-managed social syndication URLs in columns P through U across LinkedIn, Medium/Substack, Instagram, Portal News, YouTube, and Metaverse University). Reference link: ${prListEn}.`,
    `### 5. Verified Specialist Attribution, Lifecycle Status & XP Accounting`,
    isCompleted
      ? `Status: **[COMPLETED]**. Specialist @${specialistHandle} (Citizen-ID \`${citizenId}\`) delivered and merged \`${uid}\` on \`WORLD-OF-METARANG/${repo}\` (${prListEn}), passing all four Zero-Override CI/CD gates and earning **+${finalXp} XP** (base ${baseScore} XP, quality multiplier \`Q_exec=${qExec}\`) recorded permanently in \`ledger/verified-completions.json\` and the international bilingual contributor portfolio.`
      : `Status: **[OPEN TASK]**. Qualified open-source contributors can inspect the full specification for \`${uid}\` in \`WORLD-OF-METARANG/task-hub\` (${sourceLink}), claim assignment under transparent SLA tracking, satisfy the \`${tier}\` base reward (${baseScore} XP scaled by five execution KPIs), and earn permanent attribution in the \`${scienceBranch}\` science branch leaderboard upon squash-merge.`,
    `### 6. Task-Specific Media & Technical Communication Brief`,
    `Primary engineering takeaway for \`${uid}\`: ${cleanTitleEn} in \`WORLD-OF-METARANG/${repo}\` (${stackSummaryEn}). Key verification evidence centers on ${modulesEn} under \`${scienceBranch}\` governance, ready for technical release notes on LinkedIn, architecture deep dives on Medium/Substack, and ecosystem updates on the Metaverse Rang portal and Metaverse University.`,
  ].join("\n\n");

  const proseFa = [
    `### ۱. دامنه تسک، مخزن هدف و جایگاه معماری در اکوسیستم ${activeRepoCountFa} مخزنی`,
    `${subjectIntroFa} روی مخزن \`WORLD-OF-METARANG/${repo}\` در لایه معماری \`${layer}\` و شاخه علمی \`${scienceBranch}\` از زیست‌بوم ${activeRepoCountFa} مخزنی WORLD-OF-METARANG (متاورس رنگ) متمرکز است. عنوان و مأموریت اجرایی: «${cleanTitleFa}». پشته فنی این مخزن مبتنی بر ${stackSummaryEn} (پروفایل CI: \`${ciProfile}\`) بوده و هماهنگی میان‌مخزنی آن با ${peersFa} برقرار می‌شود.`,
    `### ۲. خروجی‌های مستند، ماژول‌های درگیر و معیارهای پذیرش واقعی`,
    `${criteriaSummaryFa} فایل‌ها، اسکریپت‌ها و ماژول‌های کلیدی درگیر در این تغییر شامل ${modulesFa} هستند. تمامی تغییرات همراه با تست‌های واحد تکرارپذیر و سند تحویل دوزبانه در مسیر \`docs/tasks/${uid}/README.md\` ثبت می‌شوند تا هم توسعه‌دهندگان و هم عامل‌های هوشمند Gemini CLI امکان راستی‌آزمایی دقیق خروجی‌ها را داشته باشند.`,
    `### ۳. دروازه‌های کنترل کیفیت CI/CD، امنیت Zero-Override و شعاع اثر`,
    `تمامی تغییرات مرتبط با \`${uid}\` پیش از ادغام در شاخه حفاظت‌شده \`main\` مخزن \`WORLD-OF-METARANG/${repo}\` توسط \`WORLD-OF-METARANG/ci-actions@v2\` در چهار گیت بدون استثنا ممیزی می‌شوند: گیت \`governance\` برای کنترل عنوان استاندارد، امضای حقوقی DCO، شناسه شهروندی و اتصال ایشو در \`task-hub\`؛ گیت \`auto-ci\` برای اجرای سوئیت تست و بیلد اختصاصی \`${ciProfile}\`؛ گیت \`security-gate\` شامل Gitleaks، Semgrep SAST، Trivy و پین ۴۰ کاراکتری اکشن‌ها؛ و گیت \`gemini-spec-hard-gate\` جهت انطباق خط‌به‌خط کد با معیارهای پذیرش.`,
    `### ۴. همگام‌سازی عملیاتی، شیت ۲۲ ستونی رسانه و ردیابی میان‌مخزنی`,
    `وضعیت چرخه حیات تسک \`${uid}\` به‌صورت خودکار از \`WORLD-OF-METARANG/task-hub\` در صف \`ledger/discussions-publication-queue.json\`، دیسکاشن‌های رسمی \`WORLD-OF-METARANG/metarang-media\` و تب ۲۲ ستونی \`Discussions_Queue\` در گوگل شیت مرکزی تحت قفل \`SHEET_PUBLISH_LOCKED\` همگام‌سازی می‌شود و ستون‌های بازنشر انسانی (P تا U شامل لینکدین، مدیوم/ساب‌استک، اینستاگرام، پرتال خبری، یوتیوب و دانشگاه متاورس) را کاملاً حفظ می‌کند. لینک مرجع: ${prListEn}.`,
    `### ۵. کارنامه متخصص، وضعیت چرخه حیات و تسویه امتیاز XP`,
    isCompleted
      ? `وضعیت فعلی: **[COMPLETED / تکمیل‌شده]**. متخصص @${specialistHandle} (شناسه شهروندی \`${citizenId}\`) تسک \`${uid}\` را در مخزن \`WORLD-OF-METARANG/${repo}\` (${prListEn}) با عبور کامل از چهار گیت اجباری ادغام نمود و امتیاز تأییدشده **+${finalXp} XP** (امتیاز پایه ${baseScore} با ضریب کیفیت \`Q_exec=${qExec}\`) در دفترکل \`ledger/verified-completions.json\` و رزومه بین‌المللی متن‌باز ایشان ثبت شد.`
      : `وضعیت فعلی: **[OPEN TASK / آماده مشارکت]**. مهندسان و مشارکت‌کنندگان متن‌باز می‌توانند مشخصات کامل تسک \`${uid}\` را در \`WORLD-OF-METARANG/task-hub\` (${sourceLink}) مطالعه کرده، با ثبت شناسه شهروندی و تحویل به‌موقع تحت امتیاز پایه ${baseScore} XP (سطح \`${tier}\`) و پنج شاخص کیفیت اجرایی، امتیاز قطعی در شاخه علمی \`${scienceBranch}\` کسب نمایند.`,
    `### ۶. بسته خبری و خلاصه اختصاصی برای تیم محتوا و رسانه‌ها`,
    `محور خبر فنی برای \`${uid}\`: «${cleanTitleFa}» در مخزن \`WORLD-OF-METARANG/${repo}\` با تکیه بر ${stackSummaryEn} و ماژول‌های ${modulesFa}. این دستاورد در شاخه علمی \`${scienceBranch}\` آماده بازنشر تخصصی در لینکدین، مقالات تحلیلی مدیوم و ساب‌استک، پرتال خبری متارنگ و دانشگاه متاورس است.`,
  ].join("\n\n");

  return { proseEn, proseFa, activeRepoCount, isTopLevelEpic };
}

export async function enqueueStagedMediaDiscussionItem(env, helpers, itemSeed) {
  if (!itemSeed || !itemSeed.canonicalId) return { ok: false, reason: "MISSING_CANONICAL_ID" };
  const hubRepo = env.HUB_REPO || "task-hub";
  const branch = env.HUB_BRANCH || "main";
  const queuePath = "ledger/discussions-publication-queue.json";
  const activeRepoCount = Number(itemSeed.activeRepoCount) || await resolveActiveRepoCount(env, helpers);
  const uid = String(itemSeed.uid || itemSeed.canonicalId.split(":").pop() || "").toUpperCase();
  const badgePrefix = itemSeed.badgePrefix || "OPEN TASK";
  const norm = normalizeDiscussionTitleParts(itemSeed.titleEn, itemSeed.titleFa, badgePrefix, uid);
  const built = buildAutoLongformBilingualProse({
    ...itemSeed,
    uid,
    activeRepoCount,
    titleEn: norm.cleanEn,
    titleFa: norm.cleanFa,
  });
  const proseEn = (itemSeed.summaryEn && countPureProseWords(itemSeed.summaryEn) >= MIN_PROSE_WORDS_PER_LANG) ? itemSeed.summaryEn : built.proseEn;
  const proseFa = (itemSeed.summaryFa && countPureProseWords(itemSeed.summaryFa) >= MIN_PROSE_WORDS_PER_LANG) ? itemSeed.summaryFa : built.proseFa;
  const wordsEn = countPureProseWords(proseEn);
  const wordsFa = countPureProseWords(proseFa);

  for (let attempt = 1; attempt <= 4; attempt += 1) {
    const qFile = await helpers.getRepoFile(env, hubRepo, queuePath, branch);
    const queueDoc = JSON.parse(qFile.text);
    const items = queueDoc.items || [];
    if (items.some((x) => x.canonicalId === itemSeed.canonicalId)) {
      return { ok: true, skipped: true, reason: "ALREADY_ENQUEUED", canonicalId: itemSeed.canonicalId };
    }
    const nextSheetRow = items.length + 2;
    const newItem = {
      canonicalId: itemSeed.canonicalId,
      discussionNumber: null,
      sheetRow: nextSheetRow,
      status: "QUEUED",
      bale_notified: false,
      titleEn: `[${badgePrefix}] ${uid}: ${norm.cleanEn}`.slice(0, 220),
      titleFa: norm.displayFa.slice(0, 220),
      categorySlug: itemSeed.categorySlug || "tasks",
      eventKind: itemSeed.eventKind || "TASK_REGISTERED",
      badgePrefix,
      uid,
      targetRepo: String(itemSeed.targetRepo || "task-hub").replace(/^WORLD-OF-METARANG\//i, ""),
      specialistGithub: itemSeed.specialistGithub || "",
      citizenId: itemSeed.citizenId || "",
      baseScore: itemSeed.baseScore || 950,
      finalXp: itemSeed.finalXp || null,
      sourceUrl: itemSeed.sourceUrl || "",
      proseWordsEn: wordsEn,
      proseWordsFa: wordsFa,
      estimatedReadMinutes: Math.max(4, Math.round((wordsEn + wordsFa) / 190)),
      summaryEn: proseEn,
      summaryFa: proseFa,
    };
    items.push(newItem);
    queueDoc.total_events = items.length;
    queueDoc.updated_at = new Date().toISOString();
    queueDoc.items = items;
    try {
      await helpers.putRepoFile(
        env,
        hubRepo,
        queuePath,
        slimQueueDocForOperationalWrite(queueDoc),
        appendSkipCi(`chore(media-queue): auto-enqueue ${newItem.canonicalId} at Sheet Row ${nextSheetRow}`),
        branch,
        qFile.sha
      );
      invalidateQueueIdleCache();
      await triggerSheetsManifestRefresh(env, helpers, { reason: "media-queue-enqueue" });
      return { ok: true, enqueued: newItem.canonicalId, sheetRow: nextSheetRow };
    } catch (err) {
      if (attempt === 4 || !isConflict409Error(err)) throw err;
      console.warn(JSON.stringify({ component: "queue_enqueue_retry", canonicalId: itemSeed.canonicalId, attempt, error: err?.message || String(err) }));
    }
  }
  return { ok: false, reason: "ENQUEUE_CONFLICT_EXHAUSTED", canonicalId: itemSeed.canonicalId };
}

/**
 * Lifecycle Completion Sync (`[OPEN TASK]` -> `[COMPLETED]` + Multi-Repo Per-PR Delivery Keys):
 * Updates existing `TASK:<UID>` parent queue rows (and live GitHub Discussions in `metarang-media`)
 * upon merged PR or verified issue completion. When multiple target-repo PRs merge under a shared
 * multi-repo `Task-UID` (e.g., wave rollouts), also emits a distinct canonical `QUEUED` delivery item
 * `DELIVERY:<repo_slug>:<task_uid>:PR-<pr_number>` so subsequent repo merges never silently collide
 * with the already-published parent `TASK:<UID>` row.
 */
export async function syncCompletedTaskToDiscussionsQueue(env, helpers, completion = {}) {
  const uid = String(completion.taskUid || completion.uid || "").trim().toUpperCase();
  if (!uid) return { ok: false, reason: "MISSING_TASK_UID" };

  const hubRepo = env.HUB_REPO || "task-hub";
  const branch = env.HUB_BRANCH || "main";
  const canonicalId = `TASK:${uid}`;
  const repoSlug = String(completion.repoSlug || completion.targetRepo || "task-hub").replace(/^WORLD-OF-METARANG\//i, "");
  const specialistGithub = String(completion.githubLogin || completion.specialistGithub || "hosseinqadiri").replace(/^@/, "");
  const citizenId = String(completion.citizenId || "HM-2000001").trim().toUpperCase();
  const finalXp = Math.round(Number(completion.finalXp || completion.xpAwarded || 0) * 10) / 10;
  const baseScore = Math.round(Number(completion.baseScore || 950) * 10) / 10;
  const qExec = Math.round(Number(completion.qExec || 1.25) * 100) / 100;
  const mergedAt = completion.mergedAt || new Date().toISOString();
  const prUrl = String(completion.prUrl || completion.sourceUrl || "").trim();
  const prNumFromUrl = prUrl.match(/\/pull\/(\d+)/)?.[1] || null;
  const prNumber = Number(completion.prNumber || prNumFromUrl || 0) || null;
  const deliveryCanonicalId = prNumber ? buildCanonicalDeliveryId(repoSlug, uid, prNumber) : null;
  const activeRepoCount = Number(completion.activeRepoCount) || await resolveActiveRepoCount(env, helpers);

  let updatedItem = null;
  let enqueuedDeliveryItem = null;
  let isAlreadyPublishedCompleted = false;
  let wasPublishedOpenTask = false;
  let queueWritten = false;
  const canDispatchBale = Boolean(
    (helpers && typeof helpers.notifyMediaBale === "function") ||
    (env?.BALE_ROUTER && (typeof env.BALE_ROUTER.notifyMediaPackage === "function" || typeof env.BALE_ROUTER.notifyRepo === "function"))
  );
  for (let attempt = 1; attempt <= 3; attempt++) {
    let qFile;
    try {
      qFile = await helpers.getRepoFile(env, hubRepo, "ledger/discussions-publication-queue.json", branch);
    } catch {
      return { ok: false, reason: "QUEUE_FILE_NOT_FOUND" };
    }
    const queueDoc = JSON.parse(qFile.text);
    const items = Array.isArray(queueDoc.items) ? queueDoc.items : [];
    const item = items.find((x) => x.canonicalId === canonicalId || (String(x.uid || "").toUpperCase() === uid && String(x.canonicalId || "").startsWith("TASK:")));

    const existingPrUrls = Array.isArray(item?.prUrls) ? item.prUrls : (item?.sourceUrl && /\/pull\/\d+/.test(item.sourceUrl) ? [item.sourceUrl] : []);
    const wasAlreadyCompleted = Boolean(item && String(item.badgePrefix || "").toUpperCase() === "COMPLETED");
    isAlreadyPublishedCompleted = Boolean(
      wasAlreadyCompleted &&
      (Number(item?.discussionNumber || 0) > 0 || String(item?.status || "").toUpperCase() === "PUBLISHED")
    );
    wasPublishedOpenTask = Boolean(
      item &&
      !wasAlreadyCompleted &&
      (Number(item.discussionNumber || 0) > 0 || String(item.status || "").toUpperCase() === "PUBLISHED")
    );
    const isAdditionalMultiRepoPr = Boolean(
      deliveryCanonicalId &&
      item &&
      (Boolean(completion.forcePerRepoDelivery) || (!isAlreadyPublishedCompleted && existingPrUrls.length > 0 && prUrl && !existingPrUrls.includes(prUrl)))
    );

    const norm = normalizeDiscussionTitleParts(
      completion.activityTitle || item?.titleEn || uid,
      item?.titleFa || completion.activityTitle || uid,
      "COMPLETED",
      uid
    );
    const cleanActivity = norm.cleanEn.replace(/\s+—\s+Verified\s+\+[\d.]+\s+XP\s*\([^)]*\)\s*$/i, "").trim();
    const cleanFaBody = norm.cleanFa.replace(/\s*\(\+[\d.]+\s+XP(?:\s+در\s+[^)]+)?\)\s*$/i, "").trim();

    const prevDeliveredRepos = Array.isArray(item?.deliveredRepos)
      ? item.deliveredRepos
      : (item?.targetRepo && wasAlreadyCompleted ? [item.targetRepo] : []);
    const prUrls = [...new Set([...existingPrUrls, ...(prUrl ? [prUrl] : [])])];
    const deliveredRepos = [...new Set([...prevDeliveredRepos, repoSlug])];

    // If parent TASK:<UID> is already PUBLISHED+COMPLETED and no explicit force flags are set,
    // coalesce deliveredRepos & prUrls quietly without re-editing the Discussion or spawning repeated media broadcasts.
    if (isAlreadyPublishedCompleted && !completion.forcePerRepoDelivery && !completion.forceDiscussionEdit) {
      const hasNewRepo = !prevDeliveredRepos.includes(repoSlug);
      const hasNewPr = Boolean(prUrl && !existingPrUrls.includes(prUrl));
      item.deliveredRepos = deliveredRepos;
      if (prUrls.length) item.prUrls = prUrls;
      updatedItem = item;
      if (!hasNewRepo && !hasNewPr) {
        return {
          ok: true,
          canonicalId,
          sheetRow: item.sheetRow || null,
          discussionNumber: item.discussionNumber || null,
          discussionUpdated: false,
          throttled: true,
          deliveredRepos,
          deliveryCanonicalId: null,
          deliverySheetRow: null,
          finalXp,
        };
      }
      queueDoc.total_events = items.length;
      queueDoc.updated_at = mergedAt;
      queueDoc.items = items;
      try {
        await helpers.putRepoFile(
          env,
          hubRepo,
          "ledger/discussions-publication-queue.json",
          slimQueueDocForOperationalWrite(queueDoc),
          appendSkipCi(`chore(media-queue): coalesce ${repoSlug} into already-published ${canonicalId} (${deliveredRepos.length} repos, throttled)`),
          branch,
          qFile.sha
        );
        invalidateQueueIdleCache();
      } catch (err) {
        if (attempt === 3 || !isConflict409Error(err)) throw err;
        continue;
      }
      await triggerSheetsManifestRefresh(env, helpers, { reason: "media-queue-completed-coalesce" });
      return {
        ok: true,
        canonicalId,
        sheetRow: item.sheetRow || null,
        discussionNumber: item.discussionNumber || null,
        discussionUpdated: false,
        throttled: true,
        deliveredRepos,
        deliveryCanonicalId: null,
        deliverySheetRow: null,
        finalXp,
      };
    }

    const repoScopeSuffixEn = deliveredRepos.length > 1
      ? `${repoSlug} (${deliveredRepos.length} repos)`
      : repoSlug;
    const nextTitleEn = `[COMPLETED] ${uid}: ${cleanActivity} — Verified +${finalXp} XP (${repoScopeSuffixEn})`.slice(0, 220);
    const nextTitleFa = `[تکمیل‌شده] [${uid}] ${cleanFaBody} (+${finalXp} XP در ${repoSlug})`.slice(0, 220);

    const built = buildAutoLongformBilingualProse({
      uid,
      targetRepo: repoSlug,
      activeRepoCount,
      titleEn: cleanActivity,
      titleFa: cleanFaBody,
      categorySlug: "task-deliveries",
      eventKind: "TASK_DELIVERY",
      badgePrefix: "COMPLETED",
      specialistGithub,
      citizenId,
      baseScore,
      finalXp,
      qExec,
      sourceUrl: prUrl || item?.sourceUrl || "",
      prUrls,
      issueBody: completion.prBody || completion.issueBody || "",
      changedModules: completion.changedModules || [],
      repoEntry: completion.repoEntry || null,
      scienceBranch: completion.scienceBranch || "",
      tier: completion.tier || "L4-architect",
      epicUid: completion.epicUid || (uid.startsWith("EP-") ? uid : "EP-INFRA-00"),
    });

    const wordsEn = countPureProseWords(built.proseEn);
    const wordsFa = countPureProseWords(built.proseFa);

    if (item) {
      item.categorySlug = "task-deliveries";
      item.badgePrefix = "COMPLETED";
      item.eventKind = "TASK_DELIVERY";
      item.titleEn = nextTitleEn;
      item.titleFa = nextTitleFa;
      item.targetRepo = repoSlug;
      item.deliveredRepos = deliveredRepos;
      item.specialistGithub = specialistGithub;
      item.citizenId = citizenId;
      item.baseScore = baseScore;
      item.qExec = qExec;
      item.finalXp = finalXp;
      item.mergedAt = mergedAt;
      if (prUrl) item.sourceUrl = prUrl;
      if (prUrls.length) item.prUrls = prUrls;
      item.summaryEn = built.proseEn;
      item.summaryFa = built.proseFa;
      item.proseWordsEn = wordsEn;
      item.proseWordsFa = wordsFa;
      item.totalProseWords = wordsEn + wordsFa;
      item.estimatedReadMinutes = Math.max(4, Math.round((wordsEn + wordsFa) / 190));
      if (wasPublishedOpenTask) {
        item.bale_notified = false;
      }
      normalizeCompletedTaskLifecycleState(item);
      updatedItem = item;
    } else {
      const nextSheetRow = items.length + 2;
      updatedItem = {
        canonicalId,
        discussionNumber: null,
        sheetRow: nextSheetRow,
        status: "QUEUED",
        bale_notified: false,
        titleEn: nextTitleEn,
        titleFa: nextTitleFa,
        categorySlug: "task-deliveries",
        eventKind: "TASK_DELIVERY",
        badgePrefix: "COMPLETED",
        uid,
        targetRepo: repoSlug,
        deliveredRepos,
        specialistGithub,
        citizenId,
        baseScore,
        qExec,
        finalXp,
        mergedAt,
        sourceUrl: prUrl,
        prUrls,
        proseWordsEn: wordsEn,
        proseWordsFa: wordsFa,
        totalProseWords: wordsEn + wordsFa,
        estimatedReadMinutes: Math.max(4, Math.round((wordsEn + wordsFa) / 190)),
        summaryEn: built.proseEn,
        summaryFa: built.proseFa,
      };
      items.push(updatedItem);
    }

    // Emit distinct per-repo delivery package (`DELIVERY:<repo_slug>:<task_uid>:PR-<pr_number>`)
    // only when explicitly requested or parent has not yet been published as COMPLETED.
    enqueuedDeliveryItem = null;
    if (isAdditionalMultiRepoPr && deliveryCanonicalId && !items.some((x) => x.canonicalId === deliveryCanonicalId)) {
      const deliveryRow = items.length + 2;
      const cleanPrRef = formatCleanEntityRef(repoSlug, prNumber, "PR");
      const deliveryTitleEn = `[COMPLETED] ${uid}: ${cleanActivity} — ${cleanPrRef} (+${finalXp} XP)`.slice(0, 220);
      const deliveryTitleFa = `[تکمیل‌شده] [${uid}] تحویل مخزن ${repoSlug} (PR-${prNumber}) — ${cleanFaBody} (+${finalXp} XP)`.slice(0, 220);
      enqueuedDeliveryItem = {
        canonicalId: deliveryCanonicalId,
        parentCanonicalId: canonicalId,
        discussionNumber: null,
        sheetRow: deliveryRow,
        status: "QUEUED",
        bale_notified: false,
        titleEn: deliveryTitleEn,
        titleFa: deliveryTitleFa,
        categorySlug: "task-deliveries",
        eventKind: "TASK_DELIVERY",
        badgePrefix: "COMPLETED",
        uid,
        targetRepo: repoSlug,
        prNumber,
        specialistGithub,
        citizenId,
        baseScore,
        qExec,
        finalXp,
        mergedAt,
        sourceUrl: prUrl,
        prUrls: prUrl ? [prUrl] : [],
        proseWordsEn: wordsEn,
        proseWordsFa: wordsFa,
        totalProseWords: wordsEn + wordsFa,
        estimatedReadMinutes: Math.max(4, Math.round((wordsEn + wordsFa) / 190)),
        summaryEn: built.proseEn,
        summaryFa: built.proseFa,
      };
      items.push(enqueuedDeliveryItem);
    }

    queueDoc.total_events = items.length;
    queueDoc.updated_at = mergedAt;
    queueDoc.items = items;

    const commitMsg = appendSkipCi(
      enqueuedDeliveryItem
        ? `chore(media-queue): enqueue ${enqueuedDeliveryItem.canonicalId} (Row ${enqueuedDeliveryItem.sheetRow}) & update ${canonicalId} (+${finalXp} XP)`
        : `chore(media-queue): mark ${canonicalId} COMPLETED (+${finalXp} XP, ${repoSlug})`
    );

    try {
      await helpers.putRepoFile(
        env,
        hubRepo,
        "ledger/discussions-publication-queue.json",
        slimQueueDocForOperationalWrite(queueDoc),
        commitMsg,
        branch,
        qFile.sha
      );
      invalidateQueueIdleCache();
      queueWritten = true;
      break;
    } catch (err) {
      if (attempt === 3 || !isConflict409Error(err)) throw err;
    }
  }

  // Update live GitHub Discussion in metarang-media ONLY on first OPEN_TASK -> COMPLETED transition
  // (or explicit forceDiscussionEdit), migrating categoryId -> task-deliveries and preventing redundant storms.
  let discussionUpdated = false;
  let targetCategoryId = null;
  let renderedForCompletion = null;
  const shouldUpdateLiveDiscussion = Boolean(
    updatedItem?.discussionNumber &&
    typeof helpers.ghGraphQL === "function" &&
    (!isAlreadyPublishedCompleted || completion.forceDiscussionEdit)
  );
  if (shouldUpdateLiveDiscussion) {
    try {
      const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
      if (updatedItem.categorySlug === "task-deliveries" && typeof helpers.getRepoFile === "function") {
        try {
          const catFile = await helpers.getRepoFile(env, "metarang-media", "config/discussion-categories.json", "main");
          const catCfg = JSON.parse(catFile?.text || "{}");
          targetCategoryId = catCfg?.categories?.["task-deliveries"] || null;
        } catch {}
      }
      const lookupQ = `
        query($owner: String!, $repo: String!, $num: Int!) {
          repository(owner: $owner, name: $repo) {
            discussion(number: $num) { id }
          }
        }
      `;
      const lookupRes = await helpers.ghGraphQL(env, lookupQ, {
        owner: org,
        repo: "metarang-media",
        num: Number(updatedItem.discussionNumber),
      });
      const discId =
        lookupRes?.repository?.discussion?.id ||
        lookupRes?.data?.repository?.discussion?.id ||
        null;
      if (discId) {
        renderedForCompletion = renderBilingualDiscussionPayload(updatedItem);
        const updMut = targetCategoryId
          ? `
            mutation($id: ID!, $categoryId: ID!, $title: String!, $body: String!) {
              updateDiscussion(input: { discussionId: $id, categoryId: $categoryId, title: $title, body: $body }) {
                discussion { id number url category { slug name } }
              }
            }
          `
          : `
            mutation($id: ID!, $title: String!, $body: String!) {
              updateDiscussion(input: { discussionId: $id, title: $title, body: $body }) {
                discussion { id number url }
              }
            }
          `;
        await helpers.ghGraphQL(
          env,
          updMut,
          targetCategoryId
            ? { id: discId, categoryId: targetCategoryId, title: renderedForCompletion.title, body: renderedForCompletion.body }
            : { id: discId, title: renderedForCompletion.title, body: renderedForCompletion.body }
        );
        discussionUpdated = true;
      }
    } catch {}
  }

  // For already-PUBLISHED open tasks transitioning to COMPLETED, dispatch strictly ONE [COMPLETED] Bale card
  // (after atomic categorySlug/badgePrefix/title migration) and flip bale_notified=true to prevent cron duplicates.
  if (wasPublishedOpenTask && canDispatchBale && updatedItem) {
    const baleRes = await dispatchMediaCardToBale(updatedItem, env, helpers, {
      forceRetry: false,
      rendered: renderedForCompletion,
    });
    if (baleRes.ok) {
      const notifiedIso = new Date().toISOString();
      updatedItem.bale_notified = true;
      updatedItem.bale_notified_at = notifiedIso;
      delete updatedItem.bale_last_error;
      for (let attempt = 1; attempt <= 3; attempt += 1) {
        try {
          const curFile = await helpers.getRepoFile(env, hubRepo, "ledger/discussions-publication-queue.json", branch);
          const curDoc = JSON.parse(curFile.text);
          const curItems = Array.isArray(curDoc.items) ? curDoc.items : [];
          const target = curItems.find((x) => x.canonicalId === canonicalId);
          if (target) {
            normalizeCompletedTaskLifecycleState(target);
            target.bale_notified = true;
            target.bale_notified_at = notifiedIso;
            if (Array.isArray(updatedItem.bale_dispatch_keys)) target.bale_dispatch_keys = updatedItem.bale_dispatch_keys;
            delete target.bale_last_error;
          }
          curDoc.updated_at = notifiedIso;
          await helpers.putRepoFile(
            env,
            hubRepo,
            "ledger/discussions-publication-queue.json",
            slimQueueDocForOperationalWrite(curDoc),
            appendSkipCi(`chore(media-queue): mark bale_notified=true after COMPLETED migration for ${canonicalId}`),
            branch,
            curFile.sha
          );
          invalidateQueueIdleCache();
          break;
        } catch (err) {
          if (attempt === 3 || !isConflict409Error(err)) break;
        }
      }
    } else {
      updatedItem.bale_notified = false;
      updatedItem.bale_last_error = baleRes.error || "BALE_DISPATCH_FAILED";
    }
  }

  if (queueWritten) {
    await triggerSheetsManifestRefresh(env, helpers, { reason: "media-queue-task-completed" });
  }

  return {
    ok: true,
    canonicalId,
    sheetRow: updatedItem?.sheetRow || null,
    discussionNumber: updatedItem?.discussionNumber || null,
    categorySlug: updatedItem?.categorySlug || null,
    categoryMigrated: Boolean(discussionUpdated && targetCategoryId),
    discussionUpdated,
    bale_notified: updatedItem?.bale_notified ?? null,
    throttled: false,
    deliveryCanonicalId: enqueuedDeliveryItem?.canonicalId || null,
    deliverySheetRow: enqueuedDeliveryItem?.sheetRow || null,
    finalXp,
  };
}
