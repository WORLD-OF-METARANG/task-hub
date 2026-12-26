/**
 * Module 03 — Generic Declarative 12-Tab Executor (<= 135 LOC).
 * Strategies: MIRROR_PRESERVE_COLS, RAW_GRID_WORKBENCH, UPSERT_BY_KEY, APPEND_ONLY_BY_KEY, METRIC_KEY_LOOKUP.
 */

function executeDeclarativeTab_(ss, tabSpec, payload, activeRepos) {
  const sheet = ss.getSheetByName(tabSpec.sheet_name) || ss.insertSheet(tabSpec.sheet_name);
  const strat = String(tabSpec.strategy || "MIRROR_PRESERVE_COLS").toUpperCase();
  if (strat === "RAW_GRID_WORKBENCH") return execRawGridWorkbench_(sheet, tabSpec, payload);
  if (strat === "MIRROR_PRESERVE_COLS") return execMirror_(sheet, tabSpec, payload);
  if (strat === "UPSERT_BY_KEY") return execUpsert_(sheet, tabSpec, payload, activeRepos);
  if (strat === "APPEND_ONLY_BY_KEY") return execAppendOnly_(sheet, tabSpec, payload);
  if (strat === "METRIC_KEY_LOOKUP") return execMetricLookup_(sheet, tabSpec, payload);
  throw new Error("Unsupported strategy: " + strat);
}

function padRow_(row, cols) {
  const out = (row || []).slice(0, cols);
  while (out.length < cols) out.push("");
  return out;
}

function execRawGridWorkbench_(sheet, tabSpec, payload) {
  const cols = (payload.headers || tabSpec.headers || []).length || 8;
  const rows = (payload.rows || []).map((r) => padRow_(r, cols));
  const lastRow = sheet.getLastRow();
  if (lastRow >= 13 && sheet.getLastColumn() >= 8) {
    const live = sheet.getRange(1, 1, Math.min(lastRow, rows.length), cols).getValues();
    if (live[0] && String(live[0][1] || "").indexOf("WAVE-") === 0) rows[0][1] = live[0][1];
    for (let r = 3; r < Math.min(13, rows.length, live.length); r++) {
      if (live[r][6]) rows[r][6] = live[r][6];
      if (live[r][7]) rows[r][7] = live[r][7];
    }
  }
  ensureSheetCapacity_(sheet, rows.length, cols);
  sheet.getRange(1, 1, rows.length, cols).setValues(rows);
  if (lastRow > rows.length) sheet.getRange(rows.length + 1, 1, lastRow - rows.length, cols).clearContent();
  return { tab: tabSpec.sheet_name, strategy: "RAW_GRID_WORKBENCH", rowsWritten: rows.length };
}

function execMirror_(sheet, tabSpec, payload) {
  const headers = (payload.headers || tabSpec.headers || []).slice(), cols = headers.length;
  const pCols = tabSpec.preserve_cols || [], kIdx = Math.max(0, headers.indexOf(tabSpec.key_column || headers[0]));
  const lastRow = sheet.getLastRow(), saved = Object.create(null);
  if (pCols.length && lastRow >= 2 && sheet.getLastColumn() >= 1) {
    sheet.getRange(2, 1, lastRow - 1, Math.min(cols, sheet.getLastColumn())).getValues().forEach((r) => {
      const k = String(r[kIdx] || "").trim();
      if (!k) return;
      saved[k] = {};
      pCols.forEach((ci) => { const v = String(r[ci] || "").trim(); if (v && !/^\d{4}-\d{2}-\d{2}T\d{2}:/.test(v) && v.toUpperCase() !== "AWAITING_10MIN_GITHUB_PUBLISH") saved[k][ci] = r[ci]; });
    });
  }
  const out = [headers].concat((payload.rows || []).map((r) => {
    const row = padRow_(r, cols), hit = saved[String(row[kIdx] || "").trim()];
    if (hit) pCols.forEach((ci) => { if (hit[ci]) row[ci] = hit[ci]; });
    return row;
  }));
  ensureSheetCapacity_(sheet, out.length, cols);
  let finalRows = out;
  if (tabSpec.preserve_formulas && lastRow >= 1) {
    const fRows = sheet.getRange(1, 1, Math.min(lastRow, out.length), cols).getFormulas();
    while (fRows.length < out.length) fRows.push(new Array(cols).fill(""));
    finalRows = preserveFormulasInMatrix_(out, fRows);
  }
  sheet.getRange(1, 1, finalRows.length, cols).setValues(finalRows);
  if (lastRow > finalRows.length) sheet.getRange(finalRows.length + 1, 1, lastRow - finalRows.length, cols).clearContent();
  return { tab: tabSpec.sheet_name, strategy: "MIRROR_PRESERVE_COLS", rowsWritten: out.length - 1 };
}

