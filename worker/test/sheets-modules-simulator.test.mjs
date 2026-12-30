import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");
const MODULES_DIR = path.join(HUB_ROOT, "scripts", "sheets-modules");

const MODULE_FILES = [
  "00_ContractAndDigest.gs",
  "01_SecurityAndLocks.gs",
  "02_ValidationAndFormulas.gs",
  "03_DeclarativeTabExecutor.gs",
  "04_OrchestratorAndHealth.gs",
  "05_ControlMenuAndPublish.gs",
  "06_DispatchAndWebhookBridge.gs",
  "06_WaveMergeBootstrap.gs",
  "07_WaveMergeDispatcher.gs",
];

function createFakeSpreadsheetEnv({
  actorEmail = "qzparadise.ir@gmail.com",
  scriptPropsInit = {},
  initialSheets = {},
  failOnSheet = null,
} = {}) {
  const scriptProps = new Map(Object.entries(scriptPropsInit));
  const sheets = new Map();
  const triggers = [];
  const healthPosts = [];
  const menuItems = [];
  const workerPosts = [];
  let flushCount = 0;

  function makeValidationRule(type, values, allowInvalid = false, helpText = "") {
    return {
      getCriteriaType: () => type,
      getCriteriaValues: () => values,
      getAllowInvalid: () => allowInvalid,
      getHelpText: () => helpText,
    };
  }

  function makeSheet(name, spec = {}) {
    const grid = (spec.values || []).map((r) => r.slice());
    const formulas = (spec.formulas || []).map((r) => r.slice());
    const dvs = (spec.validations || []).map((r) => r.slice());
    const mergedRanges = (spec.merged || []).map((m) => ({
      getRow: () => m.row,
      getColumn: () => m.col,
      getNumRows: () => m.numRows,
      getNumColumns: () => m.numCols,
    }));
    const protections = (spec.rangeProtections || []).map((desc) => {
      const rp = {
        type: "RANGE",
        description: desc,
        canEdit: () => true,
        remove() {
          const idx = protections.indexOf(rp);
          if (idx >= 0) protections.splice(idx, 1);
        },
      };
      return rp;
    });
    let maxRows = Math.max(grid.length, spec.maxRows || 20);
    let maxCols = Math.max(grid.reduce((a, r) => Math.max(a, r.length), 0), spec.maxCols || 10);

    const ensureCell = (r0, c0) => {
      while (grid.length <= r0) grid.push([]);
      while (formulas.length <= r0) formulas.push([]);
      while (dvs.length <= r0) dvs.push([]);
      while (grid[r0].length <= c0) grid[r0].push("");
      while (formulas[r0].length <= c0) formulas[r0].push("");
      while (dvs[r0].length <= c0) dvs[r0].push(null);
      maxRows = Math.max(maxRows, r0 + 1);
      maxCols = Math.max(maxCols, c0 + 1);
    };

    const sheetObj = {
      name,
      grid,
      formulas,
      dvs,
      protections,
      getName: () => name,
      getLastRow: () => grid.length,
      getLastColumn: () => grid.reduce((a, r) => Math.max(a, r.length), 0),
      getMaxRows: () => maxRows,
      getMaxColumns: () => maxCols,
      insertRowsAfter: (_after, count) => { maxRows += count; },
      insertColumnsAfter: (_after, count) => { maxCols += count; },
      getProtections: (ptype) => protections.filter((p) => !ptype || (p.type || "SHEET") === ptype),
      getDataRange: () => sheetObj.getRange(1, 1, Math.max(grid.length, 1), Math.max(sheetObj.getLastColumn(), 1)),
      protect: () => {
        const p = {
          type: "SHEET",
          description: "",
          unprotectedRanges: [],
          editors: [{ getEmail: () => "stale-human@example.com" }],
          domainEdit: true,
          canEdit: () => true,
          setDescription(d) { this.description = d; return this; },
          setUnprotectedRanges(rs) { this.unprotectedRanges = rs; return this; },
          getEditors() { return this.editors.slice(); },
          removeEditors(rem) {
            const drop = new Set(rem.map((u) => u.getEmail()));
            this.editors = this.editors.filter((u) => !drop.has(u.getEmail()));
          },
          addEditor(em) {
            if (!this.editors.some((u) => u.getEmail() === em)) this.editors.push({ getEmail: () => em });
          },
          canDomainEdit: () => true,
          setDomainEdit(flag) { this.domainEdit = flag; },
          remove() {
            const idx = protections.indexOf(p);
            if (idx >= 0) protections.splice(idx, 1);
          },
        };
        protections.push(p);
        return p;
      },
      getRange: (r1, c1, nr = 1, nc = 1) => {
        if (typeof r1 === "string") {
          return { a1: r1, getSheet: () => sheetObj, getRow: () => 2, getColumn: () => 16, getNumRows: () => maxRows - 1, getNumColumns: () => 6 };
        }
        return {
          getSheet: () => sheetObj,
          getRow: () => r1,
          getColumn: () => c1,
          getNumRows: () => nr,
          getNumColumns: () => nc,
          getMergedRanges: () => mergedRanges,
          getValues: () => {
            const out = [];
            for (let r = 0; r < nr; r++) {
              const row = [];
              for (let c = 0; c < nc; c++) {
                ensureCell(r1 - 1 + r, c1 - 1 + c);
                row.push(grid[r1 - 1 + r][c1 - 1 + c]);
              }
              out.push(row);
            }
            return out;
          },
          getFormulas: () => {
            const out = [];
            for (let r = 0; r < nr; r++) {
              const row = [];
              for (let c = 0; c < nc; c++) {
                ensureCell(r1 - 1 + r, c1 - 1 + c);
                row.push(formulas[r1 - 1 + r][c1 - 1 + c] || "");
              }
              out.push(row);
            }
            return out;
          },
          getDataValidations: () => {
            const out = [];
            for (let r = 0; r < nr; r++) {
              const row = [];
              for (let c = 0; c < nc; c++) {
                ensureCell(r1 - 1 + r, c1 - 1 + c);
                row.push(dvs[r1 - 1 + r][c1 - 1 + c] || null);
              }
              out.push(row);
            }
            return out;
          },
          setDataValidation: (rule) => {
            for (let r = 0; r < nr; r++) {
              for (let c = 0; c < nc; c++) {
                ensureCell(r1 - 1 + r, c1 - 1 + c);
                dvs[r1 - 1 + r][c1 - 1 + c] = rule;
              }
            }
          },
          getValue: () => {
            ensureCell(r1 - 1, c1 - 1);
            return grid[r1 - 1][c1 - 1];
          },
          setValue: (val) => {
            ensureCell(r1 - 1, c1 - 1);
            grid[r1 - 1][c1 - 1] = val;
          },
          setValues: (vals2d) => {
            if (failOnSheet && name === failOnSheet) {
              throw new Error(`HTTP 403 simulated protected range on ${name}`);
            }
            for (let r = 0; r < vals2d.length; r++) {
              for (let c = 0; c < vals2d[r].length; c++) {
                ensureCell(r1 - 1 + r, c1 - 1 + c);
                const val = vals2d[r][c];
                grid[r1 - 1 + r][c1 - 1 + c] = val;
                if (typeof val === "string" && val.startsWith("=")) formulas[r1 - 1 + r][c1 - 1 + c] = val;
              }
            }
          },
          clearContent: () => {
            for (let r = 0; r < nr; r++) {
              for (let c = 0; c < nc; c++) {
                if (grid[r1 - 1 + r]) grid[r1 - 1 + r][c1 - 1 + c] = "";
              }
            }
          },
        };
      },
    };
    sheets.set(name, sheetObj);
    return sheetObj;
  }

  for (const [k, v] of Object.entries(initialSheets)) makeSheet(k, v);

  const SpreadsheetApp = {
    ProtectionType: { SHEET: "SHEET", RANGE: "RANGE" },
    DataValidationCriteria: { VALUE_IN_LIST: "VALUE_IN_LIST", VALUE_IN_RANGE: "VALUE_IN_RANGE" },
    flush: () => { flushCount += 1; },
    getUi: () => ({
      createMenu: (title) => {
        const menu = {
          title,
          addItem(label, fn) { menuItems.push({ label, fn }); return menu; },
          addSeparator() { return menu; },
          addToUi() { return menu; },
        };
        return menu;
      },
      alert: () => {},
    }),
    getActiveSpreadsheet: () => ({
      getSheetByName: (n) => sheets.get(n) || null,
      insertSheet: (n) => makeSheet(n),
    }),
    newDataValidation: () => {
      let type = null;
      let values = [];
      let allowInvalid = false;
      let helpText = "";
      const builder = {
        requireValueInList(list, showDropdown = true) { type = "VALUE_IN_LIST"; values = [list, showDropdown]; return builder; },
        requireValueInRange(range, showDropdown = true) { type = "VALUE_IN_RANGE"; values = [range, showDropdown]; return builder; },
        setAllowInvalid(flag) { allowInvalid = flag; return builder; },
        setHelpText(txt) { helpText = txt; return builder; },
        build: () => makeValidationRule(type, values, allowInvalid, helpText),
      };
      return builder;
    },
  };

  const UrlFetchApp = {
    fetch: (url, opts = {}) => {
      const u = String(url);
      if (u.includes("/api/sheets-health")) {
        healthPosts.push({ url: u, headers: opts.headers, payload: JSON.parse(opts.payload) });
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ ok: true }) };
      }
      if (u.includes("/api/publish-hub-issue")) {
        workerPosts.push({ url: u, payload: JSON.parse(opts.payload) });
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ hub_issue_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/999" }) };
      }
      if (u.includes("/api/dispatch-task")) {
        workerPosts.push({ url: u, payload: JSON.parse(opts.payload) });
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ target_issue_url: "https://github.com/WORLD-OF-METARANG/web-nextjs/issues/10" }) };
      }
      if (u.includes("/api/sync-templates")) {
        workerPosts.push({ url: u, payload: JSON.parse(opts.payload) });
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ ok: true }) };
      }
      if (u.includes("/api/sheets-merge-dispatch")) {
        workerPosts.push({ url: u, headers: opts.headers, payload: JSON.parse(opts.payload) });
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ ok: true, merge_commit_sha: "deadbeef1234567890abcdef1234567890abcdef", merged_at_utc: "2026-12-26T22:00:00Z", quorum: "5/5" }) };
      }
      if (u.includes("/commits/main")) {
        return { getResponseCode: () => 200, getContentText: () => JSON.stringify({ sha: "a".repeat(40) }) };
      }
      const m = u.match(/raw\.githubusercontent\.com\/WORLD-OF-METARANG\/task-hub\/[^/]+\/([^?]+)/);
      if (m) {
        const fp = path.join(HUB_ROOT, m[1]);
        if (fs.existsSync(fp)) {
          return { getResponseCode: () => 200, getContentText: () => fs.readFileSync(fp, "utf8") };
        }
      }
      return { getResponseCode: () => 404, getContentText: () => "Not Found" };
    },
  };

  const ContentService = {
    MimeType: { JSON: "application/json" },
    createTextOutput: (txt) => ({
      text: txt,
      setMimeType() { return this; },
      getContent: () => txt,
    }),
  };

  const sandbox = {
    SpreadsheetApp,
    UrlFetchApp,
    ContentService,
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    Utilities: {
      sleep: () => {},
      newBlob: (s) => ({ getBytes: () => Array.from(Buffer.from(String(s), "utf8"), (b) => (b > 127 ? b - 256 : b)) }),
      computeHmacSha256Signature: (msgBytes) => msgBytes.slice(0, 32).concat(new Array(Math.max(0, 32 - msgBytes.length)).fill(-5)),
    },
    PropertiesService: {
      getScriptProperties: () => ({
        getProperty: (k) => (scriptProps.has(k) ? scriptProps.get(k) : null),
        setProperty: (k, v) => { scriptProps.set(k, String(v)); },
      }),
    },
    Session: {
      getActiveUser: () => ({ getEmail: () => actorEmail }),
      getEffectiveUser: () => ({ getEmail: () => actorEmail }),
    },
    ScriptApp: {
      getProjectTriggers: () => triggers.slice(),
      deleteTrigger: (t) => { const idx = triggers.indexOf(t); if (idx >= 0) triggers.splice(idx, 1); },
      newTrigger: (fn) => ({
        forSpreadsheet: (sid) => ({
          onEdit: () => ({
            create: () => {
              const t = { getHandlerFunction: () => fn, sid, getUniqueId: () => `trig-${triggers.length + 1}` };
              triggers.push(t);
              return t;
            },
          }),
        }),
        timeBased: () => ({
          everyMinutes: (m) => ({
            create: () => {
              const t = { getHandlerFunction: () => fn, interval: m, getUniqueId: () => `trig-${triggers.length + 1}` };
              triggers.push(t);
              return t;
            },
          }),
        }),
      }),
    },
    console,
    Date,
    Math,
    JSON,
    RegExp,
    Array,
    Object,
    String,
    Number,
    Boolean,
    Error,
  };

  const ctx = vm.createContext(sandbox);
  for (const mf of MODULE_FILES) {
    const code = fs.readFileSync(path.join(MODULES_DIR, mf), "utf8");
    vm.runInContext(code, ctx, { filename: mf });
  }
  return { ctx, sheets, scriptProps, triggers, healthPosts, menuItems, workerPosts, getFlushCount: () => flushCount, makeValidationRule };
}

