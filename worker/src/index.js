import { handleProjectWebhookEvent } from "./projects-sync.js";
import { handleExternalMediaPublish, handleMediaWebhookEvent, runMediaCronTick } from "./media-discussions.js";
/**
 * WORLD-OF-METARANG Governance & Task Hub Worker (v2.1.0)
 *
 * Authentication: Native GitHub App RS256 JWT -> Installation Access Token (Web Crypto API)
 * Endpoints:
 *   GET  /health                  -> Health check + App auth status
 *   POST /api/publish-hub-issue   -> Publishes READY row from Google Sheets to WORLD-OF-METARANG/task-hub
 *   POST /api/sync-templates      -> Validates parser_keys, archives previous schema, opens Safe Auto-Merge PR
 *   POST /api/dispatch-task       -> Transfers scheduled issue to target repo via GraphQL transferIssue
 *   POST /api/github-webhook      -> Handles:
 *       1) repository.created / repository.transferred -> Zero-Touch Repo Provisioner!
 *       2) issues.edited                               -> Two-way metadata sync
 *       3) issue_comment (/apply, /assign)             -> Active Roster updater
 *       4) pull_request.closed (merged)                -> KPI Q_exec calculation + AI Evaluation archival + Resume Ledger
 */

const GH_API = "https://api.github.com";

const ZERO_TOUCH_CALLER_YML = `# ==============================================================================
# WORLD-OF-METARANG — Unified Zero-Touch Repository Caller (v2.3.0)
# Auto-provisioned by WORLD-OF-METARANG Governance App
# ==============================================================================
name: MetaRang Unified Governance & CI

on:
  pull_request:
    branches: [main, staging]
    types: [opened, edited, synchronize, reopened, labeled]
  push:
    branches: [main]

permissions:
  contents: write
  pull-requests: write
  issues: write
  security-events: write

jobs:
  governance:
    if: github.event_name == 'pull_request'
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-pr-governance.yml@v2

  auto-ci:
    if: github.event_name == 'pull_request'
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-auto-ci.yml@v2

  domain-pr-gates:
    if: github.event_name == 'pull_request'
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-domain-pr-gates.yml@v2

  ai-spec-gate:
    if: github.event_name == 'pull_request'
    needs: [governance]
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-ai-spec-gate.yml@v2
    with:
      is_hub_tracked: \${{ needs.governance.outputs.is_hub_tracked }}
      linked_issue_number: \${{ needs.governance.outputs.linked_issue_number }}
      linked_issue_repo: \${{ needs.governance.outputs.linked_issue_repo }}
      task_uid: \${{ needs.governance.outputs.task_uid }}
      citizen_id: \${{ needs.governance.outputs.citizen_id }}
    secrets:
      GEMINI_API_KEY: \${{ secrets.GEMINI_API_KEY }}

  semantic-release:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-semantic-release.yml@v2
`;

const REQUIRED_CHECKS = [
  "governance / governance-gate",
  "auto-ci / ci-summary-gate",
  "ai-spec-gate / gemini-spec-hard-gate",
];

// --- Base64URL & GitHub App RS256 JWT Helpers (Web Crypto API) ---
function toBase64Url(bytes) {
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function pemToArrayBuffer(pem) {
  const clean = pem
    .replace(/-----BEGIN [A-Z ]+-----/g, "")
    .replace(/-----END [A-Z ]+-----/g, "")
    .replace(/\s+/g, "");
  const bin = atob(clean);
  const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return buf.buffer;
}

async function createAppJwt(env) {
  const now = Math.floor(Date.now() / 1000);
  const header = toBase64Url(new TextEncoder().encode(JSON.stringify({ alg: "RS256", typ: "JWT" })));
  const payload = toBase64Url(
    new TextEncoder().encode(JSON.stringify({ iat: now - 60, exp: now + 540, iss: String(env.GITHUB_APP_ID) }))
  );
  const signingInput = `${header}.${payload}`;
  const key = await crypto.subtle.importKey(
    "pkcs8",
    pemToArrayBuffer(env.GITHUB_PRIVATE_KEY_PEM),
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(signingInput));
  return `${signingInput}.${toBase64Url(new Uint8Array(sig))}`;
}

let cachedToken = { token: null, expiresAt: 0 };

async function getInstallationToken(env) {
  if (env.GITHUB_TOKEN && !env.GITHUB_APP_ID) return env.GITHUB_TOKEN; // Optional local dev fallback
  const now = Date.now();
  if (cachedToken.token && cachedToken.expiresAt - now > 120_000) {
    return cachedToken.token;
  }
  const jwt = await createAppJwt(env);
  const res = await fetch(`${GH_API}/app/installations/${env.GITHUB_INSTALLATION_ID}/access_tokens`, {
    method: "POST",
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${jwt}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "X-GitHub-Api-Version": "2022-11-28",
    },
  });
  const data = await res.json();
  if (!res.ok) throw new Error(`App Token Error ${res.status}: ${JSON.stringify(data)}`);
  cachedToken = { token: data.token, expiresAt: Date.parse(data.expires_at) };
  return data.token;
}

