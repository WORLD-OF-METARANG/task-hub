/**
 * Uncached 24h DAO Prompt Verdict Gate, GOV-STAGE-11 Context Loader & Real-Time Vote Trigger (<= 104 LOC, Pure Edge JS).
 */
import { didCiCheckRunsPass } from "./self-remediation.js";

const UA = { "User-Agent": "world-of-metarang-governance-worker" };
const BLOCK_LABELS = new Set(["arbitration:veto", "do-not-merge", "stage:blocked"]);
const APPROVED_DAO = new Set(["APPROVED_FAST_TRACK", "FINAL_DAO_APPROVED"]);

async function callGhJson(ghFetchFn, env, path, opts = {}) {
  const res = await ghFetchFn(env, path, { ...opts, headers: { ...UA, ...(opts.headers || {}) } });
  if (res && typeof res.json === "function") {
    if (!res.ok) throw new Error(`GH_${res.status}:${path}`);
    return res.status === 204 ? null : await res.json();
  }
  return res;
}

export function decodeGhContentsJson(raw) {
  if (!raw || typeof raw !== "object") return { empty: true, doc: {} };
  if (typeof raw.content === "string") {
    const bin = atob(raw.content.replace(/\s+/g, ""));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return { empty: false, doc: JSON.parse(new TextDecoder("utf-8").decode(bytes) || "{}") };
  }
  const keys = Object.keys(raw);
  return keys.length === 0 ? { empty: true, doc: {} } : { empty: false, doc: raw };
}

export async function verifyDaoAndStageContext(env, ghFetchFn, org, repo, prNum, pr, payload = {}, deps = {}, headRuns = []) {
  const lbls = (pr?.labels || []).map((l) => String(l?.name || l || "").trim().toLowerCase());
  const hitLbl = lbls.find((l) => BLOCK_LABELS.has(l));
  if (hitLbl) return { ok: false, status: 412, error: `PR_BLOCKED_BY_LABEL:${hitLbl}` };

  const hubRepo = String(env?.HUB_REPO || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim() || "task-hub";
  const mockArbBypass = Boolean(deps.evaluateFiveVaultArbitration && !deps.enforceDaoInMock && deps.daoVotesDoc === undefined);
  let daoVerdict = "APPROVED_MOCK";
  if (!mockArbBypass) {
    let rawDao;
    try {
      rawDao = deps.daoVotesDoc !== undefined
        ? deps.daoVotesDoc
        : await callGhJson(ghFetchFn, env, `/repos/${org}/${hubRepo}/contents/ledger/dao_prompt_votes.json?ref=main`);
    } catch {
      return { ok: false, status: 412, error: "DAO_PROMPT_LEDGER_UNAVAILABLE" };
    }
    const dec = decodeGhContentsJson(rawDao);
    const hasLiveCreds = Boolean(env?.GITHUB_APP_ID || env?.GITHUB_TOKEN || deps.enforceDaoInMock || deps.daoVotesDoc !== undefined);
    if (!(dec.empty && !hasLiveCreds)) {
      const waveId = String(payload.wave_id || "WAVE-01").trim();
      const mapOrArr = dec.doc?.prompts || dec.doc?.waves || {};
      const entry = Array.isArray(mapOrArr) ? mapOrArr.find((p) => p?.wave_id === waveId || p?.prompt_id === `PROMPT-${waveId}`) : mapOrArr[waveId];
      if (!entry) return { ok: false, status: 412, error: `DAO_PROMPT_NOT_REGISTERED:${waveId}` };
      const devNet = Number(entry.developer_plus_net_units || 0), totNet = Number(entry.total_net_units || 0);
      const expMs = entry.expires_at_utc ? Date.parse(entry.expires_at_utc) : NaN;
      const expired = Number.isFinite(expMs) && (deps.nowMs || Date.now()) >= expMs;
      let v = String(entry.verdict || "").trim().toUpperCase();
      if (devNet < 0 || v === "BLOCKED_BY_DAO_IMPACT" || (expired && totNet < 0 && devNet <= 0)) return { ok: false, status: 412, error: "BLOCKED_BY_DAO_IMPACT" };
      if (expired && (devNet > 0 || (devNet === 0 && totNet > 0))) v = "FINAL_DAO_APPROVED";
      if (!APPROVED_DAO.has(v)) return { ok: false, status: 412, error: `DAO_VOTE_NOT_APPROVED:${v || "PENDING_24H_DAO_VOTE"}` };
      daoVerdict = v;
    }
  }

  const rawReg = deps.repoRegistryDoc !== undefined
    ? deps.repoRegistryDoc
    : await callGhJson(ghFetchFn, env, `/repos/${org}/${hubRepo}/contents/schema/repo-registry.json?ref=main`).catch(() => ({}));
  const regDoc = decodeGhContentsJson(rawReg).doc;
  const rEnt = (regDoc?.repositories || []).find((r) => String(r?.name || r?.repo_slug || "").toLowerCase() === repo.toLowerCase());
  const dokployStageEnabled = Boolean(deps.dokployStageEnabled ?? rEnt?.dokploy_stage_enabled ?? false);
  const stageBranch = String(deps.stageBranch || rEnt?.stage_branch || "staging").trim() || "staging";
  if ((pr?.base?.ref || "main") === stageBranch && !dokployStageEnabled) return { ok: false, status: 412, error: `STAGING_DISABLED_FOR_REPO:${repo}` };

  const rawComments = deps.prComments !== undefined
    ? deps.prComments
    : await callGhJson(ghFetchFn, env, `/repos/${org}/${repo}/issues/${prNum}/comments?per_page=100`).catch(() => []);
  const prComments = Array.isArray(rawComments) ? rawComments : [];
  let stageCiVerified;
  if (String(pr?.head?.ref || "").toLowerCase() === stageBranch.toLowerCase() && String(pr?.base?.ref || "").toLowerCase() === "main") {
    if (deps.stageCiVerified !== undefined) stageCiVerified = Boolean(deps.stageCiVerified);
    else {
      const sRuns = Array.isArray(headRuns) && headRuns.length ? headRuns : ((await callGhJson(ghFetchFn, env, `/repos/${org}/${repo}/commits/${pr.head.sha}/check-runs?filter=latest`).catch(() => ({})))?.check_runs || []);
      stageCiVerified = sRuns.length > 0 && (deps.didCiCheckRunsPass || didCiCheckRunsPass)(sRuns);
    }
  }
  return { ok: true, daoVerdict, dokployStageEnabled, stageBranch, prComments, stageCiVerified };
}

export async function handleDaoPromptWebhookOrVote(eventName, payload = {}, env = {}, ghFetchFn) {
  const evt = String(eventName || "").toLowerCase();
  const title = String(payload?.discussion?.title || payload?.prompt_title || "");
  const actor = String(payload?.sender?.login || payload?.actor || "").toLowerCase();
  if (!title.includes("[DAO-PROMPT-VOTE]") || actor.endsWith("[bot]") || actor === "world-of-metarang-governance-app") {
    return { ok: true, dispatched: false, reason: "IGNORED_NON_DAO_OR_BOT" };
  }
  const org = String(env?.GITHUB_ORG || "WORLD-OF-METARANG").trim();
  const hubRepo = String(env?.HUB_REPO || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim() || "task-hub";
  await callGhJson(ghFetchFn, env, `/repos/${org}/${hubRepo}/actions/workflows/refresh-sheets-manifest.yml/dispatches`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: String(env?.HUB_BRANCH || "main"), inputs: { reason: `dao-${evt || "vote"}`.slice(0, 60) } }),
  });
  return { ok: true, dispatched: true };
}
