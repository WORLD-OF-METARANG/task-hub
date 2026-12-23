/**
 * Deterministic GOV-DATA-14 (DATA-01..04) Worker Guard & Impact Manifest Generator.
 * Parity mirror of `ci-actions/scripts/data_sovereignty_gate.py` & `data_impact_manifest.py`.
 */
export const ARCHITECT_LOGIN = "hosseinqadiri", ARCHITECT_CITIZEN_ID = "HM-2000001", ARCHITECT_DATA_TOKEN = "[ARCHITECT-DATA-APPROVED: HM-2000001]";
export const HOLD_STATUS = "HOLD: ARCHITECT_DATA_ARBITRATION_REQUIRED", ARBITRATION_LABEL = "arbitration:architect-data-review", MANIFEST_MARKER = "<!-- METARANG-DATA-IMPACT-MANIFEST -->";
const EXCL_RE = /(?:^|\/)(?:tests?|__tests__|fixtures?|testdata|mocks?|data_sovereignty_gate\.py|data_impact_manifest\.py|data-sovereignty-guard\.js|governance-constitution\.json|CONSTITUTION\.md)(?:\/|$)|\.(?:test|spec)\.[a-z0-9]+$|(?:^|\/)test_[^/]+\.py$|_test\.(?:go|py)$/i;
const DATA_CLASSES = [
  ["ledger", /(?:^|\/)ledgers?\/.*\.json$/i], ["sql", /\.sql$/i],
  ["migration", /(?:^|\/)(?:migrations?|migrate)\//i], ["seeder", /(?:^|\/)(?:seeders?|seeds?)\/|seeder|(?:^|\/)seed[._]/i],
  ["schema_model", /\.prisma$|drizzle\.config\.|(?:^|\/)schema(?:\/[^/]+)?\.ts$|(?:^|\/)models\/[^/]+\.(?:php|go|py)$/i],
  ["cli_hook", /(?:^|\/)(?:app\/console\/commands|cmd|commands|cli)\/|(?:^|\/)scripts\/[^/]*(?:seed|migrat|backfill)/i],
];
const DATA01_RE = /\b(?:citizen_levels?|citizen_level|level_id|xp|points?|scores?|rgb_\w*|wallets?|\w*_balances?|balance|vod_\w*|vods|parcels?|digital_assets?|psc_\w*|psd_\w*|merkle_\w*|nfts?|entitlements?)\b/i;
const DATA02_RE = /\b(?:asset_valuations?|pricing_\w*|treasury_rates?|valuation_\w*|articles?|news|posts?|faqs?|questions?|answers?|products?|categories|events?|citizen_profiles?)\b/i;
const WRITE_RE = /\b(?:UPDATE\s+\S+\s+SET|INSERT\s+INTO|DELETE\s+FROM|TRUNCATE|REPLACE\s+INTO|UPSERT)\b|->(?:update|increment|decrement|insert|upsert|delete|forceDelete|truncate|create|save)\s*\(|\bDB::(?:table|statement|update|insert|delete)\b|::create\s*\(|\.(?:update|updateMany|upsert|create|createMany|delete|deleteMany|Save|Create|Updates?|UpdateColumn|Delete|Exec)\s*\(|\bdb\.(?:insert|update|delete)\s*\(/i;
const READ_ONLY_RE = /^\s*(?:SELECT\b|--|\/\/|\/\*|\*|#)/i;
const DDL_STRUCT_RE = /\bALTER\s+TABLE\b.*\bADD\s+(?:COLUMN\s+)?\b|\bCREATE\s+(?:UNIQUE\s+)?INDEX\b/i;
const DATA03_REQ_RE = /\b(?:CREATE\s+TABLE|DROP\s+TABLE|RENAME\s+TABLE|DROP\s+COLUMN|ALTER\s+COLUMN|MODIFY\s+COLUMN|TRUNCATE|DELETE\s+FROM)\b|\bALTER\s+TABLE\s+\S+\s+RENAME\b|Schema::(?:create|drop\w*|rename)\s*\(|->(?:dropColumn|renameColumn)\s*\(|->change\s*\(\)|^\s*model\s+\w+\s*\{|\b(?:pgTable|sqliteTable|mysqlTable|createTable|dropTable)\s*\(|\bAutoMigrate\s*\(|Migrator\(\)\.(?:CreateTable|DropTable|RenameTable|DropColumn|AlterColumn)\b/i;
const DATA03_DML_RE = /\b(?:INSERT\s+INTO|UPDATE\s+\S+\s+SET)\b/i;
const ADDITIVE_RE = /\bADD\s+(?:COLUMN\s+)?\w+|\bCREATE\s+(?:UNIQUE\s+)?INDEX\b|\$table->\w+\([^)]*\)->(?:nullable|default)\s*\(|\$table->index\s*\(/i;
const CREATE_TBL_RE = /\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`"'\w.]+)|Schema::create\(\s*['"]([^'"]+)['"]|^\s*model\s+(\w+)\s*\{|(?:pgTable|sqliteTable|mysqlTable)\(\s*['"]([^'"]+)['"]/gi;
const DROP_TBL_RE = /\b(?:DROP|RENAME)\s+TABLE\s+(?:IF\s+EXISTS\s+)?([`"'\w.]+)|\bALTER\s+TABLE\s+([`"'\w.]+)\s+RENAME\b|Schema::(?:drop\w*|rename)\(\s*['"]([^'"]+)['"]|dropTable\(\s*['"]([^'"]+)['"]/gi;
const ADD_COL_RE = /\bADD\s+(?:COLUMN\s+)?([`"'\w]+)|\$table->(?:string|text|integer|bigInteger|boolean|json|jsonb|timestamp|decimal|uuid|unsignedBigInteger)\(\s*['"]([^'"]+)['"]/gi;
const DROP_COL_RE = /\b(?:DROP|ALTER|MODIFY)\s+COLUMN\s+([`"'\w]+)|->(?:dropColumn|renameColumn)\(\s*['"]([^'"]+)['"]/gi;
const INS_RE = /\bINSERT\s+INTO\b|->(?:insert|create|upsert)\s*\(|\.(?:create|createMany|upsert)\s*\(/i;
const UPD_RE = /\bUPDATE\s+\S+\s+SET\b|->(?:update|increment|decrement|save)\s*\(|\.(?:update|updateMany|Updates?)\s*\(/i;
const DEL_RE = /\b(?:DELETE\s+FROM|TRUNCATE)\b|->(?:delete|forceDelete|truncate)\s*\(|\.(?:delete|deleteMany|Delete)\s*\(/i;
const cleanId = (s) => String(s || "").replace(/[`"'\[\]]/g, "").trim().toLowerCase();
const iterAdded = (f) => Array.isArray(f?.added_lines)
  ? f.added_lines.map((t, i) => [i + 1, String(t)])
  : String(f?.patch || "").split(/\r?\n/).reduce((acc, ln) => {
      if (ln.startsWith("@@")) { const m = ln.match(/\+(\d+)/); acc.cur = m ? Number(m[1]) : acc.cur; }
      else if (ln.startsWith("+") && !ln.startsWith("+++")) acc.out.push([acc.cur++, ln.slice(1)]);
      else if (!ln.startsWith("-")) acc.cur++;
      return acc;
    }, { out: [], cur: 0 }).out;
export function classifyDataFile(path) {
  const norm = String(path || "").replace(/\\/g, "/").replace(/^\.\//, "");
  if (!norm || EXCL_RE.test(norm)) return null;
  return (DATA_CLASSES.find(([, rx]) => rx.test(norm)) || [null])[0];
}
export function hasVerifiedArchitectApproval(reviews, headSha) {
  if (typeof headSha !== "string" || !headSha.trim() || !Array.isArray(reviews)) return false;
  const expectedSha = headSha.trim();
  return reviews.some((r) => {
    if (!r || typeof r !== "object") return false;
    const login = typeof r.author === "string" ? r.author : (typeof r.user?.login === "string" ? r.user.login : "");
    const isBot = String(r.user?.type || "").toLowerCase() === "bot";
    return !isBot && login.trim().toLowerCase() === ARCHITECT_LOGIN &&
      typeof r.state === "string" && r.state.trim().toUpperCase() === "APPROVED" &&
      typeof r.commit_id === "string" && r.commit_id.trim() === expectedSha &&
      typeof r.body === "string" && r.body.includes(ARCHITECT_DATA_TOKEN);
  });
}
export function scanDataSovereigntyPrFiles(files = [], reviews = [], headSha = "") {
  const vetoes = [], data03Reasons = [], additiveHits = [], dataFiles = new Set();
  for (const f of files || []) {
    const path = String(f?.filename || f?.path || ""), cls = classifyDataFile(path);
    if (!cls) continue;
    dataFiles.add(path);
    if (cls === "ledger") continue;
    for (const [lineno, text] of iterAdded(f)) {
      if (READ_ONLY_RE.test(text)) continue;
      const isWrite = WRITE_RE.test(text) && !DDL_STRUCT_RE.test(text);
      if (isWrite && DATA01_RE.test(text)) vetoes.push({ ruleCode: "DATA-01", file: path, line: lineno, message: "Forbidden citizen level/XP/digital asset mutation (GOV-DATA-14)." });
      if (isWrite && DATA02_RE.test(text)) vetoes.push({ ruleCode: "DATA-02", file: path, line: lineno, message: "Forbidden admin valuation or platform content mutation (GOV-DATA-14)." });
      const nn = /\bADD\s+(?:COLUMN\s+)?\w+.*\bNOT\s+NULL\b/i.test(text) && !/\bDEFAULT\b/i.test(text);
      if (DATA03_REQ_RE.test(text) || nn || (["sql", "migration", "seeder", "cli_hook"].includes(cls) && DATA03_DML_RE.test(text))) {
        data03Reasons.push({ file: path, line: lineno, excerpt: text.trim().slice(0, 120) });
      } else if (ADDITIVE_RE.test(text)) additiveHits.push(`${path}:${lineno}`);
    }
  }
  const architectApproved = hasVerifiedArchitectApproval(reviews, headSha);
  const data03Status = data03Reasons.length ? "REQUIRES_ARCHITECT_ARBITRATION" : (additiveHits.length ? "ADDITIVE_SAFE" : "NONE");
  const data03Blocked = data03Status === "REQUIRES_ARCHITECT_ARBITRATION" && !architectApproved;
  const vetoCodes = [...new Set([...vetoes.map((v) => v.ruleCode), ...(data03Blocked ? ["DATA-03"] : [])])].sort();
  return {
    lawId: "GOV-DATA-14", passed: !vetoes.length && !data03Blocked, blocked: Boolean(vetoes.length || data03Blocked),
    vetoCodes, vetoes, data03Status, data03Blocked, architectApproved,
    holdStatus: data03Blocked ? HOLD_STATUS : null, arbitrationLabel: data03Blocked ? ARBITRATION_LABEL : null,
    data03Reasons, additiveHits, dataFiles: [...dataFiles].sort(),
  };
}
export async function buildDataImpactManifest(files = [], affectedDownstream = []) {
  const tAdd = new Set(), tRem = new Set(), cAdd = new Set(), cDrop = new Set(), dFiles = new Set();
  let inserted = 0, updated = 0, deleted = 0, hasLoss = false;
  for (const f of files || []) {
    const path = String(f?.filename || f?.path || ""), cls = classifyDataFile(path);
    if (!cls) continue;
    dFiles.add(path);
    if (cls === "ledger") continue;
    for (const [, ln] of iterAdded(f)) {
      for (const m of ln.matchAll(CREATE_TBL_RE)) { const id = cleanId(m[1] || m[2] || m[3] || m[4]); if (id) tAdd.add(id); }
      for (const m of ln.matchAll(DROP_TBL_RE)) { const id = cleanId(m[1] || m[2] || m[3] || m[4]); if (id) tRem.add(id); if (/\bDROP\s+TABLE\b|Schema::drop|dropTable/i.test(ln)) hasLoss = true; }
      for (const m of ln.matchAll(DROP_COL_RE)) { const id = cleanId(m[1] || m[2]); if (id) cDrop.add(id); }
      for (const m of ln.matchAll(ADD_COL_RE)) { const id = cleanId(m[1] || m[2]); if (id) cAdd.add(id); }
      if (INS_RE.test(ln)) inserted++;
      if (UPD_RE.test(ln)) updated++;
      if (DEL_RE.test(ln)) { deleted++; hasLoss = true; }
    }
  }
  const rollback = (hasLoss || deleted) ? "irreversible_data_loss" : ((tRem.size || cDrop.size || updated) ? "requires_down_migration" : "reversible");
  const core = {
    affected_downstream_services: [...new Set(affectedDownstream || [])].sort(),
    central_rows_inserted_updated_deleted: { deleted, inserted, updated },
    columns_added_additive: [...cAdd].sort(), columns_dropped_or_altered: [...cDrop].sort(),
    data_files: [...dFiles].sort(), rollback_reversibility: rollback,
    tables_added: [...tAdd].sort(), tables_removed_or_renamed: [...tRem].sort(),
  };
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify(core)));
  const data_impact_digest = [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return { ...core, data_impact_digest };
}
export function renderDataImpactMarkdown(m) {
  const fmt = (a) => (a && a.length ? a.map((x) => `\`${x}\``).join(", ") : "_none_");
  const r = m.central_rows_inserted_updated_deleted;
  return [
    MANIFEST_MARKER, "### GOV-DATA-14 Post-Merge Central Data Impact Manifest (`DATA-04`)", "",
    "| Metric | Post-Merge Delta |", "| --- | --- |",
    `| Data / Schema Files | ${fmt(m.data_files)} |`, `| Tables Added | ${fmt(m.tables_added)} |`,
    `| Tables Removed / Renamed | ${fmt(m.tables_removed_or_renamed)} |`, `| Columns Added (Additive) | ${fmt(m.columns_added_additive)} |`,
    `| Columns Dropped / Altered | ${fmt(m.columns_dropped_or_altered)} |`,
    `| Central Rows (Ins / Upd / Del) | \`${r.inserted}\` / \`${r.updated}\` / \`${r.deleted}\` |`,
    `| Affected Downstream Services | ${fmt(m.affected_downstream_services)} |`,
    `| Rollback Reversibility | \`${m.rollback_reversibility}\` |`,
    `| Data-Impact Digest (SHA-256) | \`${String(m.data_impact_digest || "").slice(0, 16)}\` |`,
  ].join("\n");
}
export function buildDataSovereigntyAlertCard({ repoSlug, prNumber, prAuthor, prUrl, headSha, scan, manifest }) {
  const r = manifest?.central_rows_inserted_updated_deleted || { inserted: 0, updated: 0, deleted: 0 };
  return [
    `🛡️ هشدار حاکمیت داده GOV-DATA-14 — [مدیریت گیت](uid:1296860573)`,
    `مخزن: WORLD-OF-METARANG/${repoSlug} | PR #${prNumber} | نویسنده: @${prAuthor || "unknown"} | SHA: ${String(headSha || "").slice(0, 7)}`,
    `وضعیت: ${scan.holdStatus || "VETO (" + scan.vetoCodes.join(", ") + ")"}`,
    `جداول افزوده: ${(manifest?.tables_added || []).join(", ") || "—"} | حذف/تغییر نام: ${(manifest?.tables_removed_or_renamed || []).join(", ") || "—"}`,
    `ستون‌های حذفی/تغییری: ${(manifest?.columns_dropped_or_altered || []).join(", ") || "—"} | ردیف‌ها: ${r.inserted}/${r.updated}/${r.deleted}`,
    `رفع قفل DATA-03: ثبت APPROVED توسط hosseinqadiri روی همین head_sha با ${ARCHITECT_DATA_TOKEN} | ${prUrl}`,
  ].join("\n");
}