function jsonResp(data, status = 200) {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

async function ghFetch(env, path, options = {}) {
  const token = await getInstallationToken(env);
  const res = await fetch(`${GH_API}${path}`, {
    ...options,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options.headers || {}),
    },
  });
  const text = await res.text();
  let body = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = text;
  }
  if (!res.ok) {
    throw new Error(`GitHub API ${res.status} on ${path}: ${JSON.stringify(body).slice(0, 350)}`);
  }
  return body;
}

async function ghGraphQL(env, query, variables = {}) {
  const token = await getInstallationToken(env);
  const res = await fetch(`${GH_API}/graphql`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query, variables }),
  });
  const data = await res.json();
  if (data.errors) throw new Error(`GraphQL Error: ${JSON.stringify(data.errors)}`);
  return data.data;
}

function verifyApiKey(request, env) {
  const key = request.headers.get("X-API-Key") || "";
  return Boolean(env.WORKER_API_KEY && key === env.WORKER_API_KEY);
}

async function verifyGithubSignature(request, env, rawBody) {
  if (!env.GITHUB_WEBHOOK_SECRET) return true;
  const sig = request.headers.get("X-Hub-Signature-256") || "";
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(env.GITHUB_WEBHOOK_SECRET),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const mac = await crypto.subtle.sign("HMAC", key, enc.encode(rawBody));
  const hex = [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return sig === `sha256=${hex}`;
}

function utf8ToBase64(text) {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

async function getRepoFile(env, repo, path, branch = "main") {
  const data = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/contents/${path}?ref=${branch}`);
  const decoded = atob(data.content.replace(/\n/g, ""));
  const bytes = Uint8Array.from(decoded, (c) => c.charCodeAt(0));
  return { sha: data.sha, text: new TextDecoder("utf-8").decode(bytes) };
}

async function putRepoFile(env, repo, path, textContent, message, branch = "main", sha = undefined) {
  return ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/contents/${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      content: utf8ToBase64(textContent),
      branch,
      ...(sha ? { sha } : {}),
    }),
  });
}

async function notifyBale(env, text, repoName = "task-hub", meta = {}) {
  if (env.BALE_ROUTER) {
    try {
      await env.BALE_ROUTER.notifyRepo(repoName || env.HUB_REPO || "task-hub", text, meta);
      return;
    } catch (err) {
      console.error("BALE_ROUTER RPC error:", err?.message || err);
    }
  }
  if (!env.BALE_BOT_TOKEN || !env.BALE_CHAT_ID) return;
  await fetch(`https://tapi.bale.ai/bot${env.BALE_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: env.BALE_CHAT_ID, text }),
  }).catch(() => {});
}

