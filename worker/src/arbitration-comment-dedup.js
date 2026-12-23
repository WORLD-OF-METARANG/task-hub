/**
 * Idempotent Arbitration Comment Deduplication (`Zero-PATCH` + `Zero-4x-Spam`).
 * Embeds `<!-- METARANG-ARB-DIGEST: <sha256> -->` covering
 * { head_sha, base_ref, verdict, sorted_failed_rules, sorted_blocking_leases, task_uid }.
 */

export const ARB_DIGEST_RE = /<!--\s*METARANG-ARB-DIGEST:\s*([a-f0-9]{64})\s*-->/i;
const LEGACY_BOX_RE = /<!--\s*METARANG-ARBITRATION-BOX\s*(\{.*?\})\s*-->/i;
const RULE_CODE_IN_BODY_RE = /\b(?:TH-0[1-5]|TH-04-QUEUED|CI-0[1-5]|TOPO-0[12]|CG-ALGO-01|AUD-0[1-5]|DOC-0[1-3]|CONS-01|AE-(?:MOD-01|HC-02|ISO-03|SIM-04)|PRIV-0[1-4]|DATA-0[1-4])\b/g;

export function buildArbitrationDigestPayload({
  headSha = "",
  baseRef = "",
  verdict = "",
  failedRules = [],
  blockingLeases = [],
  taskUid = "",
  dataImpactDigest = "",
} = {}) {
  const payload = {
    head_sha: String(headSha || "").trim(),
    base_ref: String(baseRef || "").trim(),
    verdict: String(verdict || "").trim().toUpperCase(),
    sorted_failed_rules: [...new Set((failedRules || []).map((r) => String(r || "").trim()).filter(Boolean))].sort(),
    sorted_blocking_leases: [...new Set((blockingLeases || []).map((b) => String(b || "").trim()).filter(Boolean))].sort(),
    task_uid: String(taskUid || "").trim().toUpperCase(),
  };
  if (dataImpactDigest) payload.data_impact_digest = String(dataImpactDigest).trim().toLowerCase();
  return payload;
}

export async function computeArbitrationDigest(params) {
  const canonical = JSON.stringify(buildArbitrationDigestPayload(params));
  const bytes = new TextEncoder().encode(canonical);
  const hashBuf = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(hashBuf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function formatArbitrationDigestMarker(digest) {
  return `<!-- METARANG-ARB-DIGEST: ${String(digest || "").trim().toLowerCase()} -->`;
}

export function extractArbitrationDigest(body) {
  const m = String(body || "").match(ARB_DIGEST_RE);
  return m ? m[1].toLowerCase() : "";
}

export function isArbitrationTimelineItem(item) {
  const body = String(item?.body || "");
  return (
    ARB_DIGEST_RE.test(body) ||
    body.includes("<!-- METARANG-ARBITRATION-BOX") ||
    body.includes("<!-- METARANG-ARBITRATION-VETO -->") ||
    body.includes("<!-- METARANG-ARBITRATION-APPROVED -->")
  );
}

function extractLegacySignature(body) {
  const text = String(body || "");
  const m = text.match(LEGACY_BOX_RE);
  if (!m) return null;
  try {
    const parsed = JSON.parse(m[1]);
    const codes = [...new Set(text.match(RULE_CODE_IN_BODY_RE) || [])].sort();
    return {
      head_sha: String(parsed.sha || "").trim(),
      verdict: String(parsed.verdict || "").trim().toUpperCase(),
      sorted_failed_rules: codes,
    };
  } catch {
    return null;
  }
}

export function getLatestArbitrationItem(items = []) {
  const filtered = (Array.isArray(items) ? items : [])
    .filter((it) => isArbitrationTimelineItem(it))
    .map((it) => ({
      item: it,
      ts: Date.parse(it?.submitted_at || it?.created_at || it?.updated_at || "") || 0,
      id: Number(it?.id || 0) || 0,
    }));
  if (!filtered.length) return null;
  filtered.sort((a, b) => (a.ts !== b.ts ? a.ts - b.ts : a.id - b.id));
  return filtered[filtered.length - 1].item;
}

export function shouldSuppressDuplicateArbitrationPost({
  existingReviews = [],
  existingComments = [],
  digest = "",
  headSha = "",
  verdict = "",
  failedRules = [],
} = {}) {
  const latest = getLatestArbitrationItem([...(existingReviews || []), ...(existingComments || [])]);
  if (!latest) return { suppress: false, reason: "NO_PRIOR_ARBITRATION_ITEM" };
  const latestBody = String(latest.body || "");
  const latestDigest = extractArbitrationDigest(latestBody);
  const normDigest = String(digest || "").trim().toLowerCase();
  if (latestDigest && normDigest && latestDigest === normDigest) {
    return { suppress: true, reason: "MATCHING_ARB_DIGEST", matchedDigest: latestDigest };
  }
  if (!latestDigest && headSha) {
    const legacy = extractLegacySignature(latestBody);
    const targetRules = [...new Set((failedRules || []).map((r) => String(r || "").trim()).filter(Boolean))].sort();
    if (
      legacy &&
      legacy.head_sha === String(headSha).trim() &&
      legacy.verdict === String(verdict).trim().toUpperCase() &&
      JSON.stringify(legacy.sorted_failed_rules) === JSON.stringify(targetRules)
    ) {
      return { suppress: true, reason: "MATCHING_LEGACY_SIGNATURE", legacy };
    }
  }
  return { suppress: false, reason: "STATE_TRANSITION_DETECTED", previousDigest: latestDigest || null };
}
