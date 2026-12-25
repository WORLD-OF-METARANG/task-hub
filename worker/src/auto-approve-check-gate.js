/**
 * Deterministic Latest Check-Run Gate Evaluator for Governance PR Auto-Approval.
 * Deduplicates check_runs by name (completed_at / started_at ISO timestamp + numeric id tie-breaker)
 * so superseded failures on the same headSha after PR body edits or job re-runs are ignored,
 * while genuine latest failures, pending/in_progress checks, or empty lists fail closed (412).
 */

const FAILING_CONCLUSIONS = new Set(["failure", "timed_out", "action_required", "cancelled", "startup_failure", "stale"]);

const REQUIRED_GATE_MATCHERS = [
  { key: "governance", match: (n) => n.includes("Validate Conventional Title") || n.endsWith("/ governance") || n === "governance" },
  { key: "auto-ci", match: (n) => n.includes("ci-summary-gate") },
  { key: "security-gate", match: (n) => n.includes("security-summary-gate") },
  { key: "ai-spec-gate", match: (n) => n.includes("gemini-spec-hard-gate") },
];

function parseIsoMs(val) {
  if (typeof val !== "string" || !val.trim()) return null;
  const ms = Date.parse(val);
  return Number.isFinite(ms) ? ms : null;
}

function parseNumId(val) {
  if (val === null || val === undefined || val === "") return null;
  const n = Number(val);
  return Number.isFinite(n) ? n : null;
}

export function buildLatestCheckRunsEndpoint(org, repoSlug, headSha) {
  const cleanOrg = encodeURIComponent(String(org || "").trim());
  const cleanRepo = encodeURIComponent(String(repoSlug || "").trim().split("/").pop());
  const cleanSha = encodeURIComponent(String(headSha || "").trim());
  return `/repos/${cleanOrg}/${cleanRepo}/commits/${cleanSha}/check-runs?filter=latest&per_page=100`;
}

export function isNewerCheckRun(candidate, incumbent) {
  const cComp = parseIsoMs(candidate?.completed_at);
  const cStart = parseIsoMs(candidate?.started_at);
  const iComp = parseIsoMs(incumbent?.completed_at);
  const iStart = parseIsoMs(incumbent?.started_at);
  const cTs = cComp !== null && cStart !== null ? Math.max(cComp, cStart) : (cComp ?? cStart);
  const iTs = iComp !== null && iStart !== null ? Math.max(iComp, iStart) : (iComp ?? iStart);
  const cId = parseNumId(candidate?.id);
  const iId = parseNumId(incumbent?.id);

  if (cTs !== null && iTs !== null) {
    if (cTs !== iTs) return cTs > iTs;
    if (cStart !== null && iStart !== null && cStart !== iStart) return cStart > iStart;
    if (cId !== null && iId !== null && cId !== iId) return cId > iId;
    return true;
  }
  if (cId !== null && iId !== null && cId !== iId) return cId > iId;
  if (cTs !== null || iTs !== null) return cTs !== null;
  return true;
}

export function deduplicateLatestCheckRuns(checkRuns) {
  if (!Array.isArray(checkRuns) || checkRuns.length === 0) return [];
  const latestByName = new Map();
  for (let i = 0; i < checkRuns.length; i += 1) {
    const run = checkRuns[i];
    if (!run || typeof run !== "object") continue;
    const key = String(run.name || "").trim() || `__unnamed_${i}`;
    if (!latestByName.has(key) || isNewerCheckRun(run, latestByName.get(key))) latestByName.set(key, run);
  }
  return Array.from(latestByName.values());
}

export function evaluateAutoApproveCheckRuns(checkRuns) {
  const latestRuns = deduplicateLatestCheckRuns(checkRuns);
  if (latestRuns.length === 0) {
    const missing = REQUIRED_GATE_MATCHERS.map((r) => ({ gate: r.key, status: "missing", conclusion: null }));
    return {
      eligible: false,
      statusCode: 412,
      latestRuns,
      verified: [],
      payload: { ok: false, error: "GATES_NOT_ALL_GREEN", missing_or_failed: missing, other_failures: [], pending_checks: [] },
    };
  }

  const arbVeto = latestRuns.find(
    (r) => String(r.name || "").trim() === "governance-arbitration-quorum" &&
      String(r.status || "").toLowerCase() === "completed" &&
      String(r.conclusion || "").toLowerCase() !== "success"
  );
  if (arbVeto) {
    return {
      eligible: false,
      statusCode: 412,
      latestRuns,
      verified: [],
      payload: { ok: false, error: "ARBITRATION_VETO_ACTIVE", check_run_id: arbVeto.id },
    };
  }

  const verified = [];
  const missingOrFailed = [];
  for (const req of REQUIRED_GATE_MATCHERS) {
    let found = null;
    for (const r of latestRuns) {
      if (req.match(String(r.name || "")) && (!found || isNewerCheckRun(r, found))) found = r;
    }
    const st = String(found?.status || "").toLowerCase();
    const conc = String(found?.conclusion || "").toLowerCase();
    if (!found || st !== "completed" || conc !== "success") {
      missingOrFailed.push({ gate: req.key, status: found?.status || "missing", conclusion: found?.conclusion || null });
    } else {
      verified.push({ gate: req.key, name: found.name, id: found.id, url: found.html_url });
    }
  }

  const anyFailure = latestRuns.filter(
    (r) => String(r.status || "").toLowerCase() === "completed" && FAILING_CONCLUSIONS.has(String(r.conclusion || "").toLowerCase())
  );
  const anyPending = latestRuns.filter((r) => String(r.status || "").toLowerCase() !== "completed");
  if (missingOrFailed.length > 0 || anyFailure.length > 0 || anyPending.length > 0) {
    return {
      eligible: false,
      statusCode: 412,
      latestRuns,
      verified,
      payload: {
        ok: false,
        error: "GATES_NOT_ALL_GREEN",
        missing_or_failed: missingOrFailed,
        other_failures: anyFailure.map((f) => ({ name: f.name, conclusion: f.conclusion })),
        pending_checks: anyPending.map((p) => ({ name: p.name, status: p.status || "pending" })),
      },
    };
  }

  return { eligible: true, statusCode: 200, latestRuns, verified, payload: null };
}
