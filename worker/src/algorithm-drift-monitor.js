/**
 * WORLD-OF-METARANG — Algorithm Drift Monitor (Rule CG-ALGO-01) & Post-Merge Sync Dispatcher
 * Single-responsibility Worker module (GOV-MODULAR-07 & GOV-ALGO-10):
 *   - Zero KV writes (bounded in-memory isolate cache with 5-minute TTL).
 *   - Evaluates CG-ALGO-01 for arbiter:repo-topology-code-graph (Algorithm Impact Notice + invariant-lock VETO if uncovered).
 *   - Dispatches `repository_dispatch` (`algorithm-registry-sync`) to `core-algorithms` on merged PRs touching algorithms.
 *   - Dispatches `repository_dispatch` (`constitution-refresh`) to `executive-specs` when Control-Plane governance rules merge.
 */

const TEST_FILE_RE =
  /(?:^|\/)(?:__tests__|tests?)\/|(?:^|\/)(?:test_|spec_)|(?:^|\/)(?:tests?|specs?)\.[a-z0-9]+$|(?:[._-](?:tests?|specs?)\.)|(?:(?:Test|Tests|Spec|Specs)\.[a-z0-9]+$)|(?:\.t\.sol$)/i;
const RUNTIME_CODE_RE = /\.(?:js|mjs|cjs|ts|tsx|py|go|php|sol|cs)$/i;
const ALGO_PATH_HINT_RE =
  /(?:^|\/)(?:algorithms?|pricing|scoring|scheduler|allocator|arbiter|sanitiz|limiter|vesting|treasury|metrics|synthesizer|had[-_]?e[-_]?tasar)/i;

const ALGO_CACHE_TTL_MS = 5 * 60 * 1000;
let cachedAlgoRegistry = null;
let cachedAlgoFetchedAt = 0;

function fnv1aHex(input = "") {
  let h1 = 0x811c9dc5;
  let h2 = 0x9e3779b9;
  const s = String(input || "");
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    h1 ^= c;
    h1 = Math.imul(h1, 0x01000193) >>> 0;
    h2 ^= c + ((i + 1) & 0xff);
    h2 = Math.imul(h2, 0x85ebca6b) >>> 0;
  }
  return h1.toString(16).padStart(8, "0") + h2.toString(16).padStart(8, "0");
}

export function clearAlgorithmRegistryCache() {
  cachedAlgoRegistry = null;
  cachedAlgoFetchedAt = 0;
}

export async function fetchAlgorithmRegistryCached(env, helpers, org = "WORLD-OF-METARANG") {
  const now = Date.now();
  if (cachedAlgoRegistry && now - cachedAlgoFetchedAt < ALGO_CACHE_TTL_MS) {
    return cachedAlgoRegistry;
  }
  try {
    if (helpers && typeof helpers.getRepoFile === "function") {
      const file = await helpers.getRepoFile(env, "core-algorithms", "catalog/algorithms-registry.json", "main");
      if (file?.text) {
        cachedAlgoRegistry = JSON.parse(file.text);
        cachedAlgoFetchedAt = now;
        return cachedAlgoRegistry;
      }
    }
  } catch {}
  return { algorithms: [] };
}

export function evaluateAlgorithmImpact({ repo = "", files = [], algorithmRegistry = null, isBot = false } = {}) {
  const repoLow = String(repo || "").toLowerCase();
  const entries = Array.isArray(algorithmRegistry?.algorithms) ? algorithmRegistry.algorithms : [];
  const byPath = new Map();
  for (const entry of entries) {
    if (String(entry?.source_repo || "").toLowerCase() !== repoLow) continue;
    const fp = String(entry.file_path || "");
    if (!fp) continue;
    if (!byPath.has(fp)) byPath.set(fp, []);
    byPath.get(fp).push(entry);
  }

  const touchedTestFiles = files
    .filter((f) => String(f?.status || "") !== "removed" && TEST_FILE_RE.test(String(f?.filename || "")))
    .map((f) => String(f.filename));

  const impacts = [];
  const vetoFindings = [];
  const advisoryReasonsEn = [];
  const advisoryReasonsFa = [];

  for (const f of files) {
    const fname = String(f?.filename || "");
    const fstatus = String(f?.status || "modified");
    const patch = String(f?.patch || "");
    if (!fname || fname.endsWith(".md") || TEST_FILE_RE.test(fname)) continue;

    const patchFp = fnv1aHex(`${fname}\n${patch}`);
    const matched = byPath.get(fname) || [];
    if (matched.length > 0) {
      for (const alg of matched) {
        const locked = Boolean(alg.invariant_locked);
        const impact = {
          algoId: String(alg.algo_id || "UNKNOWN"),
          category: String(alg.category || "unknown"),
          filePath: fname,
          invariantLocked: locked,
          status: fstatus,
          patchFingerprint: patchFp,
          hasTestCoverageInPr: touchedTestFiles.length > 0,
        };
        impacts.push(impact);
        if (locked && touchedTestFiles.length === 0 && !isBot) {
          vetoFindings.push({
            ruleCode: "CG-ALGO-01",
            evidence: `\`${impact.algoId}\` (\`${fname}\`, patch \`${patchFp}\`)`,
            reasonEn: `CG-ALGO-01: Invariant-locked core algorithm \`${impact.algoId}\` (\`${fname}\`) modified without accompanying automated test coverage in this PR.`,
            reasonFa: `تغییر الگوریتم هسته قفل‌ناورد \`${impact.algoId}\` (\`${fname}\`) بدون افزودن یا به‌روزرسانی تست خودکار در این PR (قاعده \`CG-ALGO-01\`).`,
            remediationEn: `Add or update an automated test file validating \`${impact.algoId}\` invariants before merge; post-merge sync will automatically refresh \`core-algorithms\`.`,
            remediationFa: `یک فایل تست خودکار برای تایید ناوردهای الگوریتم \`${impact.algoId}\` به PR اضافه کنید؛ پس از ادغام رجیستری \`core-algorithms\` خودکار همگام می‌شود.`,
          });
        } else {
          advisoryReasonsEn.push(
            `CG-ALGO-01 Algorithm Impact Notice: \`${impact.algoId}\` (\`${fname}\`, patch \`${patchFp}\`) queued for automatic post-merge \`core-algorithms\` sync.`
          );
          advisoryReasonsFa.push(
            `اعلان اثر الگوریتمی \`CG-ALGO-01\`: الگوریتم \`${impact.algoId}\` (\`${fname}\`) پس از ادغام به‌صورت خودکار با \`core-algorithms\` همگام‌سازی می‌شود.`
          );
        }
      }
    } else if (fstatus === "added" && RUNTIME_CODE_RE.test(fname) && ALGO_PATH_HINT_RE.test(fname)) {
      const impact = {
        algoId: "NEW-CANDIDATE",
        category: "pending-classification",
        filePath: fname,
        invariantLocked: false,
        status: fstatus,
        patchFingerprint: patchFp,
        hasTestCoverageInPr: touchedTestFiles.length > 0,
      };
      impacts.push(impact);
      advisoryReasonsEn.push(
        `CG-ALGO-01 Algorithm Impact Notice: new candidate algorithm \`${fname}\` (\`${patchFp}\`) queued for post-merge \`core-algorithms\` registration.`
      );
      advisoryReasonsFa.push(
        `اعلان اثر الگوریتمی \`CG-ALGO-01\`: ماژول الگوریتمی جدید \`${fname}\` برای ثبت خودکار پس از ادغام در \`core-algorithms\` نشانه‌گذاری شد.`
      );
    }
  }

  return { impacts, vetoFindings, advisoryReasonsEn, advisoryReasonsFa };
}

