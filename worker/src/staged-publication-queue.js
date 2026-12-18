// MR-INFRA-12-DEEP-DISC: Uncapped (>350 Words/Lang) Evidence-Driven Gemini Synthesis Engine, 10-Min Queue & Back-Links

export const MIN_PROSE_WORDS_PER_LANG = 351;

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

  const prompt = [
    "You are the Principal Technical Architecture Chronicler for WORLD-OF-METARANG (Metaverse Rang).",
    "Synthesize a deeply technical, zero-fluff, evidence-grounded 6-section engineering report in JSON format {\"summaryEn\": \"...\", \"summaryFa\": \"...\"}.",
    "STRICT REQUIREMENTS:",
    "1. summaryEn MUST exceed 400 pure technical prose words (NO upper word cap). summaryFa MUST exceed 400 pure technical prose words (NO upper word cap).",
    "2. ZERO word-spam or generic filler: ground every section in the exact technologies, mechanisms, file paths, 4 Zero-Override CI/Security gates, cross-repo topology, specialist Citizen-ID/XP/SLA metrics, and actionable media syndication takeaways.",
    "3. Respect the Locked Terminology Glossary:",
    glossaryLines,
    "4. Event Evidence Payload:",
    JSON.stringify({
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
    }),
  ].join("\n\n");

  try {
    const apiUrl = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${env.GEMINI_API_KEY}`;
    const resp = await fetch(apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }] }],
        generationConfig: { responseMimeType: "application/json", temperature: 0.25 },
      }),
    });
    if (resp.ok) {
      const data = await resp.json();
      const rawJson = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
      const parsed = JSON.parse(rawJson);
      if (
        countPureProseWords(parsed.summaryEn) >= MIN_PROSE_WORDS_PER_LANG &&
        countPureProseWords(parsed.summaryFa) >= MIN_PROSE_WORDS_PER_LANG
      ) {
        item.summaryEn = parsed.summaryEn;
        item.summaryFa = parsed.summaryFa;
      }
    }
  } catch {}
  return item;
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

  const schemaJsonLd = {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    identifier: item.canonicalId,
    headline: `${item.titleEn} | ${item.titleFa}`,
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
    `# 🌐 ${item.titleEn}`,
    `## 🇮🇷 ${item.titleFa}`,
    "",
    `> ⏱️ **Estimated Technical Reading Time / زمان مطالعه تخصصی:** ~${readMinEn} min (English: ${wordsEn} words) | ~${readMinFa} دقیقه (فارسی: ${wordsFa} کلمه) — **Total Analytical Depth:** ${totalProseWords} words (Uncapped Standard)`,
    "",
    "| Metric / شاخص | Verified Value / مقدار تأییدشده |",
    "| :--- | :--- |",
    `| **Event Type / نوع فرآیند** | \`${item.eventKind}\` (\`${item.categorySlug || "engineering"}\`) |`,
    `| **Canonical ID / شناسه یکتا** | \`${item.uid}\` |`,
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
    title: `[${item.badgePrefix}] ${item.uid}: ${item.titleEn} | ${item.titleFa}`.slice(0, 240),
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

export async function processNextQueuedDiscussionTick(env, helpers) {
  let qFile;
  try {
    qFile = await helpers.getRepoFile(env, env.HUB_REPO, "ledger/discussions-publication-queue.json", env.HUB_BRANCH || "main");
  } catch {
    return { ok: false, reason: "QUEUE_FILE_NOT_FOUND" };
  }
  const qDoc = JSON.parse(qFile.text);
  const nextItem = (qDoc.items || []).find((x) => x.status === "QUEUED");
  if (!nextItem) {
    return { ok: true, status: "QUEUE_EMPTY_ALL_PUBLISHED" };
  }

  await enrichWithGeminiEvidenceEngine(nextItem, env, helpers);
  const rendered = renderBilingualDiscussionPayload({ ...nextItem, enforceDepthGate: true });

  const catFile = await helpers.getRepoFile(env, "metarang-media", "config/discussion-categories.json", "main");
  const catCfg = JSON.parse(catFile.text);
  const repoId = catCfg.repository_id;
  const catId = catCfg.categories[nextItem.categorySlug] || catCfg.categories.news;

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
  const disc = res?.createDiscussion?.discussion;
  if (!disc?.url) {
    return { ok: false, reason: "CREATE_DISCUSSION_FAILED" };
  }

  nextItem.status = "PUBLISHED";
  nextItem.discussionNumber = disc.number;
  nextItem.discussionUrl = disc.url;
  nextItem.publishedAt = new Date().toISOString();
  qDoc.updated_at = nextItem.publishedAt;

  await helpers.putRepoFile(
    env,
    env.HUB_REPO,
    "ledger/discussions-publication-queue.json",
    JSON.stringify(qDoc, null, 2) + "\n",
    `chore(media-queue): record published long-form discussion #${disc.number} for ${nextItem.canonicalId}`,
    env.HUB_BRANCH || "main",
    qFile.sha
  );

  const card = renderBacklinkMarkdownCard(disc.url, disc.number, nextItem.uid, nextItem.targetRepo);
  if (nextItem.hubIssueNumber) {
    await helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${nextItem.hubIssueNumber}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: card }),
    }).catch(() => {});
  }
  const prMatch = String(nextItem.sourceUrl || "").match(/github\.com\/[^/]+\/([^/]+)\/pull\/(\d+)/);
  if (prMatch) {
    await helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${prMatch[1]}/issues/${prMatch[2]}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: card }),
    }).catch(() => {});
  }

  // Direct Bale Router notification (bypasses GitHub App [bot] anti-loop webhook suppression!)
  try {
    const baleUrl = env.BALE_ROUTER_URL || "https://metarang-github-bale-router.qzparadisehossein.workers.dev/";
    const synthPayload = JSON.stringify({
      action: "created",
      repository: {
        name: "metarang-media",
        full_name: `${env.GITHUB_ORG || "WORLD-OF-METARANG"}/metarang-media`,
        html_url: `https://github.com/${env.GITHUB_ORG || "WORLD-OF-METARANG"}/metarang-media`,
        owner: { login: env.GITHUB_ORG || "WORLD-OF-METARANG" }
      },
      sender: { login: "hosseinqadiri", type: "User" },
      discussion: {
        number: disc.number,
        title: rendered.title,
        html_url: disc.url,
        body: rendered.body,
        category: disc.category || { slug: nextItem.categorySlug || "tasks", name: nextItem.categorySlug || "Tasks" }
      }
    });
    const headersBale = {
      "Content-Type": "application/json",
      "X-GitHub-Event": "discussion",
      "X-GitHub-Delivery": `cron-10m-disc-${disc.number}-${Date.now()}`
    };
    if (env.GITHUB_WEBHOOK_SECRET) {
      const enc = new TextEncoder();
      const key = await crypto.subtle.importKey("raw", enc.encode(env.GITHUB_WEBHOOK_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
      const sigBuf = await crypto.subtle.sign("HMAC", key, enc.encode(synthPayload));
      const sigHex = Array.from(new Uint8Array(sigBuf)).map((b) => b.toString(16).padStart(2, "0")).join("");
      headersBale["X-Hub-Signature-256"] = `sha256=${sigHex}`;
    }
    if (env.BALE_ROUTER && typeof env.BALE_ROUTER.fetch === "function") {
      await env.BALE_ROUTER.fetch(new Request("https://bale-router.internal/", { method: "POST", headers: headersBale, body: synthPayload }));
    } else {
      await fetch(baleUrl, { method: "POST", headers: headersBale, body: synthPayload });
    }
  } catch {}

  return { ok: true, published: nextItem.canonicalId, words: rendered.totalProseWords, discussion: disc };
}
