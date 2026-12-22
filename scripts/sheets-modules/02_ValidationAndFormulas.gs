/**
 * Module 02 — Formula Preservation, Merged-Cell Guard & Dynamic DataValidation Expansion.
 * Expands BOTH VALUE_IN_LIST and VALUE_IN_RANGE repo dropdowns dynamically from manifest.
 */

function ensureSheetCapacity_(sheet, minRows, minCols) {
  if (sheet.getMaxColumns() < minCols) {
    sheet.insertColumnsAfter(sheet.getMaxColumns(), minCols - sheet.getMaxColumns());
  }
  if (sheet.getMaxRows() < minRows) {
    sheet.insertRowsAfter(sheet.getMaxRows(), minRows - sheet.getMaxRows());
  }
}

function preserveFormulasInMatrix_(values2d, formulas2d) {
  const out = [];
  for (let r = 0; r < values2d.length; r++) {
    const rowOut = values2d[r].slice();
    const fRow = formulas2d && formulas2d[r] ? formulas2d[r] : [];
    for (let c = 0; c < rowOut.length; c++) {
      const f = String(fRow[c] || "");
      if (f.indexOf("=") === 0) rowOut[c] = f;
    }
    out.push(rowOut);
  }
  return out;
}

function buildMergedCellLookup_(sheet, numRows, numCols) {
  const lookup = {};
  if (!sheet || numRows < 1 || numCols < 1) return lookup;
  const rng = sheet.getRange(1, 1, numRows, numCols);
  if (typeof rng.getMergedRanges !== "function") return lookup;
  const merged = rng.getMergedRanges() || [];
  for (let i = 0; i < merged.length; i++) {
    const m = merged[i];
    const r0 = m.getRow();
    const c0 = m.getColumn();
    const nr = m.getNumRows();
    const nc = m.getNumColumns();
    for (let r = r0; r < r0 + nr; r++) {
      for (let c = c0; c < c0 + nc; c++) {
        lookup[(r - 1) + ":" + (c - 1)] = true;
      }
    }
  }
  return lookup;
}

function expandDynamicRepoValidation_(sheet, row1, col1, dv, activeRepos) {
  if (!dv) return null;
  const critType = dv.getCriteriaType();
  const vals = dv.getCriteriaValues() || [];
  const hasRepos = Boolean(activeRepos && activeRepos.length > 0);

  if (critType === SpreadsheetApp.DataValidationCriteria.VALUE_IN_LIST && Array.isArray(vals[0])) {
    const current = vals[0].map(function (x) { return String(x); });
    if (!hasRepos) return current;
    const usesPrefix = current.some(function (x) { return x.indexOf("WORLD-OF-METARANG/") === 0; });
    const additions = [];
    for (let i = 0; i < activeRepos.length; i++) {
      const full = String(activeRepos[i]);
      const bare = full.replace(/^WORLD-OF-METARANG\//i, "");
      const cand = usesPrefix ? full : bare;
      if (current.indexOf(cand) < 0) additions.push(cand);
    }
    if (additions.length === 0) return current;
    const expanded = current.concat(additions);
    const rule = SpreadsheetApp.newDataValidation()
      .requireValueInList(expanded, vals[1] !== false)
      .setAllowInvalid(dv.getAllowInvalid())
      .setHelpText(dv.getHelpText() || "")
      .build();
    const applyRows = Math.max(sheet.getLastRow() - 1, row1 - 1, 1);
    sheet.getRange(2, col1, applyRows, 1).setDataValidation(rule);
    return expanded;
  }

  if (critType === SpreadsheetApp.DataValidationCriteria.VALUE_IN_RANGE && vals[0]) {
    let srcRange = vals[0];
    const srcSheet = typeof srcRange.getSheet === "function" ? srcRange.getSheet() : null;
    if (hasRepos && srcSheet && activeRepos.length > srcRange.getNumRows()) {
      srcRange = srcSheet.getRange(srcRange.getRow(), srcRange.getColumn(), activeRepos.length, srcRange.getNumColumns());
      const rule = SpreadsheetApp.newDataValidation()
        .requireValueInRange(srcRange, vals[1] !== false)
        .setAllowInvalid(dv.getAllowInvalid())
        .setHelpText(dv.getHelpText() || "")
        .build();
      const applyRows = Math.max(sheet.getLastRow() - 1, row1 - 1, 1);
      sheet.getRange(2, col1, applyRows, 1).setDataValidation(rule);
    }
    const allowed = [];
    if (typeof srcRange.getValues === "function") {
      const mat = srcRange.getValues() || [];
      for (let r = 0; r < mat.length; r++) {
        for (let c = 0; c < mat[r].length; c++) {
          const item = String(mat[r][c] || "").trim();
          if (item && allowed.indexOf(item) < 0) allowed.push(item);
        }
      }
    }
    if (hasRepos) {
      for (let i = 0; i < activeRepos.length; i++) {
        const ar = String(activeRepos[i] || "").trim();
        if (ar && allowed.indexOf(ar) < 0) allowed.push(ar);
      }
    }
    return allowed.length > 0 ? allowed : (hasRepos ? activeRepos.slice() : null);
  }
  return null;
}

function coerceCellWithValidation_(sheet, row1, col1, proposedVal, existingVal, dv, activeRepos, stripPrefix) {
  let val = proposedVal;
  if (stripPrefix && typeof val === "string") {
    const re = new RegExp("^" + stripPrefix.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i");
    val = val.replace(re, "");
  }
  if (!dv) return val;
  const allowed = expandDynamicRepoValidation_(sheet, row1, col1, dv, activeRepos);
  if (!allowed || allowed.length === 0) return val;
  const s = String(val === null || val === undefined ? "" : val).trim();
  if (!s || allowed.indexOf(s) >= 0) return s || val;
  const lowMap = {};
  for (let i = 0; i < allowed.length; i++) lowMap[allowed[i].toLowerCase()] = allowed[i];
  const bare = s.replace(/^WORLD-OF-METARANG\//i, "").toLowerCase();
  if (lowMap[s.toLowerCase()]) return lowMap[s.toLowerCase()];
  if (lowMap[bare]) return lowMap[bare];
  if (lowMap["world-of-metarang/" + bare]) return lowMap["world-of-metarang/" + bare];
  const prev = String(existingVal || "").trim();
  if (prev && allowed.indexOf(prev) >= 0) return prev;
  return dv.getAllowInvalid() ? val : allowed[0];
}
