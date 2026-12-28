"""Companion module slice_12 for rebuild_ledgers.py."""
from __future__ import annotations

import os
import re
from ledger_rebuilder.slice_01 import README_END_MARKER, README_START_MARKER, write_md
from ledger_rebuilder.slice_11 import DOC_REV_LINE_RE
STANDALONE_RANKING_RE = re.compile(
    r"(?m)^" + re.escape(README_START_MARKER) + r"\r?\n[\s\S]*?^" + re.escape(README_END_MARKER) + r"$"
)

CORRUPTED_TABLE_CELL_RE = re.compile(
    r"\| `dynamic_readme_markers` \| `\[" + '"' + re.escape(README_START_MARKER) + r"[\s\S]*?" + re.escape(README_END_MARKER) + r'"\]` \|'
)

def sync_developer_ranking_into_readme(path, component_md, doc_rev_iso=None, doc_rev_tag="MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS"):
    if not os.path.exists(path):
        return False
    orig_txt = open(path, "r", encoding="utf-8").read()
    txt = orig_txt

    # Self-heal any prior table-cell corruption on `dynamic_readme_markers`
    clean_cell = '| `dynamic_readme_markers` | `["<!-- METARANG-DEVELOPER-RANKING:START -->", "<!-- METARANG-DEVELOPER-RANKING:END -->"]` |'
    if CORRUPTED_TABLE_CELL_RE.search(txt):
        txt = CORRUPTED_TABLE_CELL_RE.sub(lambda _: clean_cell, txt)

    if STANDALONE_RANKING_RE.search(txt):
        txt = STANDALONE_RANKING_RE.sub(lambda _: component_md, txt, count=1)
    else:
        anchor = "| `bale_rpc_binding` | `BALE_ROUTER -> metarang-github-bale-router (BaleRouterRPC)` |"
        if anchor in txt:
            txt = txt.replace(anchor, anchor + "\n\n" + component_md, 1)
        else:
            txt = txt.rstrip() + "\n\n" + component_md + "\n"

    if doc_rev_iso:
        stamp = f"<!-- METARANG-DOC-REV: {doc_rev_iso} | {doc_rev_tag} -->"
        if DOC_REV_LINE_RE.search(txt):
            txt = DOC_REV_LINE_RE.sub(lambda _: stamp, txt, count=1)
        else:
            # Place cleanly right after METARANG-7LANG-HEADER-END if present, else at top
            hdr_end = "<!-- METARANG-7LANG-HEADER-END -->"
            if hdr_end in txt:
                txt = txt.replace(hdr_end, hdr_end + "\n" + stamp, 1)
            else:
                txt = stamp + "\n" + txt

    if txt != orig_txt:
        write_md(path, txt)
        return True
    return False

def resolve_appeal_status_summary(st):
    appeals = list(st.get("accountability_appeals") or [])
    if appeals:
        return f"APPEAL_FILED ({len(appeals)})"
    has_pen = bool(st.get("accountability_incidents") or st.get("preview_miss_records"))
    if has_pen:
        return "NO_APPEAL_FILED (PENALTIES_ACTIVE)"
    return "CLEAN_RECORD"
