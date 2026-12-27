/**
 * Decentralized 5-Vault + Consumer-Arbiter Live Merge Gates for Remediation_Waves (<= 98 LOC, Pure Edge JS).
 */
import { evaluateFiveVaultArbitration } from "./arbitration-council.js";
import { evaluateCrossRepoConsumerArbiters } from "./cross-repo-consumer-arbiter.js";
import { verifyDaoAndStageContext } from "./dao-prompt-voting.js";
import { didCiCheckRunsPass } from "./self-remediation.js";

export const WORKER_UA = { "User-Agent": "world-of-metarang-governance-worker" };
const BAD_CONC = new Set(["failure", "cancelled", "timed_out", "action_required", "startup_failure", "stale"]);
const FIVE_GATES = [
  ["Validate Conventional Title, Citizen-ID, DCO & Hub Metadata", "Validate Conventional Title, Issue Link, Citizen-ID & Zero-Override Gates", "governance"],
  ["ci-summary-gate"], ["security-summary-gate"], ["governance-arbitration-quorum"], ["gemini-spec-hard-gate"],
];

export async function ghJson(ghFetchFn, env, path, opts = {}) {
  const res = await ghFetchFn(env, path, { ...opts, headers: { ...WORKER_UA, ...(opts.headers || {}) } });
  if (res && typeof res.json === "function") {
    if (!res.ok) throw new Error(`GH_${res.status}:${path}`);
    return res.status === 204 ? null : await res.json();
  }
  return res;
}

async function paginateGh(ghFetchFn, env, base, pickArr, maxPages = 5) {
  const out = [];
  for (let p = 1; p <= maxPages; p++) {
    const arr = pickArr(await ghJson(ghFetchFn, env, `${base}${base.includes("?") ? "&" : "?"}per_page=100&page=${p}`));
    if (!Array.isArray(arr) || !arr.length) break;
    out.push(...arr);
    if (arr.length < 100) break;
  }
  return out;
}

export async function verifySheetsHmacRequest(request, secret, nowSec = Math.floor(Date.now() / 1000)) {
  const rawBody = await request.text();
  const ts = String(request.headers.get("X-MetaRang-Timestamp") || "").trim();
  const sigHdr = String(request.headers.get("X-MetaRang-Signature-256") || "").trim();
  if (!secret || !/^\d+$/.test(ts) || Math.abs(nowSec - Number(ts)) > 300 || !sigHdr.startsWith("sha256=")) return { ok: false, status: 401, error: "INVALID_OR_STALE_HMAC" };
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(String(secret)), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const exp = Array.from(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(`${ts}.${rawBody}`))), (b) => b.toString(16).padStart(2, "0")).join("");
  const got = sigHdr.slice(7).toLowerCase();
  let diff = exp.length ^ got.length;
  for (let i = 0; i < exp.length; i++) diff |= exp.charCodeAt(i) ^ (got.charCodeAt(i) || 0);
  if (diff !== 0) return { ok: false, status: 401, error: "HMAC_SIGNATURE_MISMATCH" };
  try { return { ok: true, rawBody, payload: JSON.parse(rawBody || "{}") }; }
  catch { return { ok: false, status: 400, error: "MALFORMED_JSON_PAYLOAD" }; }
}