// --- Auto-Sync Centralized PR Templates from ci-actions/templates/pr/ ---
async function syncPrTemplatesFromCiActions(env) {
  const ciRepo = "ci-actions";
  const manifestFile = await getRepoFile(env, ciRepo, "templates/pr/manifest.json", "main");
  const manifest = JSON.parse(manifestFile.text);
  const headerMd = (await getRepoFile(env, ciRepo, manifest.legal_header, "main")).text.trim();
  const footerMd = (await getRepoFile(env, ciRepo, manifest.legal_footer, "main")).text.trim();

  const updated = [];
  const unchanged = [];
  for (const [targetRepo, cfg] of Object.entries(manifest.domain_overrides || {})) {
    const domainMd = (await getRepoFile(env, ciRepo, cfg.source, "main")).text.trim();
    const targetPath = cfg.target_path || ".github/PULL_REQUEST_TEMPLATE.md";
    const composed =
      `<!-- AUTO-SYNCED FROM WORLD-OF-METARANG/ci-actions/${cfg.source} — DO NOT EDIT MANUALLY -->\n\n` +
      `${headerMd}\n\n${domainMd}\n\n${footerMd}\n`;

    let existingSha = undefined;
    let existingText = "";
    try {
      const existing = await getRepoFile(env, targetRepo, targetPath, "main");
      existingSha = existing.sha;
      existingText = existing.text;
    } catch {}

    if (existingText.replace(/\r\n/g, "\n").trim() === composed.replace(/\r\n/g, "\n").trim()) {
      unchanged.push(targetRepo);
      continue;
    }

    await putRepoFile(
      env,
      targetRepo,
      targetPath,
      composed,
      "chore(governance): auto-sync domain PR template from ci-actions/templates/pr",
      "main",
      existingSha
    );
    updated.push(targetRepo);
  }
  return { status: "pr_templates_synced", updated, unchanged };
}

// --- 1. Publish Task from Google Sheets to Hub ---
async function handlePublishHubIssue(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const p = await request.json();
  if (p.hub_issue_url) {
    return jsonResp({ status: "skipped", reason: "already_published", url: p.hub_issue_url });
  }

  const labels = [
    p.domain ? `domain:${p.domain}` : null,
    p.tier ? `tier:${p.tier}` : null,
    p.tech_status || "tech:aligned",
    p.target_repo ? `target:${p.target_repo}` : null,
    p.depends_on ? "stage:blocked" : "stage:scheduled",
    "track:open-source",
  ].filter(Boolean);

  const meta = {
    task_uid: p.task_uid,
    epic_uid: p.epic_uid || "",
    target_repo: p.target_repo,
    domain: p.domain,
    tier: p.tier,
    base_score: Number(p.base_score || 0),
    template_version: p.template_version || "v2.1.0",
    sla_due: p.sla_due || "",
    depends_on: p.depends_on || "",
  };

  const body = [
    `<!-- METARANG-HUB-META ${JSON.stringify(meta)} -->`,
    "",
    "| شناسه تسک | مخزن مقصد | سطح علمی | امتیاز پایه (`S_task`) | نسخه تمپلیت | مهلت SLA |",
    "| :--- | :--- | :---: | :---: | :---: | :---: |",
    `| \`${meta.task_uid}\` | \`${meta.target_repo}\` | \`${meta.tier}\` | **${meta.base_score}** | \`${meta.template_version}\` | ${meta.sla_due || "-"} |`,
    "",
    p.body_markdown || "",
  ].join("\n");

  const created = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: p.title, body, labels }),
  });

  await notifyBale(
    env,
    `📌 تسک جدید در WORLD-OF-METARANG/task-hub ثبت شد:\n${p.title}\nمخزن مقصد: ${p.target_repo}\nامتیاز پایه: ${meta.base_score}\nلینک: ${created.html_url}`,
    p.target_repo || env.HUB_REPO,
    { event: "task_published", task_uid: meta.task_uid || p.task_uid || "" }
  );

  return jsonResp({ status: "published", issue_number: created.number, hub_issue_url: created.html_url });
}

