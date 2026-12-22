import REPO_DOMAIN_META from "../../schema/repo-domain-metadata.json" with { type: "json" };

/**
 * Deterministic Taxonomy Label Inference & Org Label Provisioner (`MR-GOV-OPS-HARDEN-01`).
 * Ensures every WORLD-OF-METARANG/task-hub issue carries full canonical labels:
 *   domain:*, target:<repo>, tier:L1..L4, track:open-source, tech:aligned,
 *   stage:*, and cross:dual-repo / cross:multi-repo / epic:cross-repo when applicable.
 */

export const CANONICAL_LABEL_COLORS = Object.freeze({
  "domain:ui-ux": { color: "EC4899", description: "طراحی رابط و تجربه کاربری" },
  "domain:react": { color: "06B6D4", description: "توسعه فرانت‌اند React / Vite" },
  "domain:nextjs": { color: "0F172A", description: "توسعه فرانت‌اند Next.js" },
  "domain:golang": { color: "00ADD8", description: "میکروسرویس‌های Go و gRPC" },
  "domain:laravel": { color: "EF4444", description: "بک‌اند PHP 8.4 / Laravel 13" },
  "domain:unity": { color: "6366F1", description: "دنیای سه‌بعدی Unity 6 و سرور بازی" },
  "domain:3d-assets": { color: "8B5CF6", description: "مدل‌سازی سه‌بعدی، GLB و KTX2" },
  "domain:blockchain": { color: "F59E0B", description: "قرارداد هوشمند Solidity و دائو" },
  "domain:ai-mcp": { color: "10B981", description: "هوش مصنوعی، NPC و پروتکل MCP" },
  "domain:gis": { color: "14B8A6", description: "نقشه ملی و داده‌های جغرافیایی" },
  "domain:devops": { color: "475569", description: "امنیت، گیت CI/CD و زیرساخت" },
  "stage:backlog": { color: "CBD5E1", description: "در صف برنامه‌ریزی" },
  "stage:tech-review": { color: "F97316", description: "در انتظار تأیید گیت تکنولوژی روز" },
  "stage:blocked": { color: "DC2626", description: "مسدود به دلیل پیش‌نیاز تسک مشترک" },
  "stage:scheduled": { color: "3B82F6", description: "زمان‌بندی‌شده برای انتقال به مخزن مقصد" },
  "stage:in-progress": { color: "0284C7", description: "در حال پیاده‌سازی و بررسی فعال" },
  "stage:dispatched": { color: "2563EB", description: "منتقل‌شده به مخزن تخصصی" },
  "stage:staging-qa": { color: "F59E0B", description: "ادغام‌شده در شاخه staging و در انتظار تست Dokploy و k6" },
  "stage:completed": { color: "16A34A", description: "تکمیل، اعتبارسنجی و ثبت‌شده در رزومه" },
  "promotion:staging-to-main": { color: "0EA5E9", description: "PR رسمی ارتقای شاخه staging به main (نیازمند AUD-05)" },
  "hotfix:emergency-main": { color: "DC2626", description: "استثنای اضطراری باگ‌فیکس مستقیم روی main (TH-05 override)" },
  "tier:L1-starter": { color: "86EFAC", description: "سطح ۱ پایه (امتیاز پایه 100)" },
  "tier:L2-standard": { color: "60A5FA", description: "سطح ۲ استاندارد (امتیاز پایه 250)" },
  "tier:L3-advanced": { color: "C084FC", description: "سطح ۳ تخصصی (امتیاز پایه 500)" },
  "tier:L4-architect": { color: "F43F5E", description: "سطح ۴ معماری/پژوهشی (امتیاز پایه 1000)" },
  "track:open-source": { color: "0D9488", description: "مشارکت متن‌باز و رزومه بین‌المللی" },
  "tech:aligned": { color: "64748B", description: "هم‌تراز با استک فعلی مخزن" },
  "tech:modern": { color: "0EA5E9", description: "بهره‌گیری از ابزار مدرن تأییدشده" },
  "tech:proposal": { color: "E11D48", description: "پیشنهاد تکنولوژی جدید (نیازمند بررسی معماری)" },
  "cross:dual-repo": { color: "7C3AED", description: "تسک هماهنگ دو مخزنی" },
  "cross:multi-repo": { color: "6D28D9", description: "تسک هماهنگ چندمخزنی (۳ مخزن یا بیشتر)" },
  "epic:cross-repo": { color: "7C3AED", description: "تسک مشترک میان‌مخزنی (Master Epic)" },
});

