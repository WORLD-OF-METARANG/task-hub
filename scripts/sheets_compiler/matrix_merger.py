"""Pure matrix merging & formula/social/merged-cell preservation for GCP live Sheets sync."""
from __future__ import annotations

import re
from typing import Any


def merged_lookup(merges: list[dict[str, Any]]) -> set[tuple[int, int]]:
    out: set[tuple[int, int]] = set()
    for m in merges or []:
        for r in range(int(m.get("startRowIndex", 0)), int(m.get("endRowIndex", 0))):
            for c in range(int(m.get("startColumnIndex", 0)), int(m.get("endColumnIndex", 0))):
                out.add((r, c))
    return out


def preserve_formulas(proposed: list[list[Any]], live_formulas: list[list[Any]]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for r_idx, row in enumerate(proposed):
        new_row = list(row)
        f_row = live_formulas[r_idx] if r_idx < len(live_formulas) else []
        for c_idx in range(len(new_row)):
            if c_idx < len(f_row) and str(f_row[c_idx]).startswith("="):
                new_row[c_idx] = f_row[c_idx]
        out.append(new_row)
    return out


def compute_tab_matrix(
    tab_spec: dict[str, Any],
    payload: dict[str, Any],
    live_rows: list[list[Any]],
    merges: list[dict[str, Any]],
) -> list[list[Any]]:
    strategy = str(tab_spec.get("strategy") or "MIRROR_PRESERVE_COLS").upper()
    headers = list(payload.get("headers") or tab_spec.get("headers") or [])
    src_rows = list(payload.get("rows") or [])
    cols = len(headers)

    if strategy == "MIRROR_PRESERVE_COLS":
        p_cols = list(tab_spec.get("preserve_cols") or [])
        k_idx = max(0, headers.index(tab_spec.get("key_column") or headers[0]))
        saved: dict[str, dict[int, Any]] = {}
        if p_cols and len(live_rows) >= 2:
            for r in live_rows[1:]:
                k = str(r[k_idx]).strip() if k_idx < len(r) else ""
                if not k:
                    continue
                saved[k] = {
                    ci: r[ci] for ci in p_cols
                    if ci < len(r) and str(r[ci]).strip() and not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:", str(r[ci]).strip())
                }
        out = [headers]
        for sr in src_rows:
            row = (list(sr) + [""] * cols)[:cols]
            hit = saved.get(str(row[k_idx]).strip())
            if hit:
                for ci, val in hit.items():
                    row[ci] = val
            out.append(row)
        return preserve_formulas(out, live_rows)

    if strategy == "UPSERT_BY_KEY":
        live_hdrs = [str(x).strip() for x in (live_rows[0] if live_rows else [])]
        k_name = tab_spec.get("key_column") or headers[0]
        if k_name not in live_hdrs:
            live_hdrs = headers[:]
            grid = [live_hdrs]
        else:
            grid = [list(r) + [""] * max(0, len(live_hdrs) - len(r)) for r in live_rows]
        w = max(len(live_hdrs), cols)
        k_col = live_hdrs.index(k_name)
        src_k = headers.index(k_name)
        idx_map = {str(r[k_col]).strip().lower(): i for i, r in enumerate(grid[1:], 1) if k_col < len(r) and str(r[k_col]).strip()}
        skip_rules = tab_spec.get("skip_when_col_equals") or {}
        strip_map = tab_spec.get("strip_prefixes") or {}
        for sr in src_rows:
            kv = str(sr[src_k]).strip().lower() if src_k < len(sr) else ""
            if not kv:
                continue
            hit = idx_map.get(kv, -1)
            if hit >= 0 and any(
                sc in live_hdrs and str(grid[hit][live_hdrs.index(sc)]).strip().upper() == str(sv).upper()
                for sc, sv in skip_rules.items()
            ):
                continue
            row = grid[hit] if hit >= 0 else [""] * w
            for c_i, h_name in enumerate(headers):
                if h_name not in live_hdrs:
                    continue
                lc = live_hdrs.index(h_name)
                if hit >= 0 and lc < len(live_rows[hit]) and str(live_rows[hit][lc]).startswith("="):
                    continue
                val = sr[c_i] if c_i < len(sr) else ""
                if h_name in strip_map and isinstance(val, str):
                    val = re.sub(rf"^{re.escape(strip_map[h_name])}", "", val, flags=re.IGNORECASE)
                row[lc] = val
            if hit < 0:
                grid.append(row)
        return preserve_formulas(grid, live_rows)

    if strategy == "APPEND_ONLY_BY_KEY":
        grid = [list(r) + [""] * max(0, cols - len(r)) for r in live_rows] if live_rows else [headers]
        k_col = max(0, headers.index(tab_spec.get("key_column") or headers[0]))
        s_col = max(0, headers.index(tab_spec.get("sequence_col") or headers[0]))
        pfx = str(tab_spec.get("sequence_prefix") or "SNAP-")
        max_seq = 0
        by_k: dict[str, int] = {}
        for i, r in enumerate(grid[1:], 1):
            m = re.search(r"(\d+)$", str(r[s_col]) if s_col < len(r) else "")
            if m:
                max_seq = max(max_seq, int(m.group(1)))
            kv = str(r[k_col]).strip() if k_col < len(r) else ""
            if kv:
                by_k[kv] = i
        for sr in src_rows:
            row = (list(sr) + [""] * cols)[:cols]
            kv = str(row[k_col]).strip()
            if kv in by_k:
                hit = by_k[kv]
                if str(grid[hit][s_col]).startswith(pfx):
                    row[s_col] = grid[hit][s_col]
                grid[hit] = row
            else:
                max_seq += 1
                row[s_col] = f"{pfx}{max_seq:03d}"
                grid.append(row)
        return preserve_formulas(grid, live_rows)

    if strategy == "TWO_TIER_DASHBOARD_V3":
        v3_hdrs = ["metric_key", "metric_value", "notes", "aux_1", "aux_2", "aux_3", "aux_4", "aux_5"]
        return [v3_hdrs] + [(list(sr) + [""] * 8)[:8] for sr in src_rows]

    if len(live_rows) < 2:
        return [headers] + src_rows
    merged = merged_lookup(merges)
    w = max(max((len(r) for r in live_rows), default=3), 3)
    grid = [list(r) + [""] * (w - len(r)) for r in live_rows]
    m_map = {str(r[0]).strip().lower(): r for r in src_rows if r and str(r[0]).strip()}
    for r_i, row in enumerate(grid):
        ck = str(row[0]).strip().lower()
        if not ck or (r_i, 1) in merged or str(row[1]).startswith("="):
            continue
        hit_k = next((mk for mk in m_map if ck == mk or mk in ck), None)
        if not hit_k:
            continue
        row[1] = m_map[hit_k][1]
        if w >= 3 and (r_i, 2) not in merged and not str(row[2]).startswith("=") and len(m_map[hit_k]) >= 3:
            row[2] = m_map[hit_k][2]
    return grid
