/**
 * Pure multi-repository fan-out normalization, ALL-39-REPOS expansion,
 * sub-issue metadata builder, and progress_ratio (`k/N`) helpers.
 */

export function normalizeRepoSlug(rawSlug, orgName = "WORLD-OF-METARANG") {
  const cleaned = String(rawSlug || "")
    .trim()
    .replace(/^`|`$/g, "")
    .replace(/^https?:\/\/github\.com\//i, "");
  if (!cleaned) return "";
  const upper = cleaned.toUpperCase();
  if (upper === "NONE" || upper === "N/A" || upper === "-") return "";
  if (upper.replace("ALL-40-REPOS", "ALL-39-REPOS") === "ALL-39-REPOS" || upper === "ALL_39_REPOS") return "ALL-39-REPOS";

  const orgPrefix = `${String(orgName || "WORLD-OF-METARANG").toLowerCase()}/`;
  if (cleaned.toLowerCase().startsWith(orgPrefix)) {
    return cleaned.slice(orgPrefix.length).split("/")[0].trim();
  }
  return cleaned.split("/")[0].trim();
}

export function resolveFanoutTargets({
  targetRepo = "",
  sharedRepos = "",
  fanoutMode = "SINGLE_REPO",
  hubRepo = "task-hub",
  orgName = "WORLD-OF-METARANG",
  repoRegistry = null,
}) {
  const activeRegistryNames = Array.isArray(repoRegistry?.repositories)
    ? repoRegistry.repositories
        .filter((r) => (r.migration_status || "active") === "active")
        .map((r) => r.name)
        .filter(Boolean)
    : [];

  const tokens = [
    targetRepo,
    ...(Array.isArray(sharedRepos) ? sharedRepos : String(sharedRepos || "").split(/[,;\s]+/)),
  ]
    .map((t) => normalizeRepoSlug(t, orgName))
    .filter(Boolean);

  const hasAll39 =
    String(fanoutMode || "").toUpperCase().replace("ALL-40-REPOS", "ALL-39-REPOS") === "ALL-39-REPOS" ||
    tokens.includes("ALL-39-REPOS");

  const resolved = [];
  const pushUnique = (slug) => {
    if (!slug || slug.replace("ALL-40-REPOS", "ALL-39-REPOS") === "ALL-39-REPOS" || slug === hubRepo) return;
    if (!resolved.includes(slug)) resolved.push(slug);
  };

  if (hasAll39) {
    for (const rName of activeRegistryNames) {
      pushUnique(rName);
    }
  } else {
    for (const tok of tokens) {
      pushUnique(tok);
    }
  }

  return resolved;
}

export function computeSubIssueScore(baseScore, totalRepoUnits) {
  const num = Number(baseScore || 0);
  const units = Math.max(1, Number(totalRepoUnits || 1));
  return Math.round(num / units);
}

export function computeProgressRatio(completedCount, totalCount) {
  const total = Math.max(1, Number(totalCount || 1));
  const done = Math.min(total, Math.max(0, Number(completedCount || 0)));
  return `${done}/${total}`;
}

export function buildMirroredSubIssueBody({
  hubRepo = "task-hub",
  orgName = "WORLD-OF-METARANG",
  hubIssue,
  parentMeta = {},
  repoSlug,
  peerList = [],
  fanoutMode = "SPLIT_PER_REPO",
  targetDirectory = "",
}) {
  const includesHub =
    normalizeRepoSlug(parentMeta.target_repo, orgName) === hubRepo ||
    String(parentMeta.shared_repos || "")
      .split(/[,;\s]+/)
      .some((x) => normalizeRepoSlug(x, orgName) === hubRepo);

  const totalUnits = peerList.length + (includesHub ? 1 : 0) || 1;
  const subMeta = {
    task_uid: parentMeta.task_uid || "",
    epic_uid: parentMeta.epic_uid || "",
    parent_hub_issue: hubIssue.number,
    target_repo: repoSlug,
    fanout_mode: fanoutMode || parentMeta.fanout_mode || (peerList.length > 1 ? "SPLIT_PER_REPO" : "SINGLE_REPO"),
    tier: parentMeta.tier || "L2-standard",
    base_score: computeSubIssueScore(parentMeta.base_score || 0, totalUnits),
    template_version: parentMeta.template_version || "v2.2.0",
  };

  const allInvolved = includesHub ? [hubRepo, ...peerList] : peerList;
  const lines = [
    `<!-- METARANG-HUB-META ${JSON.stringify(subMeta)} -->`,
    `### 🔗 ایشوی همگام‌شده از مرکز فرماندهی (\`${orgName}/${hubRepo}#${hubIssue.number}\`)`,
    `- **شناسه یکتای تسک:** \`${subMeta.task_uid || "HUB-" + hubIssue.number}\``,
    `- **ایشوی مادر (مرجع اصلی وضعیت، XP و رزومه):** ${hubIssue.html_url}`,
    `- **مخزن اجرایی این ساب‌ایشو:** \`${orgName}/${repoSlug}\``,
    `- **کل مخازن همکار در این تسک (${allInvolved.length} مخزن):** ${allInvolved.map((r) => `\`${r}\``).join(", ")}`,
  ];
  if (targetDirectory) {
    lines.push(`- **مسیر دایرکتوری هدف:** \`${targetDirectory}\``);
  }
  lines.push("", (hubIssue.body || "").replace(/<!--\s*METARANG-HUB-META[\s\S]*?-->\s*/i, ""));
  return lines.join("\n");
}