describe("Declarative 12-Tab Apps Script Micro-Modules (Node vm SpreadsheetApp Simulator)", () => {
  it("enforces AE-MOD-01 (<= 135 LOC per .gs module) and zero hardcoded headers/repo counts", () => {
    for (const mf of MODULE_FILES) {
      const fp = path.join(MODULES_DIR, mf);
      assert.ok(fs.existsSync(fp), `Missing module ${mf}`);
      const content = fs.readFileSync(fp, "utf8");
      const loc = content.split(/\r?\n/).length;
      assert.ok(loc <= 135, `${mf} has ${loc} LOC (must be <= 135 LOC)`);
      assert.doesNotMatch(content, /\b(39|40|41)\s+repositor/i);
      assert.doesNotMatch(content, /\bconst\s+[A-Z0-9_]*HEADERS\s*=\s*\[/);
    }
  });

  it("syncs all 12 tabs, preserves P2:U social links, formulas, merged cells, and expands VALUE_IN_LIST & VALUE_IN_RANGE", () => {
    const contract = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/master-sheet-contract.json"), "utf8"));
    const discHeaders = contract.tabs.find((t) => t.sheet_name === "Discussions_Queue").headers;
    const issHeaders = contract.tabs.find((t) => t.sheet_name === "Issues_Queue").headers;
    const discPayload = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "ledger/sheets/discussions_queue.json"), "utf8"));
    const firstCid = discPayload.rows[1][0];

    const listRule = {
      getCriteriaType: () => "VALUE_IN_LIST",
      getCriteriaValues: () => [["WORLD-OF-METARANG/task-hub", "WORLD-OF-METARANG/web-nextjs"], true],
      getAllowInvalid: () => false,
      getHelpText: () => "Active org repo",
    };

    const env = createFakeSpreadsheetEnv({
      scriptPropsInit: {
        OWNER_EMAIL: "qzparadise.ir@gmail.com",
        SERVICE_ACCOUNT_EMAIL: "metarang-sheets-sa@metarang.iam.gserviceaccount.com",
      },
      initialSheets: {
        Discussions_Queue: {
          values: [
            discHeaders,
            [firstCid, "", "", "", "", "", "", "", "", "", "", "", "", "", "", "https://linkedin.com/post/1", "https://medium.com/p/1", "https://instagram.com/p/1", "https://metarang.com/news/1", "https://youtube.com/watch?v=1", "https://uni.metarang.com/1", ""],
          ],
          maxCols: 22,
        },
        Issues_Queue: {
          values: [
            issHeaders,
            issHeaders.map((h) => ({ task_uid: "MR-DRAFT-LOCAL-01", epic_uid: "EP-01", target_repo: "WORLD-OF-METARANG/task-hub", science_branch: "devops", tier: "L3", base_score: 500, hub_status: "DRAFT", dispatch_status: "DRAFT", assignee_github: "hosseinqadiri", domain: "domain:devops", citizen_id: "HM-2000001", title: "Keep Draft", template_version: "v2.3.0", source: "sheet" }[h] ?? "")),
          ],
          formulas: [
            new Array(issHeaders.length).fill(""),
            issHeaders.map((h) => (h === "base_score" ? "=500*1" : "")),
          ],
          validations: [
            new Array(issHeaders.length).fill(null),
            issHeaders.map((h) => (h === "target_repo" ? listRule : null)),
          ],
          maxCols: issHeaders.length,
        },
        Dashboard_Summary: {
          values: [
            ["metric_key", "metric_value", "notes"],
            ["total_repositories", 0, "old note"],
            ["verified_completions", "=COUNTA(A:A)", "formula preserved"],
            ["total_tasks", "MERGED_BANNER", "skip merged"],
          ],
          formulas: [
            ["", "", ""],
            ["", "", ""],
            ["", "=COUNTA(A:A)", ""],
            ["", "", ""],
          ],
          merged: [{ row: 4, col: 2, numRows: 1, numCols: 2 }],
          maxCols: 3,
        },
      },
    });

    const summary = env.ctx.syncAllMasterTabsDeclarative(false);
    assert.equal(summary.ok, true);
    assert.equal(summary.total_tabs, 17);
    assert.equal(summary.ok_tabs, 17);
    assert.equal(env.getFlushCount(), 17);
    const efl = env.sheets.get("Execution_Failures_Ledger");
    assert.ok(efl.grid.length >= 17); // INC-27 parity (header + monitor + >=15 failure rows)
    assert.ok(efl.grid.some((r) => r[17] === "INC-27"), "Expected INC-27 linked_guardrail_id row in Execution_Failures_Ledger");
    assert.ok(efl.grid.some((r) => r[17] === "INC-28"), "Expected INC-28 linked_guardrail_id row in Execution_Failures_Ledger");
    assert.ok(efl.grid.some((r) => r[17] === "INC-29"), "Expected INC-29 linked_guardrail_id row in Execution_Failures_Ledger");

    // Verify P2:U preserved on Discussions_Queue
    const dq = env.sheets.get("Discussions_Queue");
    assert.equal(dq.grid[2][15], "https://linkedin.com/post/1");
    assert.equal(dq.grid[2][20], "https://uni.metarang.com/1");

    // Verify Dashboard_Summary updated dynamic N, kept formula, skipped merged cell
    const ds = env.sheets.get("Dashboard_Summary");
    assert.equal(ds.grid[1][1], "=IFERROR(Repo_Registry!B2,0)");
    assert.equal(ds.grid[2][1], "=COUNTA(A:A)");
    assert.equal(ds.grid[3][1], "MERGED_BANNER");

    // Verify Issues_Queue expanded VALUE_IN_LIST dynamically to all 41 repos & kept DRAFT/formula
    const iq = env.sheets.get("Issues_Queue");
    assert.equal(iq.grid[1][issHeaders.indexOf("base_score")], "=500*1");
    assert.ok(iq.dvs[1][issHeaders.indexOf("target_repo")].getCriteriaValues()[0].includes("WORLD-OF-METARANG/multiverse-foundation"));

    // Verify Remediation_Waves, Inquiry_Prompt_Bench, DAO_Prompt_Votes, and Tabs 8..16 created with live compiled rows
    assert.ok(env.sheets.get("Remediation_Waves").grid.length >= 10);
    assert.ok(env.sheets.get("Inquiry_Prompt_Bench").grid.length >= 10);
    assert.equal(env.sheets.get("DAO_Prompt_Votes").grid.length, JSON.parse(fs.readFileSync(new URL("../../ledger/sheets/dao_prompt_votes.json", import.meta.url), "utf8")).row_count + 1);
    assert.ok(env.sheets.get("Contributors_Master").grid.length >= 28);
    assert.equal(env.sheets.get("Forensic_Bugs_Tracker").grid.length, JSON.parse(fs.readFileSync(new URL("../../ledger/sheets/forensic_bugs_tracker.json", import.meta.url), "utf8")).row_count + 1);
    assert.equal(env.sheets.get("Historical_Tasks_Catalog").grid.length, 1678);
    const carDoc = JSON.parse(fs.readFileSync(new URL("../../ledger/sheets/core_algorithms_registry.json", import.meta.url), "utf8"));
    assert.equal(carDoc.col_count, 18);
    assert.equal(env.sheets.get("Core_Algorithms_Registry").grid.length, carDoc.row_count + 1);
    assert.equal(env.sheets.get("Core_Algorithms_Registry").grid[0].length, 18);
    const rwDoc = JSON.parse(fs.readFileSync(new URL("../../ledger/sheets/remediation_waves.json", import.meta.url), "utf8"));
    assert.match(String(rwDoc.rows[1][1]), /^=IF\(A3="",/);
    assert.match(String(rwDoc.rows[1][2]), /^=IF\(E3="","",LET\(/);
    assert.ok(env.sheets.get("Template_Schema").grid.length >= 64);
    assert.equal(env.sheets.get("Master_Task_Backlog").grid.length, 201);
    assert.equal(env.sheets.get("Automations_Registry").grid.length, 87);

    // Verify remoteBootstrapWaveMerge and handleRemediationWaveEditTrigger
    const boot = env.ctx.remoteBootstrapWaveMerge("mock-sheet-id", "mock-hmac", "https://worker.metarang.com");
    assert.equal(boot.ok, true);
    assert.equal(boot.triggerInstalled, true);
    const rw = env.sheets.get("Remediation_Waves");
    rw.getRange(3, 13).setValue("https://github.com/WORLD-OF-METARANG/sso-core/pull/77");
    rw.getRange(3, 14).setValue("a".repeat(40));
    rw.getRange(3, 15).setValue("READY_TO_MERGE");
    rw.getRange(3, 16).setValue(true);
    const mRes = env.ctx.handleRemediationWaveEditTrigger({ range: rw.getRange(3, 16), value: "TRUE" });
    assert.equal(mRes.ok, true);
    assert.equal(rw.grid[2][14], "MERGED");
    assert.equal(rw.grid[2][15], false);
    assert.match(String(rw.grid[2][16]), /^MERGED @ .*squash_sha=deadbeef/);

    // Second run with same SHA-256 digests skips all 16 tabs cleanly
    const second = env.ctx.syncAllMasterTabsDeclarative(false);
    assert.equal(second.ok, true);
    assert.equal(second.results.filter((r) => r.skipped).length, 17);
  });

  it("enforces Dual-Whitelist protection (owner + SA) and reports per-tab failures to /api/sheets-health", () => {
    const env = createFakeSpreadsheetEnv({
      scriptPropsInit: {
        OWNER_EMAIL: "qzparadise.ir@gmail.com",
        SERVICE_ACCOUNT_EMAIL: "metarang-sheets-sa@metarang.iam.gserviceaccount.com",
        BALE_SHEETS_HEALTH_URL: "https://router.metarang.com/api/sheets-health",
        BALE_SHEETS_HEALTH_TOKEN: "test-token",
      },
      failOnSheet: "Repo_Registry",
    });

    const lockRes = env.ctx.authorizeServiceAccountAndLockAllTabs();
    assert.equal(lockRes.ok, true);
    assert.equal(lockRes.lockedCount, 17);
    const dqProt = env.sheets.get("Discussions_Queue").protections[0];
    assert.equal(dqProt.unprotectedRanges[0].a1, "P3:U20");
    const editors = dqProt.getEditors().map((e) => e.getEmail());
    assert.deepEqual(editors.sort(), [
      "metarang-sheets-sa@metarang.iam.gserviceaccount.com",
      "qzparadise.ir@gmail.com",
    ]);

    const runRes = env.ctx.syncAllMasterTabsDeclarative(true);
    assert.equal(runRes.ok, false);
    assert.equal(runRes.status, "DEGRADED");
    assert.equal(runRes.ok_tabs, 16);
    assert.equal(runRes.failed_tabs.length, 1);
    assert.equal(runRes.failed_tabs[0].tab, "Repo_Registry");
    assert.equal(env.healthPosts.length, 1);
    assert.equal(env.healthPosts[0].payload.status, "DEGRADED");

    const trig = env.ctx.installTenMinuteMasterSheetTrigger();
    assert.equal(trig.ok, true);
    assert.equal(trig.handler, "syncAllMasterTabsDeclarative");
  });

  it("verifies Phase 1 Step 4 refinements: quoted Dual-Whitelist + RANGE lock cleanup, non-repo enum/range coercion, A..C metric scan, placeholder upgrade, and modules 05/06", () => {
    const envMissingSa = createFakeSpreadsheetEnv({
      scriptPropsInit: { OWNER_EMAIL: "qzparadise.ir@gmail.com" },
    });
    assert.throws(
      () => envMissingSa.ctx.authorizeServiceAccountAndLockAllTabs(),
      /both OWNER_EMAIL and SERVICE_ACCOUNT_EMAIL/i
    );

    const discPayload = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "ledger/sheets/discussions_queue.json"), "utf8"));
    const contract = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/master-sheet-contract.json"), "utf8"));
    const discHeaders = contract.tabs.find((t) => t.sheet_name === "Discussions_Queue").headers;
    const firstCid = discPayload.rows[1][0];

    const enumRule = {
      getCriteriaType: () => "VALUE_IN_LIST",
      getCriteriaValues: () => [["READY_FOR_HUB", "IN_HUB", "COMPLETED"], true],
      getAllowInvalid: () => false,
      getHelpText: () => "Hub status enum",
    };

    const env = createFakeSpreadsheetEnv({
      scriptPropsInit: {
        OWNER_EMAIL: ' "QZPARADISE.IR@GMAIL.COM" ',
        SERVICE_ACCOUNT_EMAIL: " 'metarang-sheets-sa@metarang.iam.gserviceaccount.com' ",
        WORKER_BASE_URL: "https://worker.metarang.com/",
        WORKER_API_KEY: "secret-key-123",
      },
      initialSheets: {
        Discussions_Queue: {
          values: [
            discHeaders,
            [firstCid, "", "", "", "", "", "", "", "", "", "", "", "", "", "", "AWAITING_10MIN_GITHUB_PUBLISH", "https://medium.com/keep", "", "", "", "", ""],
          ],
          rangeProtections: ["Legacy stale range lock"],
          maxCols: 22,
        },
        Dashboard_Summary: {
          values: [
            ["section", "metric_key", "metric_value", "notes"],
            ["ORG", "total_repositories", 0, "old"],
          ],
          maxCols: 4,
        },
        Issues_Queue: {
          values: [
            ["task_uid", "target_repo", "hub_status", "dispatch_status", "depends_on", "hub_issue_url", "target_issue_url", "error_log"],
            ["MR-T1", "web-nextjs", "READY_FOR_HUB", "APPROVED_TO_PUBLISH", "NONE", "", "", ""],
            ["MR-T2", "web-nextjs", "BLOCKED", "HOLD", "MR-T1", "", "", ""],
          ],
          maxCols: 8,
        },
        Enum_Ref: {
          values: [["Alpha"], ["Beta"]],
          maxCols: 1,
        },
      },
    });

    // 1. Dual-Whitelist strips quotes/whitespace and removes stale RANGE protections
    const lockRes = env.ctx.authorizeServiceAccountAndLockAllTabs();
    assert.equal(lockRes.ok, true);
    const dq = env.sheets.get("Discussions_Queue");
    assert.equal(dq.protections.filter((p) => p.type === "RANGE").length, 0);
    assert.equal(dq.protections.filter((p) => p.type === "SHEET").length, 1);

    // 2. Non-repo VALUE_IN_LIST coercion works even when activeRepos is empty, and VALUE_IN_RANGE reads srcRange.getValues()
    const iq = env.sheets.get("Issues_Queue");
    assert.equal(env.ctx.coerceCellWithValidation_(iq, 2, 3, "in_hub", "", enumRule, [], null), "IN_HUB");
    const rangeRule = env.makeValidationRule("VALUE_IN_RANGE", [env.sheets.get("Enum_Ref").getRange(1, 1, 2, 1), true], false);
    assert.equal(env.ctx.coerceCellWithValidation_(iq, 2, 3, "beta", "", rangeRule, [], null), "Beta");

    // 3. AWAITING_10MIN_GITHUB_PUBLISH upgrades while real URL is preserved; Dashboard scans col B -> writes col C
    const syncRes = env.ctx.syncAllMasterTabsDeclarative(true);
    assert.equal(syncRes.ok, true);
    assert.notEqual(dq.grid[2][15], "AWAITING_10MIN_GITHUB_PUBLISH");
    assert.equal(dq.grid[2][16], "https://medium.com/keep");
    assert.equal(env.sheets.get("Dashboard_Summary").grid[1][2], "=IFERROR(Repo_Registry!B2,0)");

    // 4. Modules 05 & 06: onOpen menu, publishReadyTasks, dispatchDueTasks, and doPost cascade unlock
    env.ctx.onOpen();
    assert.ok(env.menuItems.length >= 6);
    const pub = env.ctx.publishReadyTasks();
    assert.equal(pub.published, 1);
    const disp = env.ctx.dispatchDueTasks();
    assert.equal(disp.dispatched, 1);
    const postOut = JSON.parse(
      env.ctx.doPost({ postData: { contents: JSON.stringify({ api_key: "secret-key-123", task_uid: "MR-T1", hub_status: "COMPLETED" }) } }).getContent()
    );
    assert.equal(postOut.ok, true);
    assert.deepEqual(postOut.unlocked_downstream, ["MR-T2"]);

    // 5. Step 4B: Contributors_Master 19-column Option A/B schema syncs cleanly inside Node vm SpreadsheetApp
    const cm = env.sheets.get("Contributors_Master");
    assert.ok(cm, "Contributors_Master sheet must be synced by declarative orchestrator");
    assert.equal(cm.grid[0].length, 19);
    assert.equal(cm.grid[0][6], "live_tasks_count");
    assert.equal(cm.grid[0][7], "live_prs_count");
    assert.equal(cm.grid[0][9], "kpi_type");
    assert.equal(cm.grid[0][10], "kpi_score_100");
    assert.ok(cm.grid.length >= 27, "Expected header + 26 contributor rows");
    for (let r = 2; r < cm.grid.length; r++) {
      assert.ok(
        /^(AI-KPI|Hist-KPI)$/.test(String(cm.grid[r][9])) ||
          /^=IF\(D\d+="","","(AI-KPI|Hist-KPI) \| AllTimeTasks="&\(G\d+\+I\d+\)\)$/.test(String(cm.grid[r][9])),
        `Row ${r} must use AI-KPI or Hist-KPI, got ${cm.grid[r][9]}`
      );
      assert.ok(Number(cm.grid[r][10]) >= 35.0, `Row ${r} KPI must never be 0.0, got ${cm.grid[r][10]}`);
    }

    // 6. Wave B (AE-MOD-01 / GAP-GOV-014): Legacy apps-script/Code.gs is a <= 30 LOC delegation stub
    const legacyStubPath = path.resolve(HUB_ROOT, "apps-script", "Code.gs");
    const legacyStubSrc = fs.readFileSync(legacyStubPath, "utf8");
    const legacyLoc = legacyStubSrc.split(/\r?\n/).length;
    assert.ok(legacyLoc <= 30, `apps-script/Code.gs must be <= 30 LOC stub (got ${legacyLoc})`);
  });
});
