#!/usr/bin/env python3
"""Constitutional BOT-1002 30-Min / Post-Merge Live GitHub-vs-Sheet Inspector & Auto-Healer (<= 126 LOC)."""
from __future__ import annotations
import argparse, http.client, json, os, re, shutil, subprocess, sys, time, urllib.parse
from pathlib import Path
from typing import Any, Callable
HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))
import compile_sheets_manifest as csm  # noqa: E402
import push_master_sheet_gcp as pmsg  # noqa: E402
from sheets_compiler.bot1002_parity_engine import evaluate_16tab_parity  # noqa: E402
from sheets_compiler.gcp_auth import extract_spreadsheet_id, mint_service_account_token, sheets_api_request  # noqa: E402
from sheets_compiler.github_parity_backfill import run_github_parity_backfill  # noqa: E402
ORG = "WORLD-OF-METARANG"
LEDGER_OUT = HUB_ROOT / "ledger/sheets/bot1002-inspections.json"
def _fetch_github_counts(token: str, offline: bool) -> dict[str, int]:
    reg = json.loads((HUB_ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
    n_repos = len(reg.get("repositories") or [])
    if offline:
        dq = csm._load_json(HUB_ROOT / "ledger/discussions-publication-queue.json")
        return {"active_repos": n_repos, "discussions_total": len(csm.build_discussions_rows(dq, "", tasks_doc=csm._load_json(HUB_ROOT / "ledger/tasks-index.json"), n_repos=n_repos))}
    q = f'query {{ repository(owner: "{ORG}", name: "metarang-media") {{ discussions(first: 1) {{ totalCount }} }} }}'
    disc_n = 0
    if token:
        try:
            conn = http.client.HTTPSConnection("api.github.com", timeout=18)
            conn.request("POST", "/graphql", body=json.dumps({"query": q}).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "MetaRang-BOT1002/1.1"})
            r = conn.getresponse(); doc = json.loads(r.read().decode("utf-8", errors="replace") or "{}"); conn.close()
            disc_n = int(((((doc.get("data") or {}).get("repository") or {}).get("discussions")) or {}).get("totalCount") or 0)
        except (OSError, ValueError):
            disc_n = 0
    elif shutil.which("gh"):
        p = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True, text=True, check=False, timeout=20)
        if p.returncode == 0 and p.stdout.strip():
            disc_n = int(((((json.loads(p.stdout).get("data") or {}).get("repository") or {}).get("discussions")) or {}).get("totalCount") or 0)
    return {"active_repos": n_repos, **({"discussions_total": disc_n} if disc_n > 0 else {})}
def _resolve_local_sid() -> str:
    url = os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip()
    if url: return extract_spreadsheet_id(url)
    for rel in ("ledger/sheets/public-sheet-links.json", "GEMINI.md"):
        fp = HUB_ROOT / rel
        if fp.is_file():
            m = re.search(r"spreadsheets/d/([A-Za-z0-9_-]{20,})", fp.read_text(encoding="utf-8", errors="ignore"))
            if m: return m.group(1)
    return ""
def _read_live_sheet_tabs(contract: dict[str, Any]) -> dict[str, list[list[Any]]] | None:
    sid = _resolve_local_sid()
    sa_raw = os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip()
    titles = [str(t["sheet_name"]) for t in (contract.get("tabs") or [])]
    if sid and sa_raw:
        tok = mint_service_account_token(json.loads(sa_raw))
        q = "&".join(f"ranges={urllib.parse.quote(chr(39) + t + chr(39) + '!A1:AI2050')}" for t in titles)
        st, body = sheets_api_request("GET", sid, f"/values:batchGet?valueRenderOption=FORMATTED_VALUE&{q}", tok)
        if st == 200:
            return {t: (vr.get("values") or []) for t, vr in zip(titles, body.get("valueRanges") or [])}
    if sid and shutil.which("gsheets"):
        out: dict[str, list[list[Any]]] = {}
        for t in titles:
            p = subprocess.run(["gsheets", "--json", "--ignore-sharing-checks", "readonly", "read", sid, f"{t}!A1:AI2050"], capture_output=True, text=True, check=False, timeout=30)
            if p.returncode != 0: return None
            d = json.loads(p.stdout or "[]")
            out[t] = (d.get("values") or []) if isinstance(d, dict) else d
        return out
    return None
def _persist_inspection(report: dict[str, Any], persist: bool = True) -> None:
    if not persist: return
    prev = json.loads(LEDGER_OUT.read_text(encoding="utf-8")) if LEDGER_OUT.is_file() else {"schema_version": "1.0.0", "bot_id": "BOT-1002", "history": []}
    hist = [h for h in (prev.get("history") or []) if h.get("inspection_sha256") != report["inspection_sha256"]][-47:]
    keys = ("inspected_at_utc", "verdict", "tabs_verified", "max_abs_delta", "formula_error_count", "inspector_actor", "app_id", "inspection_sha256")
    hist.append({k: report[k] for k in keys if k in report})
    doc = {"schema_version": "1.1.0", "bot_id": "BOT-1002", "inspector_actor": report.get("inspector_actor", "world-of-metarang-bot-1002[bot]"), "app_id": report.get("app_id", 6447771), "freshness_sla_minutes": report["freshness_sla_minutes"], "latest": report, "history": hist}
    LEDGER_OUT.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
def run_bot1002_inspection(offline: bool = False, live_verify: bool = False, auto_heal: bool = True, persist: bool = True, sleep_fn: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
    tok = (os.environ.get("BOT_1002_TOKEN") or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    want_live = live_verify or (not offline and bool(os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip()))
    rep = evaluate_16tab_parity(HUB_ROOT, live_sheet_tabs=(_read_live_sheet_tabs(contract) if want_live else None), gh_counts=_fetch_github_counts(tok, offline=offline))
    if (not rep["ok"]) and (not offline) and rep.get("max_abs_delta") == 1 and rep.get("formula_error_count", 0) == 0:
        sleep_fn(3.0)
        rep = evaluate_16tab_parity(HUB_ROOT, live_sheet_tabs=(_read_live_sheet_tabs(contract) if want_live else None), gh_counts=_fetch_github_counts(tok, offline=False))
        rep["transient_concurrency_retried"] = True
    if (not rep["ok"]) and auto_heal and not offline:
        run_github_parity_backfill(HUB_ROOT, token=tok)
        csm.compile_sheets_manifest(HUB_ROOT.parent, allow_network=True, check_only=False)
        if os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip() and os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip():
            pmsg.run_live_gcp_sync(dry_run=False, force=True)
        rep = evaluate_16tab_parity(HUB_ROOT, live_sheet_tabs=(_read_live_sheet_tabs(contract) if want_live else None), gh_counts=_fetch_github_counts(tok, offline=False))
        rep["auto_healed"] = True
    _persist_inspection(rep, persist=persist)
    return rep
def main() -> int:
    ap = argparse.ArgumentParser(description="BOT-1002 17-tab GitHub-vs-Sheet Row-2 parity inspector.")
    ap.add_argument("--offline", action="store_true"); ap.add_argument("--live-verify", action="store_true")
    ap.add_argument("--post-sync", action="store_true"); ap.add_argument("--no-persist", action="store_true")
    ns = ap.parse_args()
    res = run_bot1002_inspection(offline=ns.offline, live_verify=ns.live_verify, auto_heal=(not ns.offline and not ns.no_persist), persist=not ns.no_persist)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if (res.get("ok") or not ns.live_verify) else 1
if __name__ == "__main__":
    raise SystemExit(main())