function execUpsert_(sheet, tabSpec, payload, activeRepos) {
  const srcH = payload.headers || tabSpec.headers || [], lastRow = sheet.getLastRow(), cols = Math.max(sheet.getLastColumn(), srcH.length);
  ensureSheetCapacity_(sheet, Math.max(lastRow, 1), cols);
  const rng = lastRow >= 1 ? sheet.getRange(1, 1, lastRow, cols) : null;
  const data = rng ? rng.getValues() : [padRow_(srcH, cols)], formulas = rng ? rng.getFormulas() : [new Array(cols).fill("")], dvs = rng ? rng.getDataValidations() : [new Array(cols).fill(null)];
  const kName = tabSpec.key_column || srcH[0];
  let headers = data[0].map((h) => String(h || "").trim());
  if (headers.indexOf(kName) < 0) { data[0] = padRow_(srcH, cols); headers = data[0].slice(); }
  const kCol = headers.indexOf(kName), srcK = srcH.indexOf(kName), tmplDv = dvs.length >= 2 ? dvs[dvs.length - 1] : new Array(cols).fill(null), idxMap = Object.create(null);
  for (let r = 1; r < data.length; r++) { const k = String(data[r][kCol] || "").trim().toLowerCase(); if (k) idxMap[k] = r; }
  const skip = tabSpec.skip_when_col_equals || {}, strip = tabSpec.strip_prefixes || {}, expCols = tabSpec.expand_validation_cols || [], added = [];
  (payload.rows || []).forEach((src) => {
    const kv = String(src[srcK] || "").trim().toLowerCase();
    if (!kv) return;
    const hit = idxMap[kv] !== undefined ? idxMap[kv] : -1;
    if (hit >= 0 && Object.keys(skip).some((sc) => headers.indexOf(sc) >= 0 && String(data[hit][headers.indexOf(sc)] || "").trim().toUpperCase() === String(skip[sc]).toUpperCase())) return;
    const row = hit >= 0 ? data[hit] : new Array(cols).fill(""), rf = hit >= 0 ? formulas[hit] : null, rd = hit >= 0 ? dvs[hit] : tmplDv, row1 = hit >= 0 ? hit + 1 : data.length + added.length + 1;
    srcH.forEach((h, c) => {
      const lc = headers.indexOf(h);
      if (lc < 0 || lc >= cols || (rf && String(rf[lc] || "").indexOf("=") === 0)) return;
      row[lc] = coerceCellWithValidation_(sheet, row1, lc + 1, src[c], row[lc], rd ? rd[lc] : null, expCols.indexOf(h) >= 0 ? activeRepos : [], strip[h]);
    });
    if (hit < 0) added.push(row);
  });
  const safe = preserveFormulasInMatrix_(data, formulas);
  ensureSheetCapacity_(sheet, safe.length + added.length, cols);
  sheet.getRange(1, 1, safe.length, cols).setValues(safe);
  if (added.length) sheet.getRange(safe.length + 1, 1, added.length, cols).setValues(added);
  return { tab: tabSpec.sheet_name, strategy: "UPSERT_BY_KEY", updated: safe.length - 1, appended: added.length };
}