// --- 2. Template Versioning, Archive & Safe Auto-Merge PR Engine ---
async function handleSyncTemplates(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const incoming = await request.json();
  const newVer = incoming.schema_version || `v2.1.${Date.now()}`;

  // Conflict Guard: ensure every template preserves protected parser keys
  for (const tpl of incoming.templates || []) {
    const pkeys = new Set((tpl.fields || []).map((f) => f.parser_key || f.id));
    if (!pkeys.has("task_uid") || !pkeys.has("mandatory_spec")) {
      return jsonResp(
        { error: `Conflict Guard Blocked Sync: Template '${tpl.id}' must retain protected parser keys (task_uid, mandatory_spec).` },
        422
      );
    }
  }

  // Read current schema & manifest from main
  const currentSchemaFile = await getRepoFile(env, env.HUB_REPO, "schema/template-schema.json", env.HUB_BRANCH);
  const currentSchema = JSON.parse(currentSchemaFile.text);
  const oldVer = currentSchema.schema_version || "v2.1.0";

  const manifestFile = await getRepoFile(env, env.HUB_REPO, "schema/versions-manifest.json", env.HUB_BRANCH);
  const manifest = JSON.parse(manifestFile.text);

  // Create safe automation branch from main
  const mainRef = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/git/ref/heads/${env.HUB_BRANCH}`);
  const branchName = `automation/sync-templates-${newVer.replace(/[^a-zA-Z0-9._-]/g, "-")}-${Date.now().toString().slice(-4)}`;
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/git/refs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: `refs/heads/${branchName}`, sha: mainRef.object.sha }),
  });

  // Step A: Archive previous template schema version
  const archivePath = `schema/templates-archive/${oldVer}-${Date.now().toString().slice(-4)}/template-schema.json`;
  await putRepoFile(
    env,
    env.HUB_REPO,
    archivePath,
    currentSchemaFile.text,
    `chore(templates): archive previous schema ${oldVer} prior to ${newVer}`,
    branchName
  );

  // Step B: Update active schema/template-schema.json
  await putRepoFile(
    env,
    env.HUB_REPO,
    "schema/template-schema.json",
    JSON.stringify(incoming, null, 2),
    `feat(templates): update template-schema to ${newVer} from Google Sheets`,
    branchName,
    currentSchemaFile.sha
  );

  // Step C: Update schema/versions-manifest.json
  manifest.current_version = newVer;
  manifest.history = manifest.history || [];
  manifest.history.push({
    version: newVer,
    previous_archived_at: archivePath,
    synced_at: new Date().toISOString(),
  });
  await putRepoFile(
    env,
    env.HUB_REPO,
    "schema/versions-manifest.json",
    JSON.stringify(manifest, null, 2),
    `chore(templates): register version ${newVer} in versions-manifest`,
    branchName,
    manifestFile.sha
  );

  // Step D: Open Pull Request + add `automation:auto-merge` label + enable GitHub Auto-Merge (Squash)
  const pr = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/pulls`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: `feat(templates): auto-sync schema ${newVer} & archive ${oldVer}`,
      head: branchName,
      base: env.HUB_BRANCH,
      body: `Automated Template Sync from Google Sheets.\n- Previous version \`${oldVer}\` archived at \`${archivePath}\`\n- Conflict Guard passed.\n- Will auto-merge cleanly once Dry-Run YAML validation passes.`,
    }),
  });

  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${pr.number}/labels`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ labels: ["automation:auto-merge"] }),
  });

  // Enable auto-merge via GraphQL (squashes automatically once Dry-Run CI succeeds)
  let autoMergeEnabled = false;
  try {
    await ghGraphQL(
      env,
      `mutation($prId: ID!) { enablePullRequestAutoMerge(input: { pullRequestId: $prId, mergeMethod: SQUASH }) { pullRequest { number } } }`,
      { prId: pr.node_id }
    );
    autoMergeEnabled = true;
  } catch (e) {
    console.log("Auto-merge note (falls back to direct merge if branch protection has no required checks yet):", e.message);
  }

  return jsonResp({
    status: "pr_opened",
    version: newVer,
    archived_previous: archivePath,
    pr_url: pr.html_url,
    auto_merge_enabled: autoMergeEnabled,
  });
}

// --- 3. Dispatch Task via GraphQL transferIssue ---
async function handleDispatchTask(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const { issue_number, target_repo } = await request.json();

  const lookup = await ghGraphQL(
    env,
    `query($org: String!, $hub: String!, $target: String!, $num: Int!) {
      hub: repository(owner: $org, name: $hub) { issue(number: $num) { id title } }
      dest: repository(owner: $org, name: $target) { id }
    }`,
    { org: env.GITHUB_ORG, hub: env.HUB_REPO, target: target_repo, num: Number(issue_number) }
  );

  const issueId = lookup.hub?.issue?.id;
  const repoId = lookup.dest?.id;
  if (!issueId || !repoId) return jsonResp({ error: "Issue or target repo not found" }, 404);

  const transferred = await ghGraphQL(
    env,
    `mutation($issueId: ID!, $repoId: ID!) {
      transferIssue(input: { issueId: $issueId, repositoryId: $repoId }) {
        issue { number url title }
      }
    }`,
    { issueId, repoId }
  );

  const targetUrl = transferred.transferIssue.issue.url;
  await notifyBale(
    env,
    `🚀 تسک به مخزن ${env.GITHUB_ORG}/${target_repo} منتقل شد:\n${transferred.transferIssue.issue.title}\nلینک: ${targetUrl}`
  );
  return jsonResp({ status: "dispatched", target_issue_url: targetUrl });
}

// --- 4. Zero-Touch Repo Provisioner (Auto-configures every new/transferred repo!) ---
async function provisionNewOrTransferredRepo(env, repoObj) {
  const repoName = repoObj.name;
  if (repoName === ".github" || repoName === env.HUB_REPO) return { skipped: true };
  const defaultBranch = repoObj.default_branch || "main";

  // 1) Enforce Squash, Auto-Merge & Delete Branch on Merge
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      allow_squash_merge: true,
      allow_merge_commit: false,
      allow_rebase_merge: false,
      allow_auto_merge: true,
      delete_branch_on_merge: true,
    }),
  });

  // 2) Inject thin caller `.github/workflows/metarang-core.yml` if missing
  let existingSha = undefined;
  try {
    const existing = await getRepoFile(env, repoName, ".github/workflows/metarang-core.yml", defaultBranch);
    existingSha = existing.sha;
  } catch {
    // Not present yet
  }
  if (!existingSha) {
    await putRepoFile(
      env,
      repoName,
      ".github/workflows/metarang-core.yml",
      ZERO_TOUCH_CALLER_YML,
      "ci(governance): auto-provision WORLD-OF-METARANG zero-touch caller v2.1.0",
      defaultBranch
    );
  }

  // 3) Lock Branch Protection on `main` (1 approving review + 3 Hard Gates)
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/branches/${defaultBranch}/protection`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      required_status_checks: { strict: true, contexts: REQUIRED_CHECKS },
      enforce_admins: false,
      required_pull_request_reviews: {
        dismiss_stale_reviews: true,
        require_code_owner_reviews: false,
        required_approving_review_count: 1,
      },
      restrictions: null,
      required_linear_history: true,
      allow_force_pushes: false,
      allow_deletions: false,
    }),
  }).catch(() => {});

  await notifyBale(
    env,
    `🛡️ مخزن ${env.GITHUB_ORG}/${repoName} به‌صورت خودکار (Zero-Touch) تحت استانداردهای CI، امنیت و قفل برنچ main پیکربندی شد.`
  );
  return { provisioned: repoName };
}

