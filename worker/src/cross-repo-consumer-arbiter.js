/**
 * WORLD-OF-METARANG Cross-Repository Consumer-Impact Arbiter & Lockstep Parallel Merge Gate
 * Task-UID: MR-STAGE1-CROSSREPO-ARBITER-TH04-AND-DOSSIER-LINKS
 *
 * Inspects upstream provider PR diffs for breaking public contract changes
 * (REST routes/methods, Go/TS DTO JSON fields, Auth/CORS/CSP headers, gRPC .proto,
 * OpenAPI specs, Solidity ABIs, exported SDK symbols, i18n keys) and spawns virtual
 * downstream consumer arbiters (`arbiter:consumer:<repo>`):
 *   - On breaking change without backward-compatible adapter or green companion PR:
 *       1. Casts `VETO` (`CONS-01`) for each affected consumer repository.
 *       2. Idempotently registers linked `task-hub` coordination issue + target
 *          consumer-repo sub-issue (`[MR-SYNC-<UPSTREAM>-TO-<CONSUMER>-PR<N>]`)
 *          sharing `Lockstep-Group-UID: LOCKSTEP-<UPSTREAM>-PR<N>`.
 *   - Once all companion PRs under `Lockstep-Group-UID` exist and pass CI +
 *     `cross-repo-contract-health`, upgrades every consumer arbiter to
 *     `APPROVE (LOCKSTEP_READY)` enabling zero-breakage coordinated parallel merge.
 */

export const DEFAULT_CONSUMER_GRAPH = Object.freeze({
  "core-microservices": [
    "web-nextjs",
    "app-reactjs",
    "admin-panel",
    "world-3d-client",
    "world-3d-server",
    "shop-3d-web",
    "faqhub-web",
    "map-web",
  ],
  "sso-core": [
    "sso-web",
    "web-nextjs",
    "app-reactjs",
    "admin-panel",
    "shop-3d-web",
    "faqhub-web",
    "map-web",
    "ai-mcp-server",
  ],
  "shop-3d-api": ["shop-3d-web", "world-3d-client", "admin-panel"],
  "faqhub-api": ["faqhub-web", "web-nextjs"],
  "map-api": ["map-web", "world-3d-client"],
  "shared-contracts": [
    "shared-sdk",
    "core-microservices",
    "sso-core",
    "web-nextjs",
    "app-reactjs",
    "world-3d-client",
    "ai-mcp-server",
  ],
  "shared-sdk": [
    "web-nextjs",
    "app-reactjs",
    "sso-web",
    "shop-3d-web",
    "faqhub-web",
    "map-web",
    "admin-panel",
  ],
  "blockchain-abi": [
    "shared-contracts",
    "shared-sdk",
    "web-nextjs",
    "app-reactjs",
    "world-3d-client",
  ],
  "i18n-engine": [
    "shared-contracts",
    "shared-sdk",
    "web-nextjs",
    "app-reactjs",
    "sso-web",
    "shop-3d-web",
    "faqhub-web",
    "admin-panel",
    "ui-ux",
  ],
});

const CLIENT_CONSUMER_REPOS = new Set([
  "web-nextjs",
  "app-reactjs",
  "shop-3d-web",
  "faqhub-web",
  "sso-web",
  "map-web",
  "admin-panel",
  "world-3d-client",
  "world-3d-server",
  "shared-sdk",
  "shared-contracts",
  "core-microservices",
  "sso-core",
  "ai-mcp-server",
  "ui-ux",
]);

const CONSUMER_PRIORITY_ORDER = [
  "web-nextjs",
  "app-reactjs",
  "world-3d-client",
  "sso-web",
  "shop-3d-web",
  "faqhub-web",
  "map-web",
  "admin-panel",
  "shared-sdk",
];