export function formatAlgorithmImpactNoticeMarkdown(impacts = []) {
  if (!Array.isArray(impacts) || impacts.length === 0) return [];
  return [
    "",
    "#### 🧬 اعلان اثر الگوریتمی / Algorithm Impact Notice (`CG-ALGO-01` · `core-algorithms`)",
    "| Algo ID | File | Locked | Patch Fingerprint | Tests in PR |",
    "| :--- | :--- | :---: | :---: | :---: |",
    ...impacts.map(
      (i) =>
        `| \`${i.algoId}\` | \`${i.filePath}\` | \`${i.invariantLocked ? "YES" : "NO"}\` | \`${i.patchFingerprint}\` | \`${i.hasTestCoverageInPr ? "YES" : "NO"}\` |`
    ),
  ];
}

export async function dispatchPostMergeAlgorithmSync(
  env,
  helpers,
  { org = "WORLD-OF-METARANG", repoName = "", prNumber = 0, mergeSha = "", changedFiles = [], algorithmRegistry = null } = {}
) {
  if (!repoName || repoName === "core-algorithms" || !Array.isArray(changedFiles) || changedFiles.length === 0) {
    return { dispatched: false, reason: "not_applicable", impactedFiles: [] };
  }
  const reg = algorithmRegistry || (await fetchAlgorithmRegistryCached(env, helpers, org));
  const registeredPaths = new Set(
    (Array.isArray(reg?.algorithms) ? reg.algorithms : [])
      .filter((a) => String(a?.source_repo || "").toLowerCase() === String(repoName).toLowerCase())
      .map((a) => String(a.file_path || ""))
  );

  const impacted = changedFiles
    .map((f) => (typeof f === "string" ? f : String(f?.filename || "")))
    .filter(
      (fn) =>
        fn &&
        !fn.endsWith(".md") &&
        !TEST_FILE_RE.test(fn) &&
        (registeredPaths.has(fn) || (RUNTIME_CODE_RE.test(fn) && ALGO_PATH_HINT_RE.test(fn)))
    );

  if (impacted.length === 0) {
    return { dispatched: false, reason: "no_algorithm_files_changed", impactedFiles: [] };
  }

  await helpers.ghFetch(env, `/repos/${org}/core-algorithms/dispatches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      event_type: "algorithm-registry-sync",
      client_payload: {
        repository: repoName,
        pr_number: prNumber,
        sha: mergeSha || "main",
        ref: "main",
        changed_files: impacted,
        changed_files_csv: impacted.join(","),
      },
    }),
  });
  return { dispatched: true, eventType: "algorithm-registry-sync", impactedFiles: impacted };
}

export async function dispatchConstitutionRefreshIfNeeded(
  env,
  helpers,
  { org = "WORLD-OF-METARANG", repoName = "", changedFiles = [] } = {}
) {
  const govFiles = (Array.isArray(changedFiles) ? changedFiles : [])
    .map((f) => (typeof f === "string" ? f : String(f?.filename || "")))
    .filter(
      (fn) =>
        fn === "constitution/governance-constitution.json" ||
        fn === "worker/src/arbitration-council.js" ||
        fn === "worker/src/algorithm-drift-monitor.js" ||
        fn === "scripts/arbitration_quorum_gate.py"
    );
  if (!govFiles.length || !["task-hub", "ci-actions", "executive-specs"].includes(repoName)) {
    return { dispatched: false, reason: "no_governance_rule_files_changed" };
  }
  await helpers.ghFetch(env, `/repos/${org}/executive-specs/dispatches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      event_type: "constitution-refresh",
      client_payload: { repository: repoName, changed_files: govFiles },
    }),
  });
  return { dispatched: true, eventType: "constitution-refresh", changedFiles: govFiles };
}
