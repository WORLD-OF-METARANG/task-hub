/**
 * WORLD-OF-METARANG Task Hub — Rich 11-Field XP Award Computation,
 * Constant-Time HMAC-SHA256 Signing & RPC-to-HTTP Fallback Dispatcher (`MR-XP-BALE-NOTIFY-01`).
 */

export const METARANG_USER_AGENT = "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)";

export const SCIENCE_BRANCH_LABELS = {
  "ui-ux-design-systems": {
    fa: "معماری رابط کاربری، تجربه کاربری و دیزاین سیستم",
    en: "UI/UX Architecture & Spatial Design Systems",
  },
  "frontend-engineering": {
    fa: "مهندسی فرانت‌اند مدرن، وب‌اپلیکیشن و رندرینگ وب",
    en: "Modern Frontend Engineering & Web Rendering",
  },
  "frontend-web3-engineering": {
    fa: "مهندسی فرانت‌اند و Web3 مرورگر",
    en: "Frontend & Browser Web3",
  },
  "shared-client-runtime-sdk": {
    fa: "کیت توسعه کلاینت، Web3 و لایه قرارداد مشترک (Shared SDK)",
    en: "Shared Client Runtime SDK & Web3 Contracts",
  },
  "contract-bridge-specs": {
    fa: "قراردادهای میان‌مخزنی، Protobuf و OpenAPI",
    en: "Cross-Repo Contracts, Protobuf & OpenAPI Specs",
  },
  "algorithmic-specifications": {
    fa: "الگوریتم‌های هسته، محاسبات توزیع‌شده و اقتصاد متارنگ",
    en: "Core Algorithms & Mathematical Specifications",
  },
  "executive-architecture-rfcs": {
    fa: "اسناد معماری کلان، منشور اجرایی و RFCهای سازمانی",
    en: "Executive Architecture Charters & RFC Specifications",
  },
  "automated-media-intelligence": {
    fa: "رسانه خودکار، دیسکاشن‌های دوزبانه و هوشمندی GEO/SEO",
    en: "Automated Media Intelligence & GEO/SEO Publishing",
  },
  "governance-org-profile": {
    fa: "پروفایل حاکمیتی سازمان و استانداردهای جهانی گیت‌هاب",
    en: "Organization Governance Profile & Global Standards",
  },
  "backend-distributed": {
    fa: "سیستم‌های توزیع‌شده، میکروسرویس و مهندسی بک‌اند",
    en: "Distributed Systems, Microservices & Backend Engineering",
  },
  "3d-spatial-unity": {
    fa: "موتور بازی‌سازی یونیتی ۶، دنیای سه‌بعدی و GIS",
    en: "3D Spatial Worlds, Unity 6 & Geospatial Systems",
  },
  "blockchain-cryptography": {
    fa: "بلاک‌چین، قراردادهای هوشمند، توکنومیکس و حاکمیت دائو",
    en: "Blockchain, Smart Contracts, Tokenomics & DAO Governance",
  },
  "ai-agents-mcp": {
    fa: "هوش مصنوعی، پروتکل MCP و عامل‌های نیمه‌هوشمند",
    en: "Artificial Intelligence, MCP & Autonomous Agents",
  },
  "ai-codebase-intelligence": {
    fa: "هوش مصنوعی و گراف دانش کدبیس",
    en: "AI & Codebase Intelligence",
  },
  "devops-cybersecurity": {
    fa: "امنیت سایبری، گیت خودکار CI/CD و زیرساخت ابری",
    en: "Cybersecurity, Automated CI/CD Gates & Cloud Infrastructure",
  },
  "devsecops-automation": {
    fa: "اتوماسیون DevSecOps، پایش زیرساخت و CI/CD",
    en: "DevSecOps Automation & Infrastructure Audit",
  },
  "governance-task-ledger": {
    fa: "حاکمیت تسک‌ها، دفترکل XP و رزومه بین‌المللی",
    en: "Task Governance, XP Ledger & International Resumes",
  },
  "notification-routing": {
    fa: "مسیریابی پیام‌رسان سازمانی و یکپارچه‌سازی اعلان‌ها",
    en: "Enterprise Notification Routing & Bale Integration",
  },
  "systems-governance": {
    fa: "معماری سیستم و حاکمیت دائو",
    en: "Systems Architecture & DAO",
  },
  "architecture-topology": {
    fa: "معماری کلان، توپولوژی و قراردادهای میان‌مخزنی",
    en: "Enterprise Architecture, Topology & Shared Contracts",
  },
};

