// MR-INFRA-10-MEDIA-BALE: 10-Minute Staged Bilingual (EN/FA) SEO/GEO Discussion Queue & Bidirectional Back-Link Engine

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

export function renderBilingualDiscussionPayload(item) {
  const sla = item.eventKind === "TASK_DELIVERY"
    ? computeSlaDeliveryBadge(item.createdAt, item.mergedAt, item.slaDue, item.estimatedDays)
    : null;

  const schemaJsonLd = {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    identifier: item.canonicalId,
    headline: `${item.titleEn} | ${item.titleFa}`,
    inLanguage: ["en", "fa"],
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
    `# 🌐 ${item.titleEn}`,
    `## 🇮🇷 ${item.titleFa}`,
    "",
    "| Metric / شاخص | Verified Value / مقدار تأییدشده |",
    "| :--- | :--- |",
    `| **Event Type / نوع فرآیند** | \`${item.eventKind}\` |`,
    `| **Canonical ID / شناسه یکتا** | \`${item.uid}\` |`,
    `| **Repository / مخزن هدف** | [\`WORLD-OF-METARANG/${item.targetRepo}\`](https://github.com/WORLD-OF-METARANG/${item.targetRepo}) |`,
    ...(item.specialistGithub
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
    "## 🇬🇧 Executive & Technical Overview (English)",
    item.summaryEn,
    "",
    "## 🇮🇷 شرح فنی و دستاورد اجرایی (فارسی)",
    item.summaryFa,
    "",
    "---",
    "",
    "### 🤖 Structured Crawler Metadata (Schema.org JSON-LD for Search & AI Engines)",
    "```json",
    JSON.stringify(schemaJsonLd, null, 2),
    "```",
  ].join("\n");

  return {
    title: `[${item.badgePrefix}] ${item.uid}: ${item.titleEn} | ${item.titleFa}`.slice(0, 240),
    body,
    sla,
    schemaJsonLd,
  };
}

export function renderBacklinkMarkdownCard(discussionUrl, discussionNumber, uid, targetRepo) {
  return [
    `### 🔗 ثبت در دیسکاشن رسمی سازمان و رسانه | Official Organization Discussion Back-Link`,
    `- **Canonical Discussion:** [WORLD-OF-METARANG/metarang-media#${discussionNumber}](${discussionUrl})`,
    `- **Organization Feed:** [View on WORLD-OF-METARANG Discussions](https://github.com/orgs/WORLD-OF-METARANG/discussions)`,
    `- **Tracked Identifier:** \`${uid}\` (\`WORLD-OF-METARANG/${targetRepo}\`)`,
  ].join("\n");
}
