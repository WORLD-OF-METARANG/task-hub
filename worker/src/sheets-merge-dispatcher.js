/**
 * Decentralized Squash Merge Dispatcher & Acyclic Apps Script Telemetry Receiver (<= 95 LOC, Pure Edge JS).
 */
import { evaluateLiveMergeGates, ghJson, verifySheetsHmacRequest } from "./sheets-merge-gates.js";

function jsonOut(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json; charset=utf-8" } });
}

export function buildSquashCommitTrailers(pr = {}, headCommitMsg = "", citizenId = "HM-2000001") {
  const combined = `${pr.body || ""}\n${headCommitMsg || ""}`;
  const seen = new Set(), lines = [];
  const pushUnique = (ln) => {
    const clean = String(ln || "").trim(), key = clean.toLowerCase();
    if (clean && !seen.has(key)) { seen.add(key); lines.push(clean); }
  };
  for (const m of combined.matchAll(/\b((?:EP|MR)-[A-Z0-9-]+)\b/gi)) pushUnique(`Task-UID: ${m[1].toUpperCase()}`);
  pushUnique(`Citizen-ID: ${String(citizenId || "HM-2000001").trim().toUpperCase()}`);
  for (const m of combined.matchAll(/\b((?:Closes|Fixes|Resolves|Refs)\s+(?:WORLD-OF-METARANG\/[A-Za-z0-9._-]+)?#\d+)\b/gi)) pushUnique(m[1]);
  for (const m of combined.matchAll(/^(Signed-off-by:\s+.+<[^>]+>)\s*$/gim)) pushUnique(m[1]);
  if (!lines.some((l) => l.toLowerCase().startsWith("signed-off-by:"))) {
    pushUnique("Signed-off-by: Hossein Qadiri <hosseinqadiri@users.noreply.github.com>");
  }
  return lines.join("\n");
}

export async function handleAppsScriptTelemetry(request, env) {
  const auth = await verifySheetsHmacRequest(request, env?.XP_AWARD_HMAC_SECRET);
  if (!auth.ok) return jsonOut({ ok: false, error: auth.error }, auth.status);
  return jsonOut({ ok: true, acknowledged: true, workflow_dispatched: false });
}

export async function handleSheetsMergeDispatch(request, env, ctx, ghFetchFn, gateDeps = {}) {
  const auth = await verifySheetsHmacRequest(request, env?.XP_AWARD_HMAC_SECRET);
  if (!auth.ok) return jsonOut({ ok: false, error: auth.error }, auth.status);

  const gates = await evaluateLiveMergeGates(env, ghFetchFn, auth.payload, gateDeps);
  if (!gates.ok) return jsonOut({ ok: false, error: gates.error }, gates.status || 412);
  if (gates.alreadyMerged) {
    return jsonOut({ ok: true, idempotent: true, used_admin: false, merge_commit_sha: gates.mergeCommitSha, merged_base_branch: gates.pr?.base?.ref || "main", quorum: "5/5" });
  }

  const { org, repo, prNum, sha, pr } = gates;
  const baseBranch = pr.base?.ref || "main", mergeMethod = (pr.head?.ref === "staging" && baseBranch === "main") ? "merge" : "squash";
  const commitDoc = await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/commits/${sha}`).catch(() => ({}));
  const commitMessage = buildSquashCommitTrailers(pr, commitDoc?.commit?.message || "", auth.payload.operator_citizen_id || "HM-2000001");

  const mergeRes = await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/pulls/${prNum}/merge`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      merge_method: mergeMethod, sha,
      commit_title: `${String(pr.title || "").trim()} (#${prNum})`,
      commit_message: commitMessage,
    }),
  });
  if (!mergeRes?.merged) return jsonOut({ ok: false, error: "GITHUB_SQUASH_MERGE_NOT_CONFIRMED" }, 409);

  const mergeSha = String(mergeRes.sha || ""), mergedAt = new Date().toISOString();
  const headRef = String(pr.head?.ref || "").trim();
  if (headRef && headRef !== "main" && headRef !== "staging") {
    const safeRef = headRef.split("/").map(encodeURIComponent).join("/");
    await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/git/refs/heads/${safeRef}`, { method: "DELETE" }).catch(() => null);
  }

  const hubRepo = String(env?.HUB_REPO || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim() || "task-hub";
  const hubBranch = String(env?.HUB_BRANCH || "main").trim() || "main";
  const disp = ghJson(ghFetchFn, env, `/repos/${org}/${hubRepo}/actions/workflows/refresh-sheets-manifest.yml/dispatches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ref: hubBranch,
      inputs: {
        reason: "wave-pr-merged", merged_wave_id: String(auth.payload.wave_id || "WAVE-01").slice(0, 32),
        merged_repo: repo, merged_pr_number: String(prNum), merge_commit_sha: mergeSha, merged_at_utc: mergedAt,
      },
    }),
  }).catch(() => null);
  if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(disp);
  else await disp;

  return jsonOut({
    ok: true, used_admin: false, merge_commit_sha: mergeSha, merged_at_utc: mergedAt, merged_base_branch: baseBranch,
    quorum: "5/5", five_vault_verdict: gates.fiveVaultVerdict, consumer_arbiter_status: gates.consumerArbiterStatus,
  });
}