export function constantTimeEqualSync(a, b) {
  const enc = new TextEncoder();
  const bufA = enc.encode(String(a || ""));
  const bufB = enc.encode(String(b || ""));
  if (bufA.length === 0 || bufB.length === 0) return false;
  if (bufA.length === bufB.length && typeof crypto?.subtle?.timingSafeEqual === "function") {
    return crypto.subtle.timingSafeEqual(bufA, bufB);
  }
  const maxLen = Math.max(bufA.length, bufB.length);
  let diff = bufA.length ^ bufB.length;
  for (let i = 0; i < maxLen; i++) {
    diff |= (bufA[i] || 0) ^ (bufB[i] || 0);
  }
  return diff === 0;
}

export async function signHmacSha256Hex(payload, secret) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(String(secret)),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const mac = await crypto.subtle.sign("HMAC", key, enc.encode(String(payload)));
  return [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function verifyHmacSha256(payload, signatureHeader, secret) {
  if (!secret || !signatureHeader || !String(signatureHeader).startsWith("sha256=")) return false;
  const sigHex = String(signatureHeader).slice(7).toLowerCase();
  if (!/^[0-9a-f]{64}$/.test(sigHex)) return false;
  const expectedHex = await signHmacSha256Hex(payload, secret);
  return constantTimeEqualSync(sigHex, expectedHex);
}

/**
 * Matches scripts/rebuild_ledgers.py::resolve_tier_badge & resolve_level_progress exactly:
 *   Remediation_Required: < 0
 *   L1_Pioneer: < 1,200
 *   L2_Senior: >= 1,200
 *   L3_Principal: >= 4,000
 *   L4_Grand_Architect: >= 10,000
 *   L5_Distinguished_Architect: >= 30,000
 *   L6_Principal_Fellow: >= 75,000
 *   L7_Sovereign_Multiverse_Architect: >= 150,000
 */
export function resolveDeveloperLevel(totalXp) {
  const rawXp = Number(totalXp) || 0;
  const xp = Math.max(0, rawXp);
  if (rawXp < 0) {
    return {
      developer_level: "⚠️ Remediation Required / نیازمند جبران",
      tier_slug: "Remediation_Required",
      prev_threshold: 0,
      next_threshold: 1200,
      next_level_label: "🛡️ Senior Builder / توسعه‌دهنده ارشد",
      xp_to_next_level: Math.round((1200 - rawXp) * 10) / 10,
      progress_ratio: 0,
    };
  }
  if (rawXp >= 150000) {
    return {
      developer_level: "🔱 Sovereign Multiverse Architect / معمار حاکم متاورس",
      tier_slug: "L7_Sovereign_Multiverse_Architect",
      prev_threshold: 150000,
      next_threshold: 150000,
      next_level_label: "Uncapped Apex Tier (Sovereign Multiverse Architect · 150,000+ XP)",
      xp_to_next_level: 0,
      progress_ratio: 1,
    };
  }
  if (rawXp >= 75000) {
    const ratio = (rawXp - 75000) / (150000 - 75000);
    return {
      developer_level: "👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم",
      tier_slug: "L6_Principal_Fellow",
      prev_threshold: 75000,
      next_threshold: 150000,
      next_level_label: "🔱 Sovereign Multiverse Architect / معمار حاکم متاورس",
      xp_to_next_level: Math.round((150000 - rawXp) * 10) / 10,
      progress_ratio: Math.min(1, Math.max(0, ratio)),
    };
  }
  if (rawXp >= 30000) {
    const ratio = (rawXp - 30000) / (75000 - 30000);
    return {
      developer_level: "🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها",
      tier_slug: "L5_Distinguished_Architect",
      prev_threshold: 30000,
      next_threshold: 75000,
      next_level_label: "👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم",
      xp_to_next_level: Math.round((75000 - rawXp) * 10) / 10,
      progress_ratio: Math.min(1, Math.max(0, ratio)),
    };
  }
  if (rawXp >= 10000) {
    const ratio = (rawXp - 10000) / (30000 - 10000);
    return {
      developer_level: "🏛️ Grand Architect / معمار ارشد",
      tier_slug: "L4_Grand_Architect",
      prev_threshold: 10000,
      next_threshold: 30000,
      next_level_label: "🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها",
      xp_to_next_level: Math.round((30000 - rawXp) * 10) / 10,
      progress_ratio: Math.min(1, Math.max(0, ratio)),
    };
  }
  if (rawXp >= 4000) {
    const ratio = (rawXp - 4000) / (10000 - 4000);
    return {
      developer_level: "⚡ Principal Engineer / مهندس راهبر",
      tier_slug: "L3_Principal",
      prev_threshold: 4000,
      next_threshold: 10000,
      next_level_label: "🏛️ Grand Architect / معمار ارشد",
      xp_to_next_level: Math.round((10000 - rawXp) * 10) / 10,
      progress_ratio: Math.min(1, Math.max(0, ratio)),
    };
  }
  if (rawXp >= 1200) {
    const ratio = (rawXp - 1200) / (4000 - 1200);
    return {
      developer_level: "🛡️ Senior Builder / توسعه‌دهنده ارشد",
      tier_slug: "L2_Senior",
      prev_threshold: 1200,
      next_threshold: 4000,
      next_level_label: "⚡ Principal Engineer / مهندس راهبر",
      xp_to_next_level: Math.round((4000 - rawXp) * 10) / 10,
      progress_ratio: Math.min(1, Math.max(0, ratio)),
    };
  }
  const ratio = xp / 1200;
  return {
    developer_level: "🚀 Open-Source Pioneer / پیشگام متن‌باز",
    tier_slug: "L1_Pioneer",
    prev_threshold: 0,
    next_threshold: 1200,
    next_level_label: "🛡️ Senior Builder / توسعه‌دهنده ارشد",
    xp_to_next_level: Math.round((1200 - rawXp) * 10) / 10,
    progress_ratio: Math.min(1, Math.max(0, ratio)),
  };
}

export function resolveScienceBranchMeta(branchId) {
  const key = String(branchId || "devops-cybersecurity").trim();
  const found = SCIENCE_BRANCH_LABELS[key];
  return found ? { id: key, fa: found.fa, en: found.en } : { id: key, fa: key, en: key };
}

export function resolveRepoScienceBranch(repoSlug, repoRegistry = null, fallbackBranch = "frontend-engineering") {
  const clean = String(repoSlug || "").replace(/^WORLD-OF-METARANG\//i, "").trim().toLowerCase();
  const repos = Array.isArray(repoRegistry?.repositories) ? repoRegistry.repositories : [];
  const entry = repos.find(
    (r) => String(r.name || r.repo_slug || r.repo || "").trim().toLowerCase() === clean
  );
  if (entry && entry.science_branch) return String(entry.science_branch).trim();
  if (fallbackBranch === null || fallbackBranch === undefined) return null;
  return String(fallbackBranch || "frontend-engineering").trim();
}

export function isValidCitizenId(citizenId) {
  const cid = String(citizenId || "").trim().toUpperCase();
  return /^HM-\d{4,10}$/.test(cid) && cid.toUpperCase() !== "HM-0000000";
}

export function buildResumeUrl(citizenId, orgName = "WORLD-OF-METARANG", hubRepo = "task-hub") {
  const cid = String(citizenId || "").trim().toUpperCase();
  if (isValidCitizenId(cid)) {
    return `https://github.com/${orgName}/${hubRepo}/blob/main/contributors/profiles/${cid}.md`;
  }
  return `https://github.com/${orgName}/${hubRepo}#readme`;
}

/**
 * Effort-Preserving Multi-Repo Equity Formula (SEC-TH-04 hardened):
 * Excludes sentinel tokens including BOTH "all-39-repos" and "all-40-repos".
 */
const ALL_REPOS_SENTINEL_RE = /^all[-_]\d+[-_]repos$/i;

export function computeMultiRepoBaseScore({ taskBaseScore, matchedTask = null }) {
  const numericBase = Number(taskBaseScore || 250);
  const repoSet = new Set();
  for (const u of Array.isArray(matchedTask?.mirrored_issues) ? matchedTask.mirrored_issues : []) {
    const m = String(u).match(/github\.com\/[^/]+\/([^/]+)\/issues/i);
    if (m && m[1]) repoSet.add(m[1].toLowerCase());
  }
  const ignoredSentinels = new Set(["", "none", "n/a", "-"]);
  for (const raw of [matchedTask?.target_repo || "", ...String(matchedTask?.shared_repos || "").split(/[,;]+/)]) {
    const slug = String(raw).trim().replace(/^`|`$/g, "").split("/").pop().toLowerCase();
    if (slug && !ignoredSentinels.has(slug) && !ALL_REPOS_SENTINEL_RE.test(slug)) repoSet.add(slug);
  }
  const mirroredRepos = [...repoSet];
  const repoCount = matchedTask?.fanout_mode === "SPLIT_PER_REPO" && mirroredRepos.length > 1 ? mirroredRepos.length : 1;
  const multiRepoGamma = repoCount > 1 ? Math.min(2.0, 1.0 + 0.25 * (repoCount - 1)) : 1.0;
  const baseScore = Math.round(((numericBase * multiRepoGamma) / repoCount) * 10) / 10;
  return {
    repoCount,
    multiRepoGamma: Math.round(multiRepoGamma * 100) / 100,
    baseScore,
    mirroredRepos,
  };
}

/**
 * Option A — Task-UID Capped Multi-Repo XP Formula (`MR-PATH1-STEP4B`):
 * Total cumulative XP for a single Task-UID across N delivered repos:
 *   TotalTaskXP = BaseScore * avg(Q_exec) * gamma_SLA * min(2.0, 1.0 + 0.05 * (N - 1))
 * Returns both the capped total and the incremental delta XP for the N-th delivery
 * so subsequent sub-PR merges never multiply full BaseScore N times.
 */
export function computeOptionACappedMultiRepoXp({
  baseScore,
  existingCompletions = [],
  newQExec = 1.0,
  gammaSla = 1.0,
}) {
  const existing = Array.isArray(existingCompletions) ? existingCompletions : [];
  const canonicalBase = Number(baseScore || 250);
  const n = existing.length + 1;
  const qSum = existing.reduce((acc, c) => acc + Number(c?.q_exec || 1.0), 0) + Number(newQExec || 1.0);
  const avgQExec = qSum / n;
  const safeGammaSla = Number(gammaSla || 1.0) > 0 ? Number(gammaSla || 1.0) : 1.0;
  const multiRepoMultiplier = Math.min(2.0, 1.0 + 0.05 * (n - 1));
  const totalTaskXp = Math.round(canonicalBase * avgQExec * safeGammaSla * multiRepoMultiplier * 10) / 10;
  const previousTotalXp = Math.round(
    existing.reduce((acc, c) => acc + Number(c?.final_score || 0), 0) * 10
  ) / 10;
  const incrementalXp = Math.max(0, Math.round((totalTaskXp - previousTotalXp) * 10) / 10);
  return {
    deliveredCount: n,
    avgQExec: Math.round(avgQExec * 1000) / 1000,
    gammaSla: Math.round(safeGammaSla * 100) / 100,
    multiRepoMultiplier: Math.round(multiRepoMultiplier * 10000) / 10000,
    totalTaskXp,
    previousTotalXp,
    incrementalXp,
  };
}

export function computeContributorStats(
  completions = [],
  citizenId,
  scienceBranch = "devops-cybersecurity",
  options = {}
) {
  const targetCid = String(citizenId || "").trim().toUpperCase();
  const targetLogin = String(options?.githubLogin || "").replace(/^@/, "").trim().toLowerCase();
  const contributorsXpDoc = options?.contributorsXpDoc || null;
  const awardedDeltaXp = Number(options?.awardedDeltaXp || 0);
  const byCitizen = new Map();

  for (const c of Array.isArray(completions) ? completions : []) {
    const cid = String(c.citizen_id || "").trim().toUpperCase();
    if (!cid) continue;
    if (!byCitizen.has(cid)) {
      byCitizen.set(cid, { citizen_id: cid, total_xp: 0, count: 0, uniqueTaskUids: new Set(), branches: new Map(), qSum: 0, qCount: 0 });
    }
    const st = byCitizen.get(cid);
    const score = Number(c.final_score || 0);
    st.total_xp += score;
    st.count += 1;
    if (Number.isFinite(Number(c.q_exec))) {
      st.qSum += Number(c.q_exec);
      st.qCount += 1;
    }
    const uid = String(c.task_uid || "").trim().toUpperCase();
    if (uid) st.uniqueTaskUids.add(uid);
    const br = String(c.science_branch || "backend-distributed").trim();
    st.branches.set(br, (st.branches.get(br) || 0) + score);
  }

  // Unified all-contributor Net XP resolution from ledger/contributors-xp.json when available
  const unifiedRows = Array.isArray(contributorsXpDoc?.contributors) ? contributorsXpDoc.contributors : [];
  if (unifiedRows.length > 0) {
    const targetBranch = String(scienceBranch || "").trim();
    const liveBranchXp = Math.round(((byCitizen.get(targetCid)?.branches?.get(targetBranch)) || 0) * 10) / 10;

    let matchedTarget = false;
    const roster = unifiedRows.map((entry) => {
      const entryCid = String(entry.citizen_id || "").trim().toUpperCase();
      const entryProfile = String(entry.profile_id || "").trim().toUpperCase();
      const entryLogin = String(entry.github_login || "").replace(/^@/, "").trim().toLowerCase();
      const isTarget =
        (targetCid && isValidCitizenId(targetCid) && (entryCid === targetCid || entryProfile === targetCid)) ||
        (targetLogin && entryLogin && entryLogin === targetLogin);

      const baseNetXp = Number(entry.net_total_xp ?? entry.total_xp ?? 0);
      const baseLiveXp = Number(entry.live_xp ?? 0);
      const liveFromCompletions = isTarget && byCitizen.has(targetCid) ? byCitizen.get(targetCid).total_xp : null;
      const uniqueLiveFromCompletions = isTarget && byCitizen.has(targetCid) ? byCitizen.get(targetCid).uniqueTaskUids.size : null;
      const totalPrsFromCompletions = isTarget && byCitizen.has(targetCid) ? byCitizen.get(targetCid).count : 0;
      let deltaXp = 0;
      let deltaTasks = 0;
      let deltaPrs = 0;
      if (isTarget) {
        matchedTarget = true;
        if (liveFromCompletions !== null && liveFromCompletions > baseLiveXp + 0.01) {
          deltaXp = liveFromCompletions - baseLiveXp;
          const storedLiveTasks = Number(entry.live_tasks_count ?? 0);
          deltaTasks = Math.max(0, (uniqueLiveFromCompletions || 0) - storedLiveTasks);
          const storedLivePrs = Number(entry.live_prs_count ?? entry.live_deliveries_count ?? storedLiveTasks);
          deltaPrs = Math.max(0, totalPrsFromCompletions - storedLivePrs);
        } else if (awardedDeltaXp > 0) {
          deltaXp = awardedDeltaXp;
          const storedLiveTasks = Number(entry.live_tasks_count ?? 0);
          deltaTasks = uniqueLiveFromCompletions !== null
            ? Math.max(0, uniqueLiveFromCompletions - storedLiveTasks)
            : 1;
          deltaPrs = 1;
        }
      }
      const effectiveNetXp = Math.round((baseNetXp + deltaXp) * 10) / 10;
      const liveTasksCount = Math.trunc(Number(entry.live_tasks_count || 0)) + deltaTasks;
      const histTasksCount = Math.trunc(Number(entry.historical_tasks_count || entry.historical_deliveries_count || 0));
      const deliveredCount = liveTasksCount + histTasksCount;
      const basePrs = Math.trunc(Number(entry.total_prs_count || entry.merged_prs_count || (Number(entry.live_prs_count || entry.live_tasks_count || 0) + histTasksCount)));
      const totalPrsCount = Math.max(deliveredCount, basePrs + deltaPrs);
      const kpiType = String(entry.kpi_type || (liveTasksCount === 0 && histTasksCount > 0 ? "Hist-KPI" : "Live-KPI"));
      const rawKpi = entry.kpi_score_100 ?? entry.hist_kpi_100 ?? entry.live_kpi_100 ?? entry.reliability_100;
      const kpiScore100 = Number.isFinite(Number(rawKpi)) ? Math.round(Number(rawKpi) * 10) / 10 : null;

      return {
        key: entryProfile || entryLogin || entryCid,
        isTarget,
        net_xp: effectiveNetXp,
        delivered_count: deliveredCount,
        unique_tasks_count: deliveredCount,
        total_prs_count: totalPrsCount,
        kpi_type: kpiType,
        kpi_score_100: kpiScore100,
      };
    });

    if (!matchedTarget && (targetCid || targetLogin)) {
      const fallbackMine = byCitizen.get(targetCid) || { total_xp: Math.max(0, awardedDeltaXp), uniqueTaskUids: new Set(), count: awardedDeltaXp > 0 ? 1 : 0, qSum: 0, qCount: 0 };
      const uniqueCount = Math.trunc(fallbackMine.uniqueTaskUids?.size || fallbackMine.count);
      const prsCount = Math.max(uniqueCount, Math.trunc(fallbackMine.count || 0));
      const avgQ100 = fallbackMine.qCount > 0 ? Math.min(100, Math.round((fallbackMine.qSum / fallbackMine.qCount) * 80 * 10) / 10) : null;
      roster.push({
        key: targetCid || targetLogin,
        isTarget: true,
        net_xp: Math.round(fallbackMine.total_xp * 10) / 10,
        delivered_count: uniqueCount,
        unique_tasks_count: uniqueCount,
        total_prs_count: prsCount,
        kpi_type: "Live-KPI",
        kpi_score_100: avgQ100,
      });
    }

    roster.sort((a, b) => {
      if (b.net_xp !== a.net_xp) return b.net_xp - a.net_xp;
      return String(a.key).localeCompare(String(b.key));
    });

    const idx = roster.findIndex((r) => r.isTarget);
    const mine = idx >= 0 ? roster[idx] : { net_xp: 0, delivered_count: 0, unique_tasks_count: 0, total_prs_count: 0, kpi_type: "Live-KPI", kpi_score_100: null };
    const totalXp = Math.round(mine.net_xp * 10) / 10;
    const tier = resolveDeveloperLevel(totalXp);

    return {
      total_xp: totalXp,
      branch_xp: liveBranchXp,
      delivered_tasks_count: mine.delivered_count,
      unique_tasks_count: mine.unique_tasks_count,
      total_prs_count: mine.total_prs_count,
      kpi_type: mine.kpi_type,
      kpi_score_100: mine.kpi_score_100,
      leaderboard_rank: idx >= 0 ? idx + 1 : roster.length,
      total_contributors: roster.length,
      developer_level: tier.developer_level,
      tier_slug: tier.tier_slug,
      next_level_label: tier.next_level_label,
      next_level_xp_threshold: tier.next_threshold,
      xp_to_next_level: tier.xp_to_next_level,
      progress_ratio: tier.progress_ratio,
    };
  }

  if (targetCid && !byCitizen.has(targetCid)) {
    byCitizen.set(targetCid, { citizen_id: targetCid, total_xp: 0, count: 0, uniqueTaskUids: new Set(), branches: new Map(), qSum: 0, qCount: 0 });
  }

  const ranked = [...byCitizen.values()].sort((a, b) => {
    if (b.total_xp !== a.total_xp) return b.total_xp - a.total_xp;
    return a.citizen_id.localeCompare(b.citizen_id);
  });

  const idx = ranked.findIndex((r) => String(r.citizen_id || "").toUpperCase() === targetCid);
  const mine = idx >= 0 ? ranked[idx] : { total_xp: 0, count: 0, uniqueTaskUids: new Set(), branches: new Map(), qSum: 0, qCount: 0 };
  const totalXp = Math.round(mine.total_xp * 10) / 10;
  const branchXp = Math.round((mine.branches.get(String(scienceBranch || "").trim()) || 0) * 10) / 10;
  const uniqueTasksCount = Math.trunc(
    mine.uniqueTaskUids && mine.uniqueTaskUids.size > 0 ? mine.uniqueTaskUids.size : mine.count
  );
  const totalPrsCount = Math.max(uniqueTasksCount, Math.trunc(mine.count || 0));
  const avgKpi100 = mine.qCount > 0 ? Math.min(100, Math.round((mine.qSum / mine.qCount) * 80 * 10) / 10) : null;
  const tier = resolveDeveloperLevel(totalXp);

  return {
    total_xp: totalXp,
    branch_xp: branchXp,
    delivered_tasks_count: uniqueTasksCount,
    unique_tasks_count: uniqueTasksCount,
    total_prs_count: totalPrsCount,
    kpi_type: "Live-KPI",
    kpi_score_100: avgKpi100,
    leaderboard_rank: idx >= 0 ? idx + 1 : ranked.length,
    total_contributors: ranked.length,
    developer_level: tier.developer_level,
    tier_slug: tier.tier_slug,
    next_level_label: tier.next_level_label,
    next_level_xp_threshold: tier.next_threshold,
    xp_to_next_level: tier.xp_to_next_level,
    progress_ratio: tier.progress_ratio,
  };
}

export function buildXpDeliveryId({ repoSlug, eventKind = "pr", eventNumber, taskUid }) {
  const cleanRepo = String(repoSlug || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const kind = eventKind === "issue" ? "issue" : "pr";
  const numPart = eventNumber ? `${kind}-${eventNumber}` : `${kind}-0`;
  const uid = String(taskUid || "UNKNOWN").trim().toUpperCase();
  return `${cleanRepo}:${numPart}:${uid}`;
}

export function buildXpAwardPayload({
  repoSlug,
  taskUid,
  activityTitle,
  xpAwarded,
  baseScore,
  qExec,
  gammaMultiplier = 1.0,
  reviewQualityNote = "",
  githubLogin,
  citizenId,
  scienceBranch,
  prOrIssueUrl,
  eventKind = "pr",
  eventNumber = 0,
  eventSource = "pull_request.closed",
  completions = [],
  contributorsXpDoc = null,
  kpiType = "",
  kpiScore100 = null,
  orgName = "WORLD-OF-METARANG",
  hubRepo = "task-hub",
}) {
  const cleanRepo = String(repoSlug || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const cid = String(citizenId || "HM-PENDING").trim().toUpperCase();
  const uid = String(taskUid || "").trim().toUpperCase();
  const branchMeta = resolveScienceBranchMeta(scienceBranch);
  const stats = computeContributorStats(completions, cid, branchMeta.id, {
    contributorsXpDoc,
    githubLogin,
    awardedDeltaXp: Number(xpAwarded || 0),
  });
  const resolvedKpiType = String(kpiType || stats.kpi_type || "Live-KPI").trim();
  const resolvedKpiScore100 = Number.isFinite(Number(kpiScore100)) && kpiScore100 !== null
    ? Math.round(Number(kpiScore100) * 10) / 10
    : (stats.kpi_score_100 !== null && stats.kpi_score_100 !== undefined
      ? stats.kpi_score_100
      : Math.min(100, Math.round((Number(qExec) || 1) * 80 * 10) / 10));

  return {
    schema_version: "1.1.0",
    delivery_id: buildXpDeliveryId({ repoSlug: cleanRepo, eventKind, eventNumber, taskUid: uid }),
    event_source: eventSource,
    repo_slug: cleanRepo,
    task_uid: uid,
    activity_title: String(activityTitle || uid).trim(),
    xp_awarded: Math.round((Number(xpAwarded) || 0) * 10) / 10,
    base_score: Math.round((Number(baseScore) || 0) * 10) / 10,
    q_exec: Math.round((Number(qExec) || 1) * 100) / 100,
    gamma_multiplier: Math.round((Number(gammaMultiplier) || 1) * 100) / 100,
    review_quality_note: String(reviewQualityNote || "").trim(),
    github_login: String(githubLogin || "contributor").replace(/^@/, "").trim(),
    citizen_id: cid,
    total_xp: stats.total_xp,
    developer_level: stats.developer_level,
    tier_slug: stats.tier_slug,
    leaderboard_rank: stats.leaderboard_rank,
    total_contributors: stats.total_contributors,
    next_level_label: stats.next_level_label,
    next_level_xp_threshold: stats.next_level_xp_threshold,
    xp_to_next_level: stats.xp_to_next_level,
    progress_ratio: stats.progress_ratio,
    delivered_tasks_count: stats.delivered_tasks_count,
    unique_tasks_count: stats.unique_tasks_count,
    total_prs_count: stats.total_prs_count,
    kpi_type: resolvedKpiType,
    kpi_score_100: resolvedKpiScore100,
    science_branch: branchMeta.id,
    science_branch_fa: branchMeta.fa,
    science_branch_en: branchMeta.en,
    branch_xp: stats.branch_xp,
    resume_url: buildResumeUrl(cid, orgName, hubRepo),
    pr_or_issue_url: String(prOrIssueUrl || `https://github.com/${orgName}/${cleanRepo}`).trim(),
  };
}

/**
 * Primary Service Binding RPC -> Signed HMAC-SHA256 HTTPS Fallback Dispatcher.
 * Never swallows errors silently: emits structured JSON diagnostics on failure.
 */
export async function dispatchXpAwardNotification(env, payload, options = {}) {
  const fetchImpl = options.fetchImpl || globalThis.fetch;
  const nowSec = typeof options.nowSec === "number" ? options.nowSec : Math.floor(Date.now() / 1000);
  let rpcError = null;

  // 1. Primary path: Cloudflare Service Binding RPC (`BaleRouterRPC.notifyXpAward`)
  if (env && env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyXpAward === "function") {
    try {
      const rpcRes = await env.BALE_ROUTER.notifyXpAward(payload);
      if (rpcRes && rpcRes.ok) {
        return { ok: true, transport: "rpc", response: rpcRes };
      }
      rpcError = rpcRes?.error || "RPC_RETURNED_NOT_OK";
      console.error(JSON.stringify({
        level: "error",
        component: "xp_award_dispatch",
        stage: "rpc_primary",
        delivery_id: payload.delivery_id,
        repo_slug: payload.repo_slug,
        error: rpcError,
        rpc_response: rpcRes,
      }));
    } catch (err) {
      rpcError = err?.message || String(err);
      console.error(JSON.stringify({
        level: "error",
        component: "xp_award_dispatch",
        stage: "rpc_primary_exception",
        delivery_id: payload.delivery_id,
        repo_slug: payload.repo_slug,
        error: rpcError,
      }));
    }
  } else {
    rpcError = "BALE_ROUTER_RPC_UNAVAILABLE";
  }

  // 2. Fallback path: Signed HMAC-SHA256 HTTPS POST to `BALE_ROUTER_XP_WEBHOOK_URL`
  const webhookUrl = String((env && env.BALE_ROUTER_XP_WEBHOOK_URL) || "").trim();
  const hmacSecret = String(
    (env && (env.XP_AWARD_HMAC_SECRET || env.XP_NOTIFY_HMAC_SECRET || env.GITHUB_WEBHOOK_SECRET)) || ""
  ).trim();

  if (!webhookUrl || !hmacSecret) {
    const missingErr = !webhookUrl ? "BALE_ROUTER_XP_WEBHOOK_URL_NOT_CONFIGURED" : "XP_AWARD_HMAC_SECRET_NOT_CONFIGURED";
    console.error(JSON.stringify({
      level: "error",
      component: "xp_award_dispatch",
      stage: "hmac_http_fallback_unconfigured",
      delivery_id: payload.delivery_id,
      repo_slug: payload.repo_slug,
      rpc_error: rpcError,
      fallback_error: missingErr,
    }));
    return {
      ok: false,
      transport: "unconfigured",
      rpc_error: rpcError,
      error: missingErr,
    };
  }

  try {
    const rawBody = JSON.stringify(payload);
    const tsStr = String(nowSec);
    const sigHex = await signHmacSha256Hex(`${tsStr}.${rawBody}`, hmacSecret);
    const resp = await fetchImpl(webhookUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": METARANG_USER_AGENT,
        "X-MetaRang-Signature-256": `sha256=${sigHex}`,
        "X-MetaRang-Timestamp": tsStr,
        "X-MetaRang-Delivery-Id": String(payload.delivery_id || ""),
      },
      body: rawBody,
    });
    const text = await resp.text();
    let parsed = null;
    try {
      parsed = text ? JSON.parse(text) : null;
    } catch {
      parsed = { raw: text };
    }
    if (!resp.ok) {
      console.error(JSON.stringify({
        level: "error",
        component: "xp_award_dispatch",
        stage: "hmac_http_fallback_failed",
        delivery_id: payload.delivery_id,
        repo_slug: payload.repo_slug,
        rpc_error: rpcError,
        http_status: resp.status,
        response: parsed,
      }));
      return {
        ok: false,
        transport: "hmac_http_fallback",
        status: resp.status,
        rpc_error: rpcError,
        error: parsed?.error || `HTTP_${resp.status}`,
        response: parsed,
      };
    }
    return {
      ok: true,
      transport: "hmac_http_fallback",
      status: resp.status,
      rpc_error: rpcError,
      response: parsed,
    };
  } catch (err) {
    const netErr = err?.message || String(err);
    console.error(JSON.stringify({
      level: "error",
      component: "xp_award_dispatch",
      stage: "hmac_http_fallback_exception",
      delivery_id: payload.delivery_id,
      repo_slug: payload.repo_slug,
      rpc_error: rpcError,
      error: netErr,
    }));
    return {
      ok: false,
      transport: "hmac_http_fallback",
      rpc_error: rpcError,
      error: netErr,
    };
  }
}

/**
 * Deterministic Auto-Claim Migration (`MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS`):
 * Binds matching unclaimed `@githubLogin` records in `historical-deliveries.json`,
 * `accountability-log.json`, and `supervisor-reviews.json` to a newly verified
 * `Citizen-ID` (`HM-XXXXXXX`), migrating flat `contributors/profiles/<login>.md`
 * into `contributors/profiles/HM-XXXXXXX.md`.
 */
export function applyAutoClaimToLedgers(
  githubLogin,
  citizenId,
  historicalDoc = null,
  accountabilityDoc = null,
  supervisorReviewsDoc = null
) {
  const cleanLogin = String(githubLogin || "").replace(/^@/, "").trim().toLowerCase();
  const cleanCid = String(citizenId || "").trim().toUpperCase();
  if (!cleanLogin || !isValidCitizenId(cleanCid)) {
    return {
      claimed: false,
      historicalUpdated: 0,
      accountabilityUpdated: 0,
      supervisorReviewsUpdated: 0,
      historicalDoc,
      accountabilityDoc,
      supervisorReviewsDoc,
    };
  }

  let historicalUpdated = 0;
  if (historicalDoc && Array.isArray(historicalDoc.deliveries)) {
    for (const d of historicalDoc.deliveries) {
      const gh = String(d.github || "").replace(/^@/, "").trim().toLowerCase();
      if (gh === cleanLogin && !isValidCitizenId(d.citizen_id)) {
        d.citizen_id = cleanCid;
        historicalUpdated += 1;
      }
    }
  }

  let accountabilityUpdated = 0;
  if (accountabilityDoc && Array.isArray(accountabilityDoc.records)) {
    for (const r of accountabilityDoc.records) {
      if (r.responsible_author) {
        const agh = String(r.responsible_author.github_login || "").replace(/^@/, "").trim().toLowerCase();
        if (agh === cleanLogin && !isValidCitizenId(r.responsible_author.citizen_id)) {
          r.responsible_author.citizen_id = cleanCid;
          accountabilityUpdated += 1;
        }
      }
      if (r.preview_miss_reviewer) {
        const pgh = String(r.preview_miss_reviewer.github_login || "").replace(/^@/, "").trim().toLowerCase();
        if (pgh === cleanLogin && !isValidCitizenId(r.preview_miss_reviewer.citizen_id)) {
          r.preview_miss_reviewer.citizen_id = cleanCid;
          accountabilityUpdated += 1;
        }
      }
    }
  }

  let supervisorReviewsUpdated = 0;
  if (supervisorReviewsDoc && Array.isArray(supervisorReviewsDoc.reviews)) {
    for (const sr of supervisorReviewsDoc.reviews) {
      const rgh = String(sr.reviewer_login || "").replace(/^@/, "").trim().toLowerCase();
      if (rgh === cleanLogin && !isValidCitizenId(sr.citizen_id)) {
        sr.citizen_id = cleanCid;
        supervisorReviewsUpdated += 1;
      }
    }
  }

  return {
    claimed: historicalUpdated > 0 || accountabilityUpdated > 0 || supervisorReviewsUpdated > 0,
    github_login: cleanLogin,
    citizen_id: cleanCid,
    historicalUpdated,
    accountabilityUpdated,
    supervisorReviewsUpdated,
    historicalDoc,
    accountabilityDoc,
    supervisorReviewsDoc,
  };
}