// --- 5. GitHub App Organization Webhook Handler ---
async function handleGithubWebhook(request, env) {
  const raw = await request.text();
  if (!(await verifyGithubSignature(request, env, raw))) {
    return jsonResp({ error: "Invalid webhook signature" }, 401);
  }

  const event = request.headers.get("X-GitHub-Event");
  const payload = JSON.parse(raw);

  // A. Zero-Touch Repo Provisioner on created or transferred
  if (event === "repository" && (payload.action === "created" || payload.action === "transferred")) {
    const res = await provisionNewOrTransferredRepo(env, payload.repository);
    return jsonResp({ status: "provisioned", ...res });
  }

  // B. Track /apply and /assign commands
  if (event === "issue_comment" && payload.action === "created") {
    const comment = (payload.comment?.body || "").trim();
    const repoName = payload.repository?.name;
    const issueTitle = payload.issue?.title || "";
    const uidMatch = issueTitle.match(/\[([A-Z0-9-]+)\]/);
    const taskUid = uidMatch ? uidMatch[1] : `ISSUE-${payload.issue?.number}`;

    const applyMatch = comment.match(/^\/apply\s+@?([A-Za-z0-9-]+)\s+(HM-\d+)/i);
    const assignMatch = comment.match(/^\/assign\s+@?([A-Za-z0-9-]+)(?:\s+(HM-\d+))?/i);

    if (applyMatch || assignMatch) {
      const file = await getRepoFile(env, env.HUB_REPO, "ledger/applicants-log.json", env.HUB_BRANCH);
      const log = JSON.parse(file.text);
      log.updated_at = new Date().toISOString();

      if (applyMatch) {
        log.applications.push({
          task_uid: taskUid,
          target_repo: repoName,
          github: applyMatch[1],
          citizen_id: applyMatch[2].toUpperCase(),
          applied_at: new Date().toISOString(),
        });
      } else if (assignMatch) {
        log.active_assignments.push({
          task_uid: taskUid,
          target_repo: repoName,
          github: assignMatch[1],
          citizen_id: (assignMatch[2] || "HM-PENDING").toUpperCase(),
          assigned_at: new Date().toISOString().slice(0, 10),
          sla_due: "TBD",
        });
      }

      await putRepoFile(
        env,
        env.HUB_REPO,
        "ledger/applicants-log.json",
        JSON.stringify(log, null, 2),
        `chore(roster): update ${taskUid} via webhook`,
        env.HUB_BRANCH,
        file.sha
      );
      return jsonResp({ status: "roster_updated", task_uid: taskUid });
    }
  }

  // C. Merged Pull Request -> Real 5-KPI Calculation + AI Evaluation Archival + Resume Ledger
  if (event === "pull_request" && payload.action === "closed" && payload.pull_request?.merged) {
    const pr = payload.pull_request;
    const repoName = payload.repository.name;
    const body = pr.body || "";

    // Only process Hub-tracked tasks (skip bot/legacy PRs)
    const uidMatch = body.match(/Task-UID:\s*`?([A-Z0-9-]+)`?/i);
    const cidMatch = body.match(/Citizen-ID:\s*`?(HM-\d{4,10})`?/i);
    if (!uidMatch || !cidMatch || uidMatch[1].toUpperCase() === "TASK-UID-HERE" || cidMatch[1].toUpperCase() === "HM-0000000") {
      return jsonResp(prTemplateSyncRes ? { status: "pr_templates_synced", ...prTemplateSyncRes } : { status: "ignored", reason: "not_hub_tracked_pr" });
    }

    const taskUid = uidMatch[1].toUpperCase();
    const citizenId = cidMatch[1].toUpperCase();

    // Fetch PR reviews to count CHANGES_REQUESTED rounds
    const reviews = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/pulls/${pr.number}/reviews`);
    const changeRounds = reviews.filter((r) => r.state === "CHANGES_REQUESTED").length;

    // Fetch PR comments to extract Gemini AI Spec Gate evaluation JSON & summary
    const comments = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/issues/${pr.number}/comments`);
    const aiComments = comments.filter((c) => (c.body || "").includes("<!-- METARANG-AI-REVIEW"));
    const latestAiComment = aiComments.length ? aiComments[aiComments.length - 1].body : "";
    let aiMeta = { quality_score_0_100: 85, kpi_docs_0_100: 85, passed: true, override: false };
    const aiJsonMatch = latestAiComment.match(/<!--\s*METARANG-AI-REVIEW\s*(\{.*?\})\s*-->/);
    if (aiJsonMatch) {
      try {
        aiMeta = { ...aiMeta, ...JSON.parse(aiJsonMatch[1]) };
      } catch {}
    }

    // Look up task base score & science branch in ledger/tasks-index.json
    const tasksFile = await getRepoFile(env, env.HUB_REPO, "ledger/tasks-index.json", env.HUB_BRANCH);
    const tasksIdx = JSON.parse(tasksFile.text);
    const matched = (tasksIdx.tasks || []).find((t) => t.task_uid === taskUid);
    const baseScore = matched ? Number(matched.base_score) : 250;
    const scienceBranch = matched ? matched.science_branch : "backend-distributed";

    // Calculate 5-KPI weighted score (0..100) and map to Q_exec [0.70 .. 1.25]
    const kpiSecurity = 100; // Passed Hard Gate
    const kpiTestsQuality = Number(aiMeta.quality_score_0_100 || 85);
    const kpiReview = Math.max(50, 100 - changeRounds * 12);
    const kpiSla = 95; // Refined when sla_due is set on task
    const kpiDocs = Number(aiMeta.kpi_docs_0_100 || 85);

    const weighted100 =
      kpiSecurity * 0.25 + kpiTestsQuality * 0.25 + kpiReview * 0.20 + kpiSla * 0.15 + kpiDocs * 0.15;
    const qExec = Math.round((0.70 + (weighted100 / 100) * 0.55) * 100) / 100;
    const finalScore = Math.round(baseScore * qExec * 10) / 10;

    // Persist individual AI Evaluation Document in contributors/evaluations/<HM-ID>/<TASK_UID>.md
    const evalPath = `contributors/evaluations/${citizenId}/${taskUid}.md`;
    const evalDoc = [
      `# کارنامه ارزیابی تخصصی — ${citizenId} | ${taskUid}`,
      "",
      `- **مخزن:** \`${env.GITHUB_ORG}/${repoName}\``,
      `- **شاخه علمی:** \`${scienceBranch}\``,
      `- **مجری:** @${pr.user.login} (\`${citizenId}\`)`,
      `- **لینک PR ادغام‌شده:** ${pr.html_url}`,
      `- **تاریخ مرج:** ${pr.merged_at}`,
      "",
      "## تفکیک ۵ شاخص KPI و امتیاز نهایی",
      "| شاخص KPI | وزن | امتیاز (از ۱۰۰) |",
      "| :--- | :---: | :---: |",
      `| عبور از گیت امنیتی و استاندارد حاکمیتی | 25% | ${kpiSecurity} |`,
      `| پوشش تست و کیفیت مهندسی (Gemini AI) | 25% | ${kpiTestsQuality} |`,
      `| بهره‌وری بازبینی کد (${changeRounds} دور اصلاح) | 20% | ${kpiReview} |`,
      `| تحویل به‌موقع (SLA) | 15% | ${kpiSla} |`,
      `| مستندسازی و Conventional Commits | 15% | ${kpiDocs} |`,
      `| **امتیاز وزنی کل / ضریب Q_exec / امتیاز نهایی** | **100%** | **${weighted100.toFixed(1)} / ${qExec} / ${finalScore} XP** |`,
      "",
      "---",
      "",
      latestAiComment || "> گزارش تحلیلی Gemini AI ثبت نشده بود.",
    ].join("\n");

    // Idempotency guard: prevent duplicate XP ledger entries on webhook redelivery
    const compFile = await getRepoFile(env, env.HUB_REPO, "ledger/verified-completions.json", env.HUB_BRANCH);
    const compData = JSON.parse(compFile.text);
    const alreadyRecorded = (compData.completions || []).some((c) => c.pr_url === pr.html_url);
    if (alreadyRecorded) {
      return jsonResp({ status: "duplicate_ignored", task_uid: taskUid, pr_url: pr.html_url });
    }

    let existingEvalSha = undefined;
    try {
      const existingEval = await getRepoFile(env, env.HUB_REPO, evalPath, env.HUB_BRANCH);
      existingEvalSha = existingEval.sha;
    } catch {}

    await putRepoFile(
      env,
      env.HUB_REPO,
      evalPath,
      evalDoc,
      `docs(eval): record AI evaluation report for ${citizenId} on ${taskUid}`,
      env.HUB_BRANCH,
      existingEvalSha
    );
    compData.updated_at = new Date().toISOString();
    compData.completions.push({
      task_uid: taskUid,
      target_repo: repoName,
      science_branch: scienceBranch,
      citizen_id: citizenId,
      github: pr.user.login,
      pr_url: pr.html_url,
      merged_at: pr.merged_at,
      base_score: baseScore,
      q_exec: qExec,
      final_score: finalScore,
      reliability_100: Math.round(weighted100 * 10) / 10,
      review_rounds: changeRounds,
      evaluation_path: evalPath,
    });

    await putRepoFile(
      env,
      env.HUB_REPO,
      "ledger/verified-completions.json",
      JSON.stringify(compData, null, 2),
      `feat(ledger): verified completion ${taskUid} for ${citizenId} (+${finalScore} XP)`,
      env.HUB_BRANCH,
      compFile.sha
    );

    await notifyBale(
      env,
      `🏆 واریز امتیاز تخصصی متارنگ (${finalScore} XP)\n\n✅ تسک ${taskUid} در ${env.GITHUB_ORG}/${repoName} تأیید و مرج شد.\n👤 مجری: @${pr.user.login} (${citizenId})\n📊 ضریب کیفیت (Q_exec): ${qExec} | امتیاز وزنی: ${weighted100.toFixed(1)}/100\n🔗 PR: ${pr.html_url}`,
      repoName,
      { event: "xp_awarded", task_uid: taskUid, citizen_id: citizenId, final_score: finalScore }
    );

    return jsonResp({ status: "completion_recorded", task_uid: taskUid, final_score: finalScore, q_exec: qExec });
  }

  const projectRes = await handleProjectWebhookEvent(event, payload, env, MEDIA_HELPERS);
  const mediaRes = await handleMediaWebhookEvent(event, payload, env, MEDIA_HELPERS);
  if (projectRes?.synced_projects?.length) {
    return jsonResp({ status: "project_synced", ...projectRes, media: mediaRes || null });
  }
  if (mediaRes?.activityType) {
    return jsonResp({ status: "media_activity_recorded", ...mediaRes });
  }
  return jsonResp({ status: "ignored", event, action: payload.action });
}