export async function evaluateLiveMergeGates(env, ghFetchFn, payload = {}, deps = {}) {
  const org = String(env?.GITHUB_ORG || "WORLD-OF-METARANG").trim();
  const repo = String(payload.target_repo || "").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const prNum = Number(payload.pr_number || (String(payload.pr_url || "").match(/\/pull\/(\d+)/)?.[1]) || 0);
  const sha = String(payload.expected_head_sha || "").trim();
  if (!/^[A-Za-z0-9._-]+$/.test(repo) || prNum <= 0 || !/^[0-9a-f]{40}$/i.test(sha)) return { ok: false, status: 400, error: "INVALID_REPO_PR_OR_SHA" };
  const sleepFn = deps.sleepFn || ((ms) => new Promise((r) => setTimeout(r, ms)));
  let pr = await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/pulls/${prNum}`);
  if (pr?.merged === true && pr?.head?.sha === sha) return { ok: true, alreadyMerged: true, mergeCommitSha: pr.merge_commit_sha || sha, pr };
  for (let k = 0; k < 2 && pr?.state === "open" && pr?.mergeable === null; k++) { await sleepFn(1500); pr = await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/pulls/${prNum}`); }
  if (!(pr?.state === "open" && !pr?.draft && ["main", "staging"].includes(pr?.base?.ref) && pr?.head?.sha === sha && pr?.mergeable === true && pr?.mergeable_state === "clean")) return { ok: false, status: 409, error: `PR_NOT_CLEAN_MERGEABLE:${pr?.mergeable_state || "unknown"}` };
  const step = Number(String(payload.merge_seq || "1/1").split("/")[0]) || 1;
  if (step > 1) {
    const peers = Array.isArray(payload.upstream_peers) ? payload.upstream_peers : [];
    if (peers.length < step - 1) return { ok: false, status: 412, error: "MISSING_UPSTREAM_WAVE_PEERS" };
    for (const p of peers) {
      const pRepo = String(p.target_repo || "").replace(/^WORLD-OF-METARANG\//i, "").trim();
      const pNum = Number(p.pr_number || (String(p.pr_url || "").match(/\/pull\/(\d+)/)?.[1]) || 0);
      const uPr = pRepo && pNum > 0 ? await ghJson(ghFetchFn, env, `/repos/${org}/${pRepo}/pulls/${pNum}`) : null;
      if (!uPr?.merged || !uPr?.merge_commit_sha || (uPr?.base?.ref || "main") !== pr.base.ref) return { ok: false, status: 412, error: `UPSTREAM_NOT_MERGED:${pRepo}` };
      const uRuns = await paginateGh(ghFetchFn, env, `/repos/${org}/${pRepo}/commits/${uPr.merge_commit_sha}/check-runs?filter=latest`, (d) => d?.check_runs);
      if (!(deps.didCiCheckRunsPass || didCiCheckRunsPass)(uRuns) || uRuns.some((r) => BAD_CONC.has(String(r?.conclusion || "").toLowerCase()))) return { ok: false, status: 412, error: `UPSTREAM_MAIN_CI_FAILED:${pRepo}` };
    }
  }
  const runs = await paginateGh(ghFetchFn, env, `/repos/${org}/${repo}/commits/${sha}/check-runs?filter=latest`, (d) => d?.check_runs);
  if (!runs.length || runs.some((r) => String(r?.status || "").toLowerCase() !== "completed" || BAD_CONC.has(String(r?.conclusion || "").toLowerCase())) || !(deps.didCiCheckRunsPass || didCiCheckRunsPass)(runs)) return { ok: false, status: 412, error: "CHECK_RUNS_NOT_ALL_GREEN" };
  for (const aliases of FIVE_GATES) {
    if (!runs.some((cr) => String(cr?.conclusion || "").toLowerCase() === "success" && aliases.some((g) => cr?.name === g || String(cr?.name || "").endsWith(" / " + g)))) return { ok: false, status: 412, error: `MISSING_CONSTITUTIONAL_GATE:${aliases[0]}` };
  }
  const stDoc = await ghJson(ghFetchFn, env, `/repos/${org}/${repo}/commits/${sha}/status`);
  if ((stDoc?.statuses?.length || 0) > 0 && String(stDoc?.state || "").toLowerCase() !== "success") return { ok: false, status: 412, error: `COMMIT_STATUS_${stDoc?.state}` };
  const stageCtx = await verifyDaoAndStageContext(env, ghFetchFn, org, repo, prNum, pr, payload, deps, runs);
  if (!stageCtx.ok) return stageCtx;
  const files = await paginateGh(ghFetchFn, env, `/repos/${org}/${repo}/pulls/${prNum}/files`, (d) => d);
  const reviews = await paginateGh(ghFetchFn, env, `/repos/${org}/${repo}/pulls/${prNum}/reviews`, (d) => d);
  const arb = (deps.evaluateFiveVaultArbitration || evaluateFiveVaultArbitration)({ repo, prNumber: prNum, prTitle: pr.title || "", prBody: pr.body || "", prAuthor: pr.user?.login || "", prAuthorType: pr.user?.type || "", prHeadRef: pr.head?.ref || "", prBaseRef: pr.base?.ref || "main", headSha: sha, dokployStageEnabled: stageCtx.dokployStageEnabled, stageBranch: stageCtx.stageBranch, prComments: stageCtx.prComments, stageCiVerified: stageCtx.stageCiVerified, prLabels: (pr.labels || []).map((l) => l?.name || l), prReviews: reviews, files, sheetsSimulatorPassed: true });
  const cons = (deps.evaluateCrossRepoConsumerArbiters || evaluateCrossRepoConsumerArbiters)({ repo, prNumber: prNum, prTitle: pr.title || "", prBody: pr.body || "", files });
  if (arb?.verdict !== "APPROVE" || cons?.lockstepStatus === "LOCKSTEP_BLOCKED" || (cons?.votes || []).some((v) => v.vote === "VETO")) return { ok: false, status: 412, error: "FIVE_VAULT_OR_CONSUMER_VETO" };
  const latestRev = new Map();
  for (const rv of reviews) { if (rv?.user?.login && rv?.state && rv.state !== "COMMENTED") latestRev.set(rv.user.login.toLowerCase().replace(/\[bot\]$/, ""), rv); }
  if ([...latestRev.values()].some((r) => r.state === "CHANGES_REQUESTED")) return { ok: false, status: 412, error: "ACTIVE_CHANGES_REQUESTED" };
  const botRev = latestRev.get("world-of-metarang-governance-app");
  if (botRev?.state !== "APPROVED" || botRev?.commit_id !== sha) return { ok: false, status: 412, error: "MISSING_GOVERNANCE_BOT_APPROVAL_AT_SHA" };
  return { ok: true, org, repo, prNum, sha, pr, daoVerdict: stageCtx.daoVerdict, fiveVaultVerdict: `${arb.approvedCount || 5}/${arb.totalArbiters || 5}_APPROVE`, consumerArbiterStatus: cons?.lockstepStatus || "APPROVED" };
}