const ROUTE_PATTERNS = [
  /\.(GET|POST|PUT|PATCH|DELETE|Handle|HandleFunc)\s*\(\s*["'](\/[^"']*)["']/i,
  /Route::(get|post|put|patch|delete|any)\s*\(\s*['"](\/[^'"]*)['"]/i,
  /^\s*(\/[a-zA-Z0-9_./{}-]+)\s*:\s*$/,
];

const GO_JSON_TAG_RE = /json:"([a-zA-Z0-9_-]+)(?:,[^"]*)?"/g;
const TS_EXPORT_RE = /^\s*export\s+(?:async\s+)?(?:function|const|class|interface|type|enum)\s+([A-Za-z0-9_]+)/;
const TS_PROP_RE = /^\s*(?:readonly\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\??\s*:\s*[^=;]+;?/;
const PROTO_RPC_RE = /^\s*rpc\s+([A-Za-z0-9_]+)\s*\(/;
const PROTO_FIELD_RE = /^\s*(?:repeated\s+|optional\s+)?[A-Za-z0-9_.]+\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(\d+)\s*;/;
const SOL_ABI_NAME_RE = /"name"\s*:\s*"([A-Za-z0-9_]+)"/g;
const AUTH_CORS_CSP_RE =
  /(?:Access-Control-Allow-Origin|Access-Control-Allow-Credentials|Set-Cookie|SameSite|Content-Security-Policy|X-MetaRang-|Authorization|connect-src|form-action|frame-src)/i;
const CONTRACT_SURFACE_FILE_RE =
  /(?:^|\/)(?:routes?|router|handlers?|controllers?|openapi|proto|abis?|contracts?|dto|schemas?|src\/contracts|src\/sso|src\/web3|src\/i18n|lang|middleware\/(?:auth|cors)|cors|next\.config)(?:\/|\.[a-z0-9]+$)|\.(?:proto|sol)$/i;
const TEST_OR_DOC_FILE_RE =
  /(?:^|\/)(?:tests?|__tests__|docs?)\/|\.md$|(?:[._-](?:test|spec)\.)|(?:_test\.go$)/i;
const LOCKSTEP_GROUP_RE = /\bLOCKSTEP-[A-Z0-9_-]+-PR\d+\b/i;

function normRepo(slug = "") {
  return String(slug || "").replace(/^WORLD-OF-METARANG\//i, "").trim();
}

function upperToken(slug = "") {
  return normRepo(slug).toUpperCase().replace(/[^A-Z0-9]+/g, "") || "REPO";
}

export function buildLockstepGroupUid(upstreamRepo, prNumber) {
  return `LOCKSTEP-${upperToken(upstreamRepo)}-PR${Number(prNumber) || 0}`;
}

export function buildSyncTaskUid(upstreamRepo, consumerRepo, prNumber) {
  return `MR-SYNC-${upperToken(upstreamRepo)}-TO-${upperToken(consumerRepo)}-PR${Number(prNumber) || 0}`;
}

export function mergeTopologyEdgesIntoGraph(edgesDoc = null, baseGraph = DEFAULT_CONSUMER_GRAPH) {
  const merged = {};
  for (const [provider, consumers] of Object.entries(baseGraph || DEFAULT_CONSUMER_GRAPH)) {
    merged[provider] = new Set(consumers);
  }
  const edges = Array.isArray(edgesDoc?.edges) ? edgesDoc.edges : [];
  for (const edge of edges) {
    const src = normRepo(edge?.source);
    const tgt = normRepo(edge?.target);
    const rel = String(edge?.relation_type || "").toLowerCase();
    if (!src || !tgt || src === tgt) continue;
    if (["consumes_api", "consumes_contract", "depends_on_sdk", "embeds_or_integrates"].includes(rel)) {
      if (merged[tgt] && CLIENT_CONSUMER_REPOS.has(src)) {
        merged[tgt].add(src);
      }
    }
  }
  const out = {};
  for (const [k, s] of Object.entries(merged)) {
    out[k] = [...s].sort();
  }
  return out;
}

function splitPatchLines(patch = "") {
  const added = [];
  const removed = [];
  for (const line of String(patch || "").split(/\r?\n/)) {
    if (line.startsWith("+") && !line.startsWith("+++")) {
      added.push(line.slice(1));
    } else if (line.startsWith("-") && !line.startsWith("---")) {
      removed.push(line.slice(1));
    }
  }
  return { added, removed };
}

function extractRoutes(lines = []) {
  const found = new Set();
  for (const ln of lines) {
    for (const pat of ROUTE_PATTERNS) {
      const m = ln.match(pat);
      if (m) {
        if (m[2]) {
          found.add(`${m[1].toUpperCase()} ${m[2]}`);
        } else if (m[1]) {
          found.add(m[1]);
        }
      }
    }
  }
  return found;
}

export function detectBreakingContractChanges(repo, files = [], prTitle = "", prBody = "") {
  const cleanRepo = normRepo(repo);
  const breakingChanges = [];
  const touchedSurfaceFiles = [];

  for (const f of Array.isArray(files) ? files : []) {
    const fname = String(f?.filename || "");
    const status = String(f?.status || "");
    const patch = String(f?.patch || "");
    if (!fname || TEST_OR_DOC_FILE_RE.test(fname)) continue;

    const isSurface =
      CONTRACT_SURFACE_FILE_RE.test(fname) ||
      fname.endsWith(".proto") ||
      fname.endsWith(".openapi.yaml") ||
      fname.endsWith(".openapi.json");
    if (!isSurface) continue;

    touchedSurfaceFiles.push(fname);
    const { added, removed } = splitPatchLines(patch);
    const addedBlob = added.join("\n");
    const removedBlob = removed.join("\n");

    // 1. Removed public contract/route file
    if (
      status === "removed" &&
      (/\.(?:proto)$|route\.(?:ts|js)$/i.test(fname) ||
        /(?:^|\/)(?:abis|contracts|openapi|routes|handlers|controllers)\//i.test(fname))
    ) {
      breakingChanges.push({
        kind: "CONTRACT_FILE_REMOVED",
        file: fname,
        symbol: fname,
        detailEn: `Removed public contract/API surface file \`${fname}\` without compatibility shim.`,
        detailFa: `فایل سطح قرارداد/API عمومی \`${fname}\` بدون لایه سازگاری حذف شده است.`,
      });
      continue;
    }

    // 2. REST/HTTP route removal or rename without alias
    const remRoutes = extractRoutes(removed);
    const addRoutes = extractRoutes(added);
    for (const rt of [...remRoutes].sort()) {
      if (addRoutes.has(rt)) continue;
      const pathOnly = rt.includes(" ") ? rt.split(" ").slice(1).join(" ") : rt;
      if (addedBlob.includes(pathOnly)) continue;
      breakingChanges.push({
        kind: "HTTP_ROUTE_BREAKING",
        file: fname,
        symbol: rt,
        detailEn: `Removed or renamed HTTP route \`${rt}\` in \`${fname}\` without backward-compatible alias.`,
        detailFa: `مسیر HTTP \`${rt}\` در فایل \`${fname}\` بدون حفظ مسیر سازگار (Alias/Redirect) حذف یا تغییر نام داده شده است.`,
      });
    }

    // 3. Go struct JSON DTO field removal/rename
    if (fname.endsWith(".go")) {
      const remTags = new Set([...removedBlob.matchAll(GO_JSON_TAG_RE)].map((m) => m[1]));
      const addTags = new Set([...addedBlob.matchAll(GO_JSON_TAG_RE)].map((m) => m[1]));
      for (const tag of [...remTags].sort()) {
        if (tag === "-" || addTags.has(tag)) continue;
        breakingChanges.push({
          kind: "DTO_FIELD_BREAKING",
          file: fname,
          symbol: `json:${tag}`,
          detailEn: `Removed or renamed Go JSON DTO field \`${tag}\` in \`${fname}\`.`,
          detailFa: `فیلد خروجی JSON به نام \`${tag}\` در \`${fname}\` حذف یا تغییر نام یافته است.`,
        });
      }
    }

    // 4. TypeScript / SDK export or DTO property removal
    if (
      /\.(?:ts|tsx|mjs|js)$/i.test(fname) &&
      /(?:^|\/)(?:src\/contracts|src\/sso|src\/web3|src\/i18n|dto|types|api|sdk)/i.test(fname)
    ) {
      const remExp = new Set(removed.map((ln) => ln.match(TS_EXPORT_RE)?.[1]).filter(Boolean));
      const addExp = new Set(added.map((ln) => ln.match(TS_EXPORT_RE)?.[1]).filter(Boolean));
      for (const sym of [...remExp].sort()) {
        if (addExp.has(sym)) continue;
        breakingChanges.push({
          kind: "SDK_EXPORT_BREAKING",
          file: fname,
          symbol: sym,
          detailEn: `Removed or renamed exported SDK/contract symbol \`${sym}\` in \`${fname}\`.`,
          detailFa: `نماد عمومی صادرشده \`${sym}\` در \`${fname}\` حذف یا تغییر نام یافته است.`,
        });
      }
      const skipKw = new Set(["return", "const", "let", "var", "if", "for", "switch", "case"]);
      const remProps = new Set(removed.map((ln) => ln.match(TS_PROP_RE)?.[1]).filter((p) => p && !skipKw.has(p)));
      const addProps = new Set(added.map((ln) => ln.match(TS_PROP_RE)?.[1]).filter(Boolean));
      for (const prop of [...remProps].sort()) {
        if (addProps.has(prop)) continue;
        if (new RegExp(`\\b${prop}\\??\\s*:`).test(addedBlob)) continue;
        breakingChanges.push({
          kind: "DTO_PROP_BREAKING",
          file: fname,
          symbol: prop,
          detailEn: `Removed or renamed TypeScript contract property \`${prop}\` in \`${fname}\`.`,
          detailFa: `فیلد قراردادی TypeScript به نام \`${prop}\` در \`${fname}\` حذف یا تغییر نام یافته است.`,
        });
      }
    }

    // 5. gRPC .proto RPC / field number breaking change
    if (fname.endsWith(".proto")) {
      const remRpcs = new Set(removed.map((ln) => ln.match(PROTO_RPC_RE)?.[1]).filter(Boolean));
      const addRpcs = new Set(added.map((ln) => ln.match(PROTO_RPC_RE)?.[1]).filter(Boolean));
      for (const rpcName of [...remRpcs].sort()) {
        if (addRpcs.has(rpcName)) continue;
        breakingChanges.push({
          kind: "PROTO_RPC_BREAKING",
          file: fname,
          symbol: `rpc ${rpcName}`,
          detailEn: `Removed or renamed gRPC method \`${rpcName}\` in \`${fname}\`.`,
          detailFa: `متد gRPC به نام \`${rpcName}\` در \`${fname}\` حذف یا تغییر نام یافته است.`,
        });
      }
      const remFields = new Set(
        removed
          .map((ln) => ln.match(PROTO_FIELD_RE))
          .filter(Boolean)
          .map((m) => `${m[1]}=${m[2]}`)
      );
      const addFields = new Set(
        added
          .map((ln) => ln.match(PROTO_FIELD_RE))
          .filter(Boolean)
          .map((m) => `${m[1]}=${m[2]}`)
      );
      for (const fld of [...remFields].sort()) {
        if (addFields.has(fld)) continue;
        breakingChanges.push({
          kind: "PROTO_FIELD_BREAKING",
          file: fname,
          symbol: fld,
          detailEn: `Changed or removed protobuf field \`${fld}\` in \`${fname}\`.`,
          detailFa: `فیلد پروتوباف \`${fld}\` در \`${fname}\` حذف یا تغییر شماره داده است.`,
        });
      }
    }

    // 6. Solidity ABI function/event removal
    if (fname.endsWith(".json") && fname.toLowerCase().includes("abi")) {
      const remAbi = new Set([...removedBlob.matchAll(SOL_ABI_NAME_RE)].map((m) => m[1]));
      const addAbi = new Set([...addedBlob.matchAll(SOL_ABI_NAME_RE)].map((m) => m[1]));
      for (const sym of [...remAbi].sort()) {
        if (addAbi.has(sym)) continue;
        breakingChanges.push({
          kind: "ABI_SYMBOL_BREAKING",
          file: fname,
          symbol: sym,
          detailEn: `Removed ABI symbol \`${sym}\` in \`${fname}\`.`,
          detailFa: `نماد ABI به نام \`${sym}\` در \`${fname}\` حذف شده است.`,
        });
      }
    }

    // 7. Auth / CORS / Cookie / CSP tightening
    if (removed.some((ln) => AUTH_CORS_CSP_RE.test(ln))) {
      const removedAuth = removed.some((ln) =>
        /Access-Control-Allow-Origin|Set-Cookie|X-MetaRang-|Authorization/i.test(ln)
      );
      const addedAuth = added.some((ln) =>
        /Access-Control-Allow-Origin|Set-Cookie|X-MetaRang-|Authorization/i.test(ln)
      );
      if (removedAuth && !addedAuth) {
        breakingChanges.push({
          kind: "AUTH_CORS_BREAKING",
          file: fname,
          symbol: "Auth/CORS",
          detailEn: `Removed Auth/CORS header handling in \`${fname}\` without backward-compatible fallback.`,
          detailFa: `پیکربندی هدر Auth/CORS در \`${fname}\` بدون جایگزین سازگار حذف شده است.`,
        });
      }
    }
  }

  const hasBackwardCompatAdapter =
    /backward[- ]?compat|compat[- ]?adapter|deprecated alias|non-breaking adapter/i.test(
      `${prTitle}\n${prBody}`
    );

  return {
    repo: cleanRepo,
    contractSurfaceTouched: touchedSurfaceFiles.length > 0,
    touchedSurfaceFiles: [...new Set(touchedSurfaceFiles)].sort(),
    breakingChanges,
    hasBreakingChanges: breakingChanges.length > 0,
    hasBackwardCompatAdapter,
  };
}

export function evaluateCrossRepoConsumerArbiters(context = {}) {
  const repo = normRepo(context.repo || "");
  const prNumber = Number(context.prNumber || context.pr_number || 0);
  const prTitle = String(context.prTitle || context.pr_title || "");
  const prBody = String(context.prBody || context.pr_body || "");
  const files = Array.isArray(context.files) ? context.files : [];
  const companionPrs =
    context.companionPrs && typeof context.companionPrs === "object"
      ? context.companionPrs
      : context.companion_prs && typeof context.companion_prs === "object"
        ? context.companion_prs
        : {};
  const graph = context.consumerGraph || mergeTopologyEdgesIntoGraph(context.topologyEdgesDoc);

  let impactedConsumers = Array.isArray(context.impactedConsumers) && context.impactedConsumers.length
    ? context.impactedConsumers.map(normRepo).filter(Boolean)
    : Array.isArray(graph[repo])
      ? [...graph[repo]]
      : [];

  const analysis = detectBreakingContractChanges(repo, files, prTitle, prBody);
  const explicitLockstep = `${prTitle}\n${prBody}`.match(LOCKSTEP_GROUP_RE);
  const lockstepGroupUid = explicitLockstep
    ? explicitLockstep[0].toUpperCase()
    : buildLockstepGroupUid(repo, prNumber);

  if (!impactedConsumers.length || !analysis.contractSurfaceTouched) {
    return {
      repo,
      lockstepGroupUid,
      lockstepStatus: "NOT_APPLICABLE",
      analysis,
      votes: [],
      requiredSyncIssues: [],
    };
  }

  const orderedConsumers = [...new Set(impactedConsumers)].sort((a, b) => {
    const ia = CONSUMER_PRIORITY_ORDER.indexOf(a);
    const ib = CONSUMER_PRIORITY_ORDER.indexOf(b);
    const ra = ia === -1 ? 99 : ia;
    const rb = ib === -1 ? 99 : ib;
    return ra !== rb ? ra - rb : a.localeCompare(b);
  });

  const votes = [];
  const requiredSyncIssues = [];

  if (analysis.hasBreakingChanges && !analysis.hasBackwardCompatAdapter) {
    let allGreen = true;
    const deltasSummary = analysis.breakingChanges
      .slice(0, 5)
      .map((bc) => `${bc.kind}:${bc.symbol} (${bc.file})`)
      .join("; ");

    for (const consumer of orderedConsumers) {
      const arbiterId = `arbiter:consumer:${consumer}`;
      const syncUid = buildSyncTaskUid(repo, consumer, prNumber);
      const comp = companionPrs[consumer] || {};
      const compPrNum = Number(comp.prNumber || comp.pr_number || 0);
      const compCiPassed = Boolean(comp.ciPassed ?? comp.ci_passed);
      const compContractPassed = Boolean(comp.contractHealthPassed ?? comp.contract_health_passed ?? true);
      const compGreen = compPrNum > 0 && compCiPassed && compContractPassed;

      if (compGreen) {
        votes.push({
          arbiter: arbiterId,
          consumerRepo: consumer,
          domain: `Downstream Consumer Compatibility (${consumer})`,
          domainFa: `سازگاری مخزن مصرف‌کننده (${consumer})`,
          vote: "APPROVE",
          ruleCodes: ["LOCKSTEP_READY"],
          evidence: `\`LOCKSTEP_READY\`: \`${lockstepGroupUid}\` · Companion \`${consumer}#${compPrNum}\` green`,
          reasons: [
            `Coordinated lockstep companion PR \`${consumer}#${compPrNum}\` is green and passes cross-repo-contract-health under \`${lockstepGroupUid}\`.`,
          ],
          reasonsFa: [
            `پول‌ریکوئست همگام \`${consumer}#${compPrNum}\` تحت گروه \`${lockstepGroupUid}\` سبز بوده و سازگاری قرارداد تأیید شد (آماده ادغام موازی).`,
          ],
          findings: [],
        });
      } else {
        allGreen = false;
        requiredSyncIssues.push({
          upstreamRepo: repo,
          upstreamPrNumber: prNumber,
          consumerRepo: consumer,
          syncTaskUid: syncUid,
          lockstepGroupUid,
          title: `[${syncUid}] همگام‌سازی اجباری قرارداد ${repo}#${prNumber} در مخزن مصرف‌کننده ${consumer} (${lockstepGroupUid}) | رزومه بین الملل متن باز`,
          breakingChanges: analysis.breakingChanges,
        });
        const finding = {
          ruleCode: "CONS-01",
          evidence: `\`${lockstepGroupUid}\` · ${deltasSummary}`,
          reasonEn: `Breaking API/Contract impact detected for downstream consumer \`${consumer}\` (${deltasSummary}) without a backward-compatible adapter or green companion PR under \`${lockstepGroupUid}\`.`,
          reasonFa: `تغییر ناسازگار API/قرارداد با ریسک شکست مخزن مصرف‌کننده \`${consumer}\` شناسایی شد (${deltasSummary}) و آداپتور سازگار یا PR همگام سبز با شناسه \`${lockstepGroupUid}\` وجود ندارد.`,
          remediationEn: `Either preserve a backward-compatible adapter/alias in \`${repo}\`, OR open and turn green the companion PR in \`WORLD-OF-METARANG/${consumer}\` referencing \`${syncUid}\` and \`Lockstep-Group-UID: ${lockstepGroupUid}\` to unlock \`LOCKSTEP_READY\` parallel merge.`,
          remediationFa: `یا آداپتور سازگار (Backward-Compatible) در \`${repo}\` اضافه کنید، یا PR همراه را در \`WORLD-OF-METARANG/${consumer}\` با ارجاع به \`${syncUid}\` و \`Lockstep-Group-UID: ${lockstepGroupUid}\` سبز کنید تا وضعیت \`LOCKSTEP_READY\` فعال شود.`,
        };
        votes.push({
          arbiter: arbiterId,
          consumerRepo: consumer,
          domain: `Downstream Consumer Compatibility (${consumer})`,
          domainFa: `سازگاری مخزن مصرف‌کننده (${consumer})`,
          vote: "VETO",
          ruleCodes: ["CONS-01"],
          evidence: `\`CONS-01\`: ${finding.evidence}`,
          reasons: [finding.reasonEn],
          reasonsFa: [finding.reasonFa],
          findings: [finding],
        });
      }
    }

    return {
      repo,
      lockstepGroupUid,
      lockstepStatus: allGreen ? "LOCKSTEP_READY" : "LOCKSTEP_BLOCKED",
      analysis,
      votes,
      requiredSyncIssues,
    };
  }

  for (const consumer of orderedConsumers.slice(0, 3)) {
    votes.push({
      arbiter: `arbiter:consumer:${consumer}`,
      consumerRepo: consumer,
      domain: `Downstream Consumer Compatibility (${consumer})`,
      domainFa: `سازگاری مخزن مصرف‌کننده (${consumer})`,
      vote: "APPROVE",
      ruleCodes: ["CONS-PASS"],
      evidence: `\`CONS-PASS\`: Additive/compatible contract update (${analysis.touchedSurfaceFiles.length} file(s))`,
      reasons: [
        `Contract surface update in \`${repo}\` is additive/backward-compatible for \`${consumer}\`.`,
      ],
      reasonsFa: [
        `تغییر سطح قرارداد در \`${repo}\` افزایشی/سازگار با مخزن مصرف‌کننده \`${consumer}\` است.`,
      ],
      findings: [],
    });
  }

  return {
    repo,
    lockstepGroupUid,
    lockstepStatus: "BACKWARD_COMPATIBLE",
    analysis,
    votes,
    requiredSyncIssues: [],
  };
}

/**
 * Inspect open PRs in affected downstream consumer repos to see if green companion PRs
 * already exist for `lockstepGroupUid` (`LOCKSTEP-<UPSTREAM>-PR<N>`).
 */
export async function fetchCompanionPrStatuses(env, helpers, { org, upstreamRepo, prNumber, consumers = [] }) {
  const lockstepGroupUid = buildLockstepGroupUid(upstreamRepo, prNumber);
  const statuses = {};
  if (!helpers?.ghFetch || !consumers.length) return statuses;

  for (const consumer of consumers) {
    const syncUid = buildSyncTaskUid(upstreamRepo, consumer, prNumber);
    try {
      const openPrs = await helpers.ghFetch(env, `/repos/${org}/${consumer}/pulls?state=open&per_page=20`);
      if (!Array.isArray(openPrs)) continue;
      const match = openPrs.find((p) => {
        const txt = `${p?.title || ""}\n${p?.body || ""}`.toUpperCase();
        return txt.includes(lockstepGroupUid.toUpperCase()) || txt.includes(syncUid.toUpperCase());
      });
      if (!match) continue;
      let ciPassed = false;
      let contractHealthPassed = true;
      if (match.head?.sha) {
        try {
          const cr = await helpers.ghFetch(
            env,
            `/repos/${org}/${consumer}/commits/${match.head.sha}/check-runs?per_page=100`
          );
          const runs = Array.isArray(cr?.check_runs) ? cr.check_runs : [];
          if (runs.length > 0) {
            const latestByName = new Map();
            for (const run of runs) {
              const prev = latestByName.get(run.name);
              if (!prev || Number(run.id || 0) > Number(prev.id || 0)) {
                latestByName.set(run.name, run);
              }
            }
            const latest = [...latestByName.values()];
            ciPassed = latest.every(
              (r) => r.status === "completed" && ["success", "neutral", "skipped"].includes(String(r.conclusion || ""))
            );
            const ch = latestByName.get("cross-repo-contract-health");
            if (ch) {
              contractHealthPassed = ch.status === "completed" && ch.conclusion === "success";
            }
          }
        } catch {
          ciPassed = false;
        }
      }
      statuses[consumer] = {
        prNumber: match.number,
        url: match.html_url || `https://github.com/${org}/${consumer}/pull/${match.number}`,
        headSha: match.head?.sha || "",
        ciPassed,
        contractHealthPassed,
        lockstepGroupUid,
      };
    } catch {
      // Ignore transient consumer lookup errors
    }
  }
  return statuses;
}

/**
 * Idempotently register linked `task-hub` coordination tracker & target consumer-repo sub-issue
 * for each breaking cross-repo delta (`[MR-SYNC-<UPSTREAM>-TO-<CONSUMER>-PR<N>]`).
 */
export async function ensureCompanionSyncIssues(env, helpers, requiredSyncIssues = [], options = {}) {
  const org = env?.GITHUB_ORG || "WORLD-OF-METARANG";
  const hubRepo = env?.HUB_REPO || "task-hub";
  const results = [];
  if (!helpers?.ghFetch || !Array.isArray(requiredSyncIssues) || !requiredSyncIssues.length) {
    return results;
  }

  let hubIssuesCache = Array.isArray(options.existingHubIssues) ? options.existingHubIssues : null;
  if (!hubIssuesCache) {
    try {
      const fetched = await helpers.ghFetch(env, `/repos/${org}/${hubRepo}/issues?state=open&per_page=100`);
      hubIssuesCache = Array.isArray(fetched) ? fetched : [];
    } catch {
      hubIssuesCache = [];
    }
  }

  for (const spec of requiredSyncIssues) {
    const syncUid = spec.syncTaskUid;
    const lockstepUid = spec.lockstepGroupUid;
    const consumer = spec.consumerRepo;
    const upstream = spec.upstreamRepo;
    const prNum = spec.upstreamPrNumber;

    // 1. Idempotency check in task-hub
    const existingHub = hubIssuesCache.find(
      (it) => !it?.pull_request && String(it?.title || "").toUpperCase().includes(`[${syncUid}]`)
    );
    if (existingHub) {
      results.push({
        syncTaskUid: syncUid,
        lockstepGroupUid: lockstepUid,
        consumerRepo: consumer,
        status: "ALREADY_REGISTERED",
        hubIssueNumber: existingHub.number,
        hubIssueUrl: existingHub.html_url || `https://github.com/${org}/${hubRepo}/issues/${existingHub.number}`,
      });
      continue;
    }

    const deltaBullets = (spec.breakingChanges || [])
      .map((bc) => `- \`${bc.kind}\` at \`${bc.file}\` (\`${bc.symbol}\`): ${bc.detailEn}`)
      .join("\n");

    const hubMeta = {
      task_uid: syncUid,
      lockstep_group_uid: lockstepUid,
      upstream_repo: upstream,
      upstream_pr: prNum,
      target_repo: consumer,
      fanout_mode: "SINGLE_REPO",
      tier: "L4-architect",
      template_version: "v2.3.0",
    };

    const hubBody = [
      `<!-- METARANG-HUB-META ${JSON.stringify(hubMeta)} -->`,
      "",
      `### 🔗 هماهنگی اجباری تغییر قرارداد میان‌مخزنی | Cross-Repo Lockstep Adaptation Tracker`,
      `- **Sync Task-UID:** \`${syncUid}\``,
      `- **Lockstep-Group-UID:** \`${lockstepUid}\``,
      `- **Upstream Breaking PR:** https://github.com/${org}/${upstream}/pull/${prNum}`,
      `- **Impacted Consumer Repository:** \`${org}/${consumer}\``,
      "",
      "### ⚠️ تغییرات ناسازگار شناسایی‌شده (Contract / API Delta)",
      deltaBullets || "- Breaking public contract delta detected.",
      "",
      "### ✅ معیارهای خروج از وتو (`LOCKSTEP_READY`)",
      `- [ ] Open companion PR in \`${org}/${consumer}\` adapting the consumer to the delta above.`,
      `- [ ] Include \`Task-UID: ${syncUid}\` and \`Lockstep-Group-UID: ${lockstepUid}\` in the companion PR body.`,
      `- [ ] Pass CI + \`cross-repo-contract-health\` so \`arbiter:consumer:${consumer}\` transitions to \`APPROVE (LOCKSTEP_READY)\`.`,
    ].join("\n");

    try {
      const createdHub = await helpers.ghFetch(env, `/repos/${org}/${hubRepo}/issues`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: spec.title,
          body: hubBody,
          labels: ["cross:multi-repo", "tier:L4-architect", `target:${consumer}`, "stage:dispatched"],
        }),
      });
      hubIssuesCache.push(createdHub);

      // Check existing sub-issue in consumer repo before creating
      let subIssue = null;
      try {
        const consumerIssues = await helpers.ghFetch(env, `/repos/${org}/${consumer}/issues?state=open&per_page=100`);
        if (Array.isArray(consumerIssues)) {
          subIssue = consumerIssues.find(
            (it) => !it?.pull_request && String(it?.title || "").toUpperCase().includes(`[${syncUid}]`)
          );
        }
      } catch {}

      if (!subIssue) {
        const subBody = [
          `<!-- METARANG-HUB-META ${JSON.stringify({ ...hubMeta, parent_hub_issue: createdHub.number })} -->`,
          "",
          `### 🔗 Parent Lockstep Tracker: ${createdHub.html_url || `https://github.com/${org}/${hubRepo}/issues/${createdHub.number}`}`,
          `- **Sync Task-UID:** \`${syncUid}\` · **Lockstep-Group-UID:** \`${lockstepUid}\``,
          `- **Upstream PR:** https://github.com/${org}/${upstream}/pull/${prNum}`,
          "",
          "### Required Adaptation Delta",
          deltaBullets || "- Adapt consumer code to upstream contract changes.",
        ].join("\n");

        subIssue = await helpers.ghFetch(env, `/repos/${org}/${consumer}/issues`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: spec.title,
            body: subBody,
            labels: ["tier:L4-architect", "stage:dispatched"],
          }),
        });
      }

      if (subIssue?.id && createdHub?.number) {
        await helpers
          .ghFetch(env, `/repos/${org}/${hubRepo}/issues/${createdHub.number}/sub_issues`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sub_issue_id: Number(subIssue.id) }),
          })
          .catch(() => {});
      }

      results.push({
        syncTaskUid: syncUid,
        lockstepGroupUid: lockstepUid,
        consumerRepo: consumer,
        status: "CREATED_AND_ATTACHED",
        hubIssueNumber: createdHub?.number || null,
        hubIssueUrl: createdHub?.html_url || "",
        subIssueNumber: subIssue?.number || null,
        subIssueUrl: subIssue?.html_url || "",
      });
    } catch (err) {
      results.push({
        syncTaskUid: syncUid,
        lockstepGroupUid: lockstepUid,
        consumerRepo: consumer,
        status: "FAILED",
        error: err?.message || String(err),
      });
    }
  }

  return results;
}
