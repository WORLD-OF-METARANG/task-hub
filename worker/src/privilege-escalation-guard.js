/**
 * Deterministic GOV-PRIV-13 (PRIV-01..04) Privilege Anti-Escalation Guard.
 * Maintains 100% fixture parity with ci-actions/scripts/privilege_escalation_gate.py.
 */

export const CENTRAL_SECURITY_CHANNEL_ID = "5598386950";
export const GIT_MANAGER_BALE_MENTION = "[مدیریت گیت](uid:1296860573)";

const SKIP_EXT_RE = /\.(?:md|txt|svg|png|jpe?g|webp|gif|ico|lock|sum)$/i;
const SKIP_FILE_RE = /(?:^|\/)(?:privilege_escalation_gate\.py|privilege-escalation-guard\.js|governance-constitution\.json|CONSTITUTION\.md|reusable-ai-spec-gate\.yml|arbitration_quorum_gate\.py|arbitration-council\.js|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|composer\.lock)$/i;
const TEST_PATH_RE = /(?:^|\/)(?:tests?|__tests__|spec)\/|_test\.go$|\.(?:test|spec)\.[a-z0-9]+$|(?:^|\/)test_[^/]+\.py$/i;
const SENSITIVE_DB_CLI_PATH_RE = /(?:^|\/)(?:database\/(?:migrations|seeders)|app\/Console\/Commands|migrations|seeders|cmd)\//i;
const BOT_WORKFLOW_PATH_RE = /^(?:\.github\/workflows|actions|mcp|scripts)\//i;
const COMMENT_LINE_RE = /^\s*(?:\/\/|\/\*|\*|--|#)/;

const PRIV_ROLES = "(?:super[_ -]?admin|supper[_ -]?admin|system[_ -]?admin|panel[_ -]?admin|administrator|admin|root|owner)";
const RBAC_TABLES = "(?:users|citizens|admins|roles|permissions|model_has_roles|model_has_permissions|role_user)";

const PRIV01_ROLE_GRANT_RE = new RegExp(`\\b(?:assignRole|syncRoles|givePermissionTo|attachRole|addRole|grantRole|setRole|syncPermissions|promoteToAdmin|makeAdmin)\\s*\\([^)]*${PRIV_ROLES}`, "i");
const PRIV01_DIRECT_ASSIGN_RE = new RegExp(`(?:\\b(?:is_super_admin|is_admin|isSuperAdmin|isAdmin)\\s*(?:=>|:=|=|:)\\s*(?:true|1|['"]1['"])|(?:->|\\.)\\s*(?:role|user_role|panel_role|admin_role)\\s*=\\s*['"]${PRIV_ROLES}['"]|['"](?:role|user_role|panel_role|admin_role)['"]\\s*=>\\s*['"]${PRIV_ROLES}['"]|\\bclaims\\s*\\[\\s*['"](?:role|roles|is_admin|is_super_admin|admin|scope)['"]\\s*\\]\\s*=\\s*['"]?(?:${PRIV_ROLES}|true))`, "i");
const PRIV01_BACKDOOR_RE = /(?:\bHM-\d{4,10}\b|email\s*===?\s*['"][^'"]+@[^'"]+['"]|user_?id\s*===?\s*\d+).*?(?:is_?admin|super_?admin|bypass|return\s+true|grant|allow_?admin)/i;
const PRIV02_SQL_INSERT_RE = new RegExp(`\\bINSERT\\s+(?:OR\\s+REPLACE\\s+|IGNORE\\s+)?INTO\\s+[\`"']?${RBAC_TABLES}\\b`, "i");
const PRIV02_SQL_UPDATE_RE = /\bUPDATE\s+[`"']?(?:users|citizens|admins)\b[^\n;]*\bSET\b[^\n;]*(?:role|is_admin|is_super_admin|permissions|citizen_level|level_id|admin|password|email)/i;
const PRIV02_ORM_WRITE_RE = new RegExp(`(?:DB::table\\(\\s*['"]${RBAC_TABLES}['"]\\s*\\)->(?:insert|update|upsert|updateOrInsert)|\\b(?:Admin|SuperAdmin|RoleUser|ModelHasRole)::(?:create|updateOrCreate|firstOrCreate|insert|upsert)\\s*\\()`, "i");
const PRIV02_SENSITIVE_PATH_RE = /(?:\b(?:User|Citizen)::(?:create|updateOrCreate|firstOrCreate|where\b[^\n]*->update)|\b(?:assignRole|syncRoles|givePermissionTo|attachRole|syncPermissions)\s*\()/i;
const PRIV03_CLI_MUTATION_RE = new RegExp(`(?:\\bphp\\s+artisan\\s+(?:tinker|db:seed|admin:|make:admin|user:promote|citizen:promote)|\\b(?:mysql|psql)\\b[^\\n]*(?:UPDATE\\s+[\`"']?(?:users|citizens|admins)|INSERT\\s+(?:IGNORE\\s+)?INTO\\s+[\`"']?${RBAC_TABLES}))`, "i");
const READONLY_GUARD_RE = /\b(?:hasRole|hasAnyRole|hasAllRoles|hasPermissionTo|middleware)\s*\(|!=\s*|!==\s*|<>/i;

function iterAddedLines(patch) {
  const added = [];
  let curLine = 0;
  for (const raw of String(patch || "").split(/\r?\n/)) {
    if (raw.startsWith("@@")) {
      const m = raw.match(/\+(\d+)/);
      if (m) curLine = Number(m[1]);
    } else if (raw.startsWith("+") && !raw.startsWith("+++")) {
      added.push({ line: curLine, text: raw.slice(1) });
      curLine += 1;
    } else if (!raw.startsWith("-")) {
      curLine += 1;
    }
  }
  return added;
}

export function scanPrFilesForPrivilegeEscalation(files, { isBot = false } = {}) {
  const violations = [];
  for (const item of Array.isArray(files) ? files : []) {
    const fname = String(item?.filename || "").replace(/\\/g, "/");
    if (!fname || String(item?.status || "") === "removed" || SKIP_EXT_RE.test(fname) || SKIP_FILE_RE.test(fname)) continue;
    const inSensitive = SENSITIVE_DB_CLI_PATH_RE.test(fname);
    if (TEST_PATH_RE.test(fname) && !inSensitive) continue;
    const inBotPlane = Boolean(isBot || BOT_WORKFLOW_PATH_RE.test(fname));
    for (const { line, text } of iterAddedLines(item?.patch)) {
      const stripped = text.trim();
      if (!stripped || COMMENT_LINE_RE.test(stripped)) continue;
      const rules = [];
      if (PRIV03_CLI_MUTATION_RE.test(stripped)) {
        rules.push(["PRIV-03", "Forbidden CLI/DB account or privilege mutation command (`GOV-PRIV-13`)."]);
      }
      if (!READONLY_GUARD_RE.test(stripped)) {
        if (PRIV01_ROLE_GRANT_RE.test(stripped)) {
          rules.push(["PRIV-01", "Forbidden admin/super-admin role or permission grant (`GOV-PRIV-13`)."]);
        } else if (PRIV01_DIRECT_ASSIGN_RE.test(stripped) && !/(?:==|===|!=|!==)/.test(stripped)) {
          rules.push(["PRIV-01", "Forbidden direct admin/super-admin flag or JWT/OAuth claim injection (`GOV-PRIV-13`)."]);
        } else if (PRIV01_BACKDOOR_RE.test(stripped)) {
          rules.push(["PRIV-01", "Forbidden hardcoded identity-to-admin privilege bypass (`GOV-PRIV-13`)."]);
        }
      }
      if (PRIV02_SQL_INSERT_RE.test(stripped) || PRIV02_SQL_UPDATE_RE.test(stripped) || PRIV02_ORM_WRITE_RE.test(stripped)) {
        rules.push(["PRIV-02", "Forbidden direct user/citizen/RBAC database mutation (`GOV-PRIV-13`)."]);
      } else if (inSensitive && PRIV02_SENSITIVE_PATH_RE.test(stripped)) {
        rules.push(["PRIV-02", "Forbidden user/citizen privilege mutation inside migration/seeder/CLI path (`GOV-PRIV-13`)."]);
      }
      if (inBotPlane && rules.length > 0 && !rules.some(([c]) => c === "PRIV-03")) {
        rules.push(["PRIV-03", "Autonomous bot/CI/script/MCP context attempted restricted identity or RBAC mutation (`GOV-PRIV-13`)."]);
      }
      for (const [ruleCode, message] of rules) {
        violations.push({ ruleCode, file: fname, line, message, snippet: stripped.slice(0, 140) });
      }
    }
  }
  return violations;
}

export function buildPriv04SecurityAlertCard({ repoSlug, prNumber, prAuthor, prUrl, headSha, violations }) {
  const details = (violations || []).slice(0, 5).map(
    (v) => `▫️ [${v.ruleCode}] ${v.file}:${v.line} — ${v.message}`
  );
  return [
    `🚨 هشدار امنیتی P0 — نقض قانون عالی GOV-PRIV-13 (ZERO_OVERRIDE)`,
    `${GIT_MANAGER_BALE_MENTION}`,
    `━━━━━━━━━━━━━━━━━━━━`,
    `📦 مخزن: WORLD-OF-METARANG/${repoSlug} | PR #${prNumber}`,
    `👤 نویسنده: @${prAuthor || "unknown"} | SHA: ${String(headSha || "").slice(0, 8)}`,
    `⛔ وضعیت: مسدودسازی فوری (PRIV-04 · ZERO_OVERRIDE VETO)`,
    `🔍 تخلفات شناسایی‌شده (${(violations || []).length}):`,
    ...details,
    `🔗 لینک PR: ${prUrl || `https://github.com/WORLD-OF-METARANG/${repoSlug}/pull/${prNumber}`}`,
  ].join("\n");
}