function execAppendOnly_(sheet, tabSpec, payload) {
  const h = payload.headers || tabSpec.headers || [], cols = Math.max(sheet.getLastColumn(), h.length);
  ensureSheetCapacity_(sheet, Math.max(sheet.getLastRow() + 1, 2), cols);
  if (sheet.getLastRow() === 0) sheet.getRange(1, 1, 1, h.length).setValues([h]);
  const data = sheet.getRange(1, 1, Math.max(sheet.getLastRow(), 1), cols).getValues(), kCol = Math.max(0, h.indexOf(tabSpec.key_column || h[0])), sCol = Math.max(0, h.indexOf(tabSpec.sequence_col || h[0])), pfx = String(tabSpec.sequence_prefix || "SNAP-"), byK = Object.create(null);
  let maxSeq = 0;
  for (let r = 1; r < data.length; r++) { const m = String(data[r][sCol] || "").match(/(\d+)$/); if (m) maxSeq = Math.max(maxSeq, Number(m[1])); if (String(data[r][kCol] || "").trim()) byK[String(data[r][kCol]).trim()] = r; }
  (payload.rows || []).forEach((src) => {
    const row = padRow_(src, cols), hit = byK[String(row[kCol] || "").trim()];
    if (hit !== undefined) { if (String(data[hit][sCol] || "").indexOf(pfx) === 0) row[sCol] = data[hit][sCol]; sheet.getRange(hit + 1, 1, 1, cols).setValues([row]); }
    else { maxSeq += 1; row[sCol] = pfx + String(maxSeq).padStart(3, "0"); sheet.getRange(sheet.getLastRow() + 1, 1, 1, cols).setValues([row]); }
  });
  return { tab: tabSpec.sheet_name, strategy: "APPEND_ONLY_BY_KEY", rowsWritten: (payload.rows || []).length };
}

function execMetricLookup_(sheet, tabSpec, payload) {
  const sc = Math.max(2, Number(tabSpec.scan_cols || 3)), lastRow = sheet.getLastRow();
  if (lastRow < 2) { const out = [payload.headers || tabSpec.headers || ["metric_key", "metric_value", "notes"]].concat(payload.rows || []); ensureSheetCapacity_(sheet, out.length, sc); sheet.getRange(1, 1, out.length, sc).setValues(out); return { tab: tabSpec.sheet_name, strategy: "METRIC_KEY_LOOKUP", updated: (payload.rows || []).length }; }
  const cols = Math.max(sheet.getLastColumn(), sc), rng = sheet.getRange(1, 1, lastRow, cols), vals = rng.getValues(), fms = rng.getFormulas(), merged = tabSpec.skip_merged ? buildMergedCellLookup_(sheet, lastRow, cols) : {}, map = Object.create(null), scanLim = Math.min(sc, cols - 1);
  (payload.rows || []).forEach((r) => { if (r[0]) map[String(r[0]).trim().toLowerCase()] = r; });
  const mKeys = Object.keys(map);
  let updated = 0;
  vals.forEach((row, r) => {
    let kc = -1, hitKey = null;
    for (let c = 0; c < scanLim && !hitKey; c++) { const ck = String(row[c] || "").trim().toLowerCase(); if (ck) { const fk = mKeys.find((mk) => ck === mk || ck.indexOf(mk) >= 0); if (fk) { kc = c; hitKey = fk; } } }
    const vc = kc + 1, nc = kc + 2;
    if (!hitKey || vc >= cols || merged[r + ":" + vc] || String(fms[r][vc] || "").indexOf("=") === 0) return;
    row[vc] = map[hitKey][1];
    if (nc < cols && !merged[r + ":" + nc] && String(fms[r][nc] || "").indexOf("=") !== 0 && map[hitKey][2]) row[nc] = map[hitKey][2];
    updated += 1;
  });
  rng.setValues(preserveFormulasInMatrix_(vals, fms));
  return { tab: tabSpec.sheet_name, strategy: "METRIC_KEY_LOOKUP", updated: updated };
}