const TAXONOMY_DOMAIN_OVERRIDES = Object.freeze({
  ...(REPO_DOMAIN_META?.taxonomy_domain_overrides || {}),
});
const HUB_EXEMPT_REPOS = new Set(REPO_DOMAIN_META?.hub_exempt_repos || []);
const SENTINEL_ALL_REPOS_RE = /^all[-_]\d+[-_]repos$/i;

const VALID_DOMAINS = new Set([
  "ui-ux", "react", "nextjs", "golang", "laravel",
  "unity", "3d-assets", "blockchain", "ai-mcp", "gis", "devops",
]);

const IGNORED_REPO_TOKENS = new Set([
  "", "none", "n/a", "-", "null", "undefined",
]);
function isAllReposSentinel(t) { return SENTINEL_ALL_REPOS_RE.test(String(t || "").trim()); }
function isIgnoredRepoToken(t) { const l = String(t || "").trim().toLowerCase(); return IGNORED_REPO_TOKENS.has(l) || isAllReposSentinel(l); }

export function mapRepoToDomain(repoSlug, repoEntry = null) {
  const clean = String(repoSlug || "").replace(/^WORLD-OF-METARANG\//i, "").trim().toLowerCase();
  if (TAXONOMY_DOMAIN_OVERRIDES[clean]) return TAXONOMY_DOMAIN_OVERRIDES[clean];

  const br = String(repoEntry?.science_branch || "").trim().toLowerCase();
  if (br === "ui-ux-design-systems") return "ui-ux";
  if (br === "frontend-engineering" || br === "shared-client-runtime-sdk" || br === "frontend-web3-engineering") return "nextjs";
  if (br === "backend-distributed") return "golang";
  if (br === "3d-spatial-unity") return "unity";
  if (br === "blockchain-cryptography") return "blockchain";
  if (br === "ai-agents-mcp" || br === "ai-codebase-intelligence") return "ai-mcp";
  return "devops";
}

export function getLabelStyle(labelName) {
  if (CANONICAL_LABEL_COLORS[labelName]) return CANONICAL_LABEL_COLORS[labelName];
  if (labelName.startsWith("target:")) {
    const slug = labelName.slice("target:".length);
    return { color: "1D4ED8", description: `مخزن مقصد WORLD-OF-METARANG/${slug}` };
  }
  return { color: "475569", description: `MetaRang taxonomy label ${labelName}` };
}

export function inferIssueTaxonomyLabels(issue, repoRegistry = null, existingMeta = null, hubRepo = "task-hub") {
  const title = String(issue?.title || "");
  const body = String(issue?.body || "");
  const existingLabels = (issue?.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean);
  const existingSet = new Set(existingLabels);

  const repos = Array.isArray(repoRegistry?.repositories) ? repoRegistry.repositories : [];
  const repoByLower = new Map();
  for (const r of repos) {
    const slug = String(r.name || r.repo_slug || "").trim();
    if (slug) repoByLower.set(slug.toLowerCase(), r);
  }

  // 1. Parse Task-UID / Epic-UID
  const uidMatch = title.match(/\[([A-Z0-9][A-Z0-9-]{2,35})\]/i);
  const taskUid = String(existingMeta?.task_uid || (uidMatch ? uidMatch[1] : "")).trim().toUpperCase();
  const isEpic = taskUid.startsWith("EP-") || /اپیک|\bepic\b/i.test(title);

  // 2. Resolve target repository & multi-repo scope
  const cleanSlug = (val) =>
    String(val || "")
      .trim()
      .replace(/^`|`$/g, "")
      .replace(/^https?:\/\/github\.com\/[^/]+\//i, "")
      .replace(/^WORLD-OF-METARANG\//i, "")
      .split(/[/?#\s]/)[0]
      .trim();

  let targetRepo = cleanSlug(existingMeta?.target_repo || "");
  if (!targetRepo || isIgnoredRepoToken(targetRepo)) {
    const existingTarget = existingLabels.find((l) => l.startsWith("target:"));
    if (existingTarget) {
      targetRepo = existingTarget.slice("target:".length).trim();
    }
  }
  if (!targetRepo || isIgnoredRepoToken(targetRepo)) {
    const orgMentions = [...`${title}\n${body}`.matchAll(/WORLD-OF-METARANG\/([a-zA-Z0-9._-]+)/g)]
      .map((m) => m[1])
      .filter((s) => repoByLower.has(s.toLowerCase()));
    const nonHub = orgMentions.find((s) => s.toLowerCase() !== hubRepo.toLowerCase());
    targetRepo = nonHub || orgMentions[0] || "";
  }
  if (!targetRepo || isIgnoredRepoToken(targetRepo)) {
    // Match known repo slugs inside backticks or word boundaries
    for (const [lowerSlug, entry] of repoByLower.entries()) {
      if (HUB_EXEMPT_REPOS.has(lowerSlug) || lowerSlug === hubRepo.toLowerCase()) continue;
      if (`${title}\n${body}`.toLowerCase().includes(lowerSlug)) {
        targetRepo = entry.name || lowerSlug;
        break;
      }
    }
  }
  if (!targetRepo || isIgnoredRepoToken(targetRepo)) {
    targetRepo = hubRepo;
  }
  // Normalize casing from registry if known
  const targetEntry = repoByLower.get(targetRepo.toLowerCase()) || null;
  if (targetEntry?.name) targetRepo = targetEntry.name;

  // Collect shared/mentioned repos for cross:* classification
  const rawShared = String(existingMeta?.shared_repos || "");
  const sharedTokens = rawShared
    .split(/[,;]+/)
    .map((s) => cleanSlug(s))
    .filter(Boolean);
  const mentionsAllRepos =
    sharedTokens.some((t) => isAllReposSentinel(t)) ||
    /\b(all[-_](39|40)[-_]repos)\b|39 مخزن|40 مخزن|۳۹ مخزن|۴۰ مخزن|12 مخزن|۱۲ مخزن|موج\s*[1-3۱-۳]/i.test(title);

  const involvedRepos = new Set([targetRepo.toLowerCase()]);
  for (const tok of sharedTokens) {
    if (!isIgnoredRepoToken(tok)) involvedRepos.add(tok.toLowerCase());
  }
  const repoCountHintMatch = title.match(/\((\d+)\s*مخزن/);
  const hintedRepoCount = repoCountHintMatch ? Number(repoCountHintMatch[1]) : 0;

  // 3. Domain label
  let domainLabel = existingLabels.find((l) => l.startsWith("domain:")) || "";
  if (!domainLabel) {
    const metaDom = String(existingMeta?.domain || "").trim().toLowerCase();
    const repoDom = mapRepoToDomain(targetRepo, targetEntry);
    if (VALID_DOMAINS.has(metaDom) && (metaDom !== "devops" || repoDom === "devops")) {
      domainLabel = `domain:${metaDom}`;
    } else if (/web3|blockchain|defi|solidity/i.test(title)) {
      domainLabel = "domain:blockchain";
    } else if (/unity|3d world/i.test(title)) {
      domainLabel = "domain:unity";
    } else if (/3d marketplace|3d assets/i.test(title)) {
      domainLabel = "domain:3d-assets";
    } else if (/ui\/ux|frontend|i18n/i.test(title)) {
      domainLabel = "domain:ui-ux";
    } else if (/ai\s*&\s*media|mcp|npc/i.test(title)) {
      domainLabel = "domain:ai-mcp";
    } else if (/core backend|sso/i.test(title)) {
      domainLabel = "domain:golang";
    } else {
      domainLabel = `domain:${repoDom}`;
    }
  }

  // 4. Tier label
  let tierLabel = existingLabels.find((l) => /^tier:L[1-4]-/i.test(l)) || "";
  if (!tierLabel) {
    const metaTier = String(existingMeta?.tier || "").trim();
    const bodyTier = `${title}\n${body}`.match(/\b(L1-starter|L2-standard|L3-advanced|L4-architect)\b/i);
    if (/^L[1-4]-[a-z]+$/i.test(metaTier)) {
      tierLabel = `tier:${metaTier}`;
    } else if (bodyTier) {
      tierLabel = `tier:${bodyTier[1]}`;
    } else if (isEpic || /WAVE[1-3]|INTEL-MESH|HARDEN|ENGINE|BOOTSTRAP/i.test(taskUid)) {
      tierLabel = "tier:L4-architect";
    } else if (/REM-\d+|DEDUP|CRON|BALE|SYNC|AUDIT/i.test(taskUid)) {
      tierLabel = "tier:L3-advanced";
    } else {
      tierLabel = "tier:L2-standard";
    }
  }

  // 5. Track & Tech labels
  const trackLabel = existingLabels.find((l) => l.startsWith("track:")) || "track:open-source";
  const techLabel = existingLabels.find((l) => l.startsWith("tech:")) || "tech:aligned";

  // 6. Stage label
  const isClosed = String(issue?.state || "open").toLowerCase() === "closed";
  const hasAssignee = Boolean(issue?.assignee || (Array.isArray(issue?.assignees) && issue.assignees.length > 0));
  const rawDeps = String(existingMeta?.depends_on || "").trim();
  const hasDeps = Boolean(rawDeps && rawDeps.toUpperCase() !== "NONE");
  const existingStage = existingLabels.find((l) => l.startsWith("stage:")) || "";
  let stageLabel = existingStage;
  if (isClosed) {
    stageLabel = "stage:completed";
  } else if (!stageLabel) {
    if (hasAssignee) stageLabel = "stage:in-progress";
    else if (hasDeps) stageLabel = "stage:blocked";
    else stageLabel = "stage:scheduled";
  }

  // 7. Cross-repo / Epic labels
  const crossLabels = [];
  if (isEpic) crossLabels.push("epic:cross-repo");
  const effectiveMulti = isEpic || mentionsAllRepos || involvedRepos.size >= 3 || hintedRepoCount >= 3;
  const effectiveDual = !effectiveMulti && (involvedRepos.size === 2 || hintedRepoCount === 2);
  if (effectiveMulti && !existingSet.has("cross:multi-repo")) {
    crossLabels.push("cross:multi-repo");
  } else if (effectiveDual && !existingSet.has("cross:multi-repo") && !existingSet.has("cross:dual-repo")) {
    crossLabels.push("cross:dual-repo");
  }

  const targetLabel = `target:${targetRepo}`;
  const desired = [
    domainLabel,
    targetLabel,
    tierLabel,
    trackLabel,
    techLabel,
    stageLabel,
    ...crossLabels,
  ].filter(Boolean);

  const labelsToAdd = [...new Set(desired.filter((lbl) => !existingSet.has(lbl)))];
  const labelsToRemove = [];
  if (isClosed) {
    for (const lbl of existingLabels) {
      if (lbl.startsWith("stage:") && lbl !== "stage:completed") {
        labelsToRemove.push(lbl);
      }
    }
  }
  if (effectiveMulti && existingSet.has("cross:dual-repo")) {
    labelsToRemove.push("cross:dual-repo");
  }

  return {
    taskUid,
    targetRepo,
    desiredLabels: [...new Set(desired)],
    labelsToAdd,
    labelsToRemove: [...new Set(labelsToRemove)],
  };
}

export async function ensureAndApplyIssueTaxonomyLabels(env, issue, repoRegistry, existingMeta, helpers) {
  const plan = inferIssueTaxonomyLabels(issue, repoRegistry, existingMeta, env.HUB_REPO || "task-hub");
  if (!plan.labelsToAdd.length && !plan.labelsToRemove.length) {
    return { applied: false, ...plan };
  }

  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const hubRepo = env.HUB_REPO || "task-hub";

  // Ensure every missing label exists in task-hub with consistent org colors
  for (const lbl of plan.labelsToAdd) {
    const style = getLabelStyle(lbl);
    try {
      await helpers.ghFetch(env, `/repos/${org}/${hubRepo}/labels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: lbl,
          color: style.color,
          description: style.description.slice(0, 100),
        }),
      });
    } catch {
      // 422 already_exists is expected and harmless
    }
  }

  if (plan.labelsToAdd.length) {
    await helpers.ghFetch(env, `/repos/${org}/${hubRepo}/issues/${issue.number}/labels`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels: plan.labelsToAdd }),
    });
  }

  for (const rm of plan.labelsToRemove) {
    await helpers.ghFetch(
      env,
      `/repos/${org}/${hubRepo}/issues/${issue.number}/labels/${encodeURIComponent(rm)}`,
      { method: "DELETE" }
    ).catch(() => {});
  }

  return { applied: true, ...plan };
}
