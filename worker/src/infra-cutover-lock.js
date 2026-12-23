/**
 * GOV-AUTONOMY-15 (AUTON-06 Part 3 / M6) Infrastructure Cutover Lock Guard (<= 140 LOC).
 * Prevents premature auto-closing of issues labeled `infra:architect-lock` or carrying
 * `<!-- METARANG-INFRA-LOCK -->` until `hosseinqadiri` posts `[ARCHITECT-INFRA-COMPLETED: HM-2000001]`
 * with all infra checkboxes checked.
 */

export const INFRA_LOCK_LABEL = "infra:architect-lock";
export const INFRA_LOCK_MARKER = "<!-- METARANG-INFRA-LOCK -->";
export const ARCHITECT_LOGIN = "hosseinqadiri";
export const ARCHITECT_INFRA_DONE_TOKEN = "[ARCHITECT-INFRA-COMPLETED: HM-2000001]";
export const ARCHITECT_BALE_MENTION = "[مدیریت گیت](uid:1296860573)";

export function isInfraLockedIssue(issue = {}) {
  const labels = (issue.labels || []).map((l) => String(typeof l === "string" ? l : l?.name || "").toLowerCase());
  const body = String(issue.body || "");
  return labels.includes(INFRA_LOCK_LABEL) || body.includes(INFRA_LOCK_MARKER);
}

export function hasUncheckedInfraCheckboxes(body = "") {
  return /^\s*-\s*\[\s\]\s+/m.test(String(body || ""));
}

export function hasArchitectInfraCompletion(issue = {}, comments = []) {
  if (hasUncheckedInfraCheckboxes(issue.body || "")) {
    return false;
  }
  return (comments || []).some((c) => {
    const login = String(c?.user?.login || c?.author || "").trim().toLowerCase();
    const body = String(c?.body || "");
    return login === ARCHITECT_LOGIN && body.includes(ARCHITECT_INFRA_DONE_TOKEN);
  });
}

export async function enforceInfraCutoverLockOnClose({
  org = "WORLD-OF-METARANG",
  repo,
  issue,
  comments = [],
  ghFetch,
  notifyBale = null,
} = {}) {
  if (!issue || !isInfraLockedIssue(issue)) {
    return { locked: false, reopened: false };
  }
  if (hasArchitectInfraCompletion(issue, comments)) {
    return { locked: true, reopened: false, reason: "ARCHITECT_INFRA_COMPLETED_VERIFIED" };
  }

  const issueNumber = Number(issue.number);
  const unchecked = hasUncheckedInfraCheckboxes(issue.body || "");
  if (typeof ghFetch === "function") {
    await ghFetch(`/repos/${org}/${repo}/issues/${issueNumber}`, {
      method: "PATCH",
      body: JSON.stringify({ state: "open" }),
    });
    const commentBody = [
      `<!-- METARANG-INFRA-LOCK-REOPEN:${issueNumber} -->`,
      `### 🔒 بازگشایی خودکار ایشوی قفل‌شده زیرساختی (\`AUTON-06\` / \`infra:architect-lock\`)`,
      "",
      `ایشوی \`${org}/${repo}#${issueNumber}\` دارای قفل \`${INFRA_LOCK_LABEL}\` است و پیش از تکمیل عملیات زیرساختی توسط معمار ارشد (\`@${ARCHITECT_LOGIN}\`) قابل بستن نیست.`,
      unchecked ? "- ⚠️ هنوز چک‌باکس‌های تکمیل‌نشده (`- [ ]`) در متن ایشو باقی مانده است." : "",
      `- برای بستن مجاز، پس از تیک زدن تمامی چک‌باکس‌ها، دیدگاه حاوی \`${ARCHITECT_INFRA_DONE_TOKEN}\` توسط \`@${ARCHITECT_LOGIN}\` الزامی است.`,
    ].filter(Boolean).join("\n");

    await ghFetch(`/repos/${org}/${repo}/issues/${issueNumber}/comments`, {
      method: "POST",
      body: JSON.stringify({ body: commentBody }),
    });
  }

  if (typeof notifyBale === "function") {
    await notifyBale({
      repo,
      text: `🔒 [AUTON-06 INFRA-LOCK] ایشوی ${org}/${repo}#${issueNumber} به‌صورت پیش‌ازموعد بسته شد و مجدداً بازگشایی گردید. ${ARCHITECT_BALE_MENTION}`,
    });
  }

  return {
    locked: true,
    reopened: true,
    unchecked_boxes: unchecked,
    rule_code: "AUTON-06",
  };
}
