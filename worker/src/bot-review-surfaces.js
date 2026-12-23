/**
 * BOT-1001 responder surface resolver (<= 140 LOC).
 * Surfaces: `feature` (open feature PR), `stage_qa` (merged staging PR labelled stage:staging-qa whose Task-UID
 * has not reached main), `promotion` (open staging -> main PR). Returns null when no autonomous reply applies.
 */
import { extractTaskUid, isStageQaMergedPr, stageQaBranchName } from "./stage-qa-linkage.js";

export async function taskUidReachedMain(env, ghFetch, org, repo, taskUid, mainBranch = "main") {
  if (!taskUid) return false;
  const closed = (await ghFetch(env, `/repos/${org}/${repo}/pulls?state=closed&base=${mainBranch}&per_page=50`).catch(() => [])) || [];
  return closed.some((p) => p?.merged_at && extractTaskUid(p.body) === taskUid);
}

export async function resolveResponderSurface(env, ghFetch, { org, repo, prNumber, stageBranch = "staging", mainBranch = "main", commentId = "0" }) {
  if (!ghFetch) return { surface: "feature", taskUid: "", targetRef: "" };
  const pr = await ghFetch(env, `/repos/${org}/${repo}/pulls/${prNumber}`).catch(() => null);
  if (!pr || !pr.state) return { surface: "feature", taskUid: "", targetRef: "" };
  const taskUid = extractTaskUid(pr.body);
  const headRef = String(pr.head?.ref || "");
  if (pr.state === "open" && pr.base?.ref === mainBranch && headRef === stageBranch) {
    return { surface: "promotion", taskUid, targetRef: stageBranch, stageQaBranch: stageQaBranchName(taskUid, commentId) };
  }
  if (isStageQaMergedPr(pr, stageBranch)) {
    if (await taskUidReachedMain(env, ghFetch, org, repo, taskUid, mainBranch)) return null;
    return { surface: "stage_qa", taskUid, targetRef: stageBranch, stageQaBranch: stageQaBranchName(taskUid, commentId) };
  }
  if (pr.state === "open" && pr.base?.ref === stageBranch && headRef !== stageBranch) {
    return { surface: "feature", taskUid, targetRef: String(pr.head?.sha || headRef) };
  }
  if (pr.state === "open") return { surface: "feature", taskUid, targetRef: String(pr.head?.sha || headRef) };
  return null;
}
