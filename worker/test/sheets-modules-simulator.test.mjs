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
    const protections = [];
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
      getProtections: () => protections.slice(),
      protect: () => {
        const p = {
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
    ProtectionType: { SHEET: "SHEET" },
    DataValidationCriteria: { VALUE_IN_LIST: "VALUE_IN_LIST", VALUE_IN_RANGE: "VALUE_IN_RANGE" },
    flush: () => { flushCount += 1; },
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

  const sandbox = {
    SpreadsheetApp,
    UrlFetchApp,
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
  return { ctx, sheets, scriptProps, triggers, healthPosts, getFlushCount: () => flushCount, makeValidationRule };
}

describe("Declarative 10-Tab Apps Script Micro-Modules (Node vm SpreadsheetApp Simulator)", () => {
  it("enforces AE-MOD-01 (<= 140 LOC per .gs module) and zero hardcoded headers/repo counts", () => {
    for (const mf of MODULE_FILES) {
      const fp = path.join(MODULES_DIR, mf);
      assert.ok(fs.existsSync(fp), `Missing module ${mf}`);
      const content = fs.readFileSync(fp, "utf8");
      const loc = content.split(/\r?\n/).length;
      assert.ok(loc <= 140, `${mf} has ${loc} LOC (must be <= 140 LOC)`);
      assert.doesNotMatch(content, /\b(39|40|41)\s+repositor/i);
      assert.doesNotMatch(content, /\bconst\s+[A-Z0-9_]*HEADERS\s*=\s*\[/);
    }
  });

  it("syncs all 10 tabs, preserves P2:U social links, formulas, merged cells, and expands VALUE_IN_LIST & VALUE_IN_RANGE", () => {
    const contract = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/master-sheet-contract.json"), "utf8"));
    const discPayload = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "ledger/sheets/discussions_queue.json"), "utf8"));
    const firstCid = discPayload.rows[0][0];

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
            contract.tabs[0].headers,
            [firstCid, "", "", "", "", "", "", "", "", "", "", "", "", "", "", "https://linkedin.com/post/1", "https://medium.com/p/1", "https://instagram.com/p/1", "https://metarang.com/news/1", "https://youtube.com/watch?v=1", "https://uni.metarang.com/1", ""],
          ],
          maxCols: 22,
        },
        Issues_Queue: {
          values: [
            contract.tabs[2].headers,
            ["MR-DRAFT-LOCAL-01", "EP-01", "WORLD-OF-METARANG/task-hub", "devops", "L3", 500, "DRAFT", "DRAFT", "hosseinqadiri", "domain:devops", "HM-2000001", "", "Keep Draft", "", "v2.3.0", "", "sheet"],
          ],
          formulas: [
            new Array(17).fill(""),
            ["", "", "", "", "", "=500*1", "", "", "", "", "", "", "", "", "", "", ""],
          ],
          validations: [
            new Array(17).fill(null),
            [null, null, listRule, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
          ],
          maxCols: 17,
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
    assert.equal(summary.total_tabs, 10);
    assert.equal(summary.ok_tabs, 10);
    assert.equal(env.getFlushCount(), 10);

    // Verify P2:U preserved on Discussions_Queue
    const dq = env.sheets.get("Discussions_Queue");
    assert.equal(dq.grid[1][15], "https://linkedin.com/post/1");
    assert.equal(dq.grid[1][20], "https://uni.metarang.com/1");

    // Verify Dashboard_Summary updated dynamic N, kept formula, skipped merged cell
    const ds = env.sheets.get("Dashboard_Summary");
    assert.equal(ds.grid[1][1], 41);
    assert.equal(ds.grid[2][1], "=COUNTA(A:A)");
    assert.equal(ds.grid[3][1], "MERGED_BANNER");

    // Verify Issues_Queue expanded VALUE_IN_LIST dynamically to all 41 repos & kept DRAFT/formula
    const iq = env.sheets.get("Issues_Queue");
    assert.equal(iq.grid[1][5], "=500*1");
    assert.ok(iq.dvs[1][2].getCriteriaValues()[0].includes("WORLD-OF-METARANG/multiverse-foundation"));

    // Verify Tabs 7..10 created with live compiled rows
    assert.equal(env.sheets.get("Contributors_Master").grid.length, 27);
    assert.equal(env.sheets.get("Forensic_Bugs_Tracker").grid.length, 206);
    assert.equal(env.sheets.get("Historical_Tasks_Catalog").grid.length, 1677);
    assert.equal(env.sheets.get("Core_Algorithms_Registry").grid.length, 66);

    // Second run with same SHA-256 digests skips all 10 tabs cleanly
    const second = env.ctx.syncAllMasterTabsDeclarative(false);
    assert.equal(second.ok, true);
    assert.equal(second.results.filter((r) => r.skipped).length, 10);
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
    assert.equal(lockRes.lockedCount, 10);
    const dqProt = env.sheets.get("Discussions_Queue").protections[0];
    assert.equal(dqProt.unprotectedRanges[0].a1, "P2:U20");
    const editors = dqProt.getEditors().map((e) => e.getEmail());
    assert.deepEqual(editors.sort(), [
      "metarang-sheets-sa@metarang.iam.gserviceaccount.com",
      "qzparadise.ir@gmail.com",
    ]);

    const runRes = env.ctx.syncAllMasterTabsDeclarative(true);
    assert.equal(runRes.ok, false);
    assert.equal(runRes.status, "DEGRADED");
    assert.equal(runRes.ok_tabs, 9);
    assert.equal(runRes.failed_tabs.length, 1);
    assert.equal(runRes.failed_tabs[0].tab, "Repo_Registry");
    assert.equal(env.healthPosts.length, 1);
    assert.equal(env.healthPosts[0].payload.status, "DEGRADED");

    const trig = env.ctx.installTenMinuteMasterSheetTrigger();
    assert.equal(trig.ok, true);
    assert.equal(trig.handler, "syncAllMasterTabsDeclarative");
  });
});