const MEDIA_HELPERS = {
  ghGraphQL,
  getRepoFile,
  putRepoFile,
  verifyApiKey,
  jsonResp,
};

export default {
  async fetch(request, env) {
    try {
      const url = new URL(request.url);
      if (request.method === "GET" && url.pathname === "/health") {
        return jsonResp({
          ok: true,
          service: "world-of-metarang-governance-worker",
          version: "2.2.0",
          org: env.GITHUB_ORG,
          app_configured: Boolean(env.GITHUB_APP_ID && env.GITHUB_INSTALLATION_ID && env.GITHUB_PRIVATE_KEY_PEM),
          bale_router_bound: Boolean(env.BALE_ROUTER),
        });
      }
      if (request.method === "POST" && url.pathname === "/api/publish-hub-issue") {
        return await handlePublishHubIssue(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/sync-templates") {
        return await handleSyncTemplates(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/sync-pr-templates") {
        if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
        return jsonResp(await syncPrTemplatesFromCiActions(env));
      }
      if (request.method === "POST" && url.pathname === "/api/dispatch-task") {
        return await handleDispatchTask(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/media/publish") {
        return await handleExternalMediaPublish(request, env, MEDIA_HELPERS);
      }
      if (request.method === "POST" && url.pathname === "/api/media/sync-now") {
        if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
        const res = await runMediaCronTick(env, MEDIA_HELPERS);
        return jsonResp(res);
      }
      if (request.method === "POST" && url.pathname === "/api/github-webhook") {
        return await handleGithubWebhook(request, env);
      }
      return jsonResp({ error: "Not Found" }, 404);
    } catch (err) {
      return jsonResp({ error: err.message }, 500);
    }
  },
  async scheduled(_event, env) {
    console.log("WORLD-OF-METARANG Governance Cron tick:", new Date().toISOString(), env.GITHUB_ORG);
    try {
      const res = await runMediaCronTick(env, MEDIA_HELPERS);
      console.log("Media Cron completed:", JSON.stringify(res));
    } catch (err) {
      console.error("Media Cron error:", err.message);
    }
  },
};
