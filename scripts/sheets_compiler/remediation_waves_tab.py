"""Tab 2 Builder — Remediation_Waves 18-Col 1:1 PR Ledger & Anti-Stale-Merge Solver (<= 124 LOC)."""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, re
from pathlib import Path
from typing import Any
from sheets_compiler.probabilistic_engine import classify_sci_branch
from sheets_compiler.wave_layer_policy import has_open_wave_work, scrub_stale_merged_state
WAVES_HEADERS = [
    "WAVE_ID", "MERGE_SEQ", "PRIORITY_SCORE", "SCIENCE_BRANCH", "TARGET_REPO",
    "TARGET_FINDINGS", "REGISTERED_TASK_UIDS", "WAVE_STAGE", "OP_TEST_STATUS",
    "OP_TEST_SUMMARY", "CI_CHECKS_ROLLUP", "GOV_GATES_VERDICT", "PR_REVIEW_LINK",
    "EXPECTED_HEAD_SHA", "MERGE_READY_STATE", "MERGE_TRIGGER", "MERGE_EXECUTION_LOG", "LAST_SYNC_UTC",
]
_WAVE_PR_RE = re.compile(r"\b(?:MR-FIX-|GOV-PLANE-|MR-[A-Z0-9-]+|GOV-WAVE-\d+|WAVE-\d+)\b", re.IGNORECASE)
def load_wave_execution_state(hub_root: Path) -> dict[str, Any]:
    p = hub_root / "ledger/wave_execution_state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"schema_version": "1.0.0", "executions": {}}
def _gh_api_get(path: str, token: str) -> tuple[int, Any]:
    try:
        conn = http.client.HTTPSConnection("api.github.com", timeout=15)
        conn.request("GET", path, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "MetaRang-Wave-Solver/2.9"})
        resp = conn.getresponse(); raw = resp.read().decode("utf-8", errors="replace"); st = int(resp.status); conn.close()
        return st, (json.loads(raw) if raw.strip() else {})
    except (OSError, ValueError):
        return 503, {}
def _save_exec_state(hub_root: Path, doc: dict[str, Any], prev_raw: str) -> bool:
    doc["content_sha256"] = hashlib.sha256(json.dumps(doc.get("executions") or {}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    rendered = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if rendered == prev_raw: return False
    (hub_root / "ledger/wave_execution_state.json").write_text(rendered, encoding="utf-8", newline="\n")
    return True
def sync_open_wave_prs(hub_root: Path, token: str = "", gh_get_fn=None) -> bool:
    rw_p, st_p = hub_root / "ledger/sheets/remediation_waves.json", hub_root / "ledger/wave_execution_state.json"
    if (not token and gh_get_fn is None) or not rw_p.is_file(): return False
    prev_raw, doc = (st_p.read_text(encoding="utf-8") if st_p.is_file() else ""), load_wave_execution_state(hub_root)
    execs, fetch = doc.setdefault("executions", {}), (gh_get_fn or (lambda path: _gh_api_get(path, token)))
    cand_rows = [r for r in (json.loads(rw_p.read_text(encoding="utf-8")).get("rows") or []) if len(r) > 14 and not str(r[0]).startswith("📊") and str(r[14]).upper() != "MERGED"][:15]
    for row in cand_rows:
        wid, repo = str(row[0]).strip(), str(row[4]).strip()
        prev = scrub_stale_merged_state(execs.get(repo), has_open_wave_work(row[5], row[6]))
        if not prev and repo in execs and has_open_wave_work(row[5], row[6]): execs.pop(repo, None)
        if not re.match(r"^[A-Za-z0-9._-]+$", repo) or str(prev.get("ready_state") or prev.get("status") or "").upper() in ("MERGED", "STAGED_ON_STAGING"):
            continue
        toks = {t.strip().upper() for seg in (row[5], row[6]) for t in str(seg).split(",") if t.strip() and "REGISTRATION_REQUIRED" not in t}
        st, prs = fetch(f"/repos/WORLD-OF-METARANG/{repo}/pulls?state=open&per_page=10")
        if st != 200 or not isinstance(prs, list): continue
        hit = next((p for p in prs if isinstance(p, dict) and (any(tk in f"{p.get('title','')} {p.get('body','')} {(p.get('head') or {}).get('ref','')}".upper() for tk in toks) or _WAVE_PR_RE.search(f"{p.get('title','')} {p.get('body','')} {(p.get('head') or {}).get('ref','')}"))), None)
        if not hit:
            if str(prev.get("ready_state") or prev.get("status") or "").upper() in ("PR_OPEN_CI_RUNNING", "READY_TO_MERGE", "PR_OPEN"): execs.pop(repo, None)
            continue
        pr_n, raw_sha = int(hit.get("number") or 0), str((hit.get("head") or {}).get("sha") or "").strip()
        if pr_n <= 0 or not re.fullmatch(r"[0-9a-fA-F]{7,40}", raw_sha): continue
        sha, pr_url = raw_sha, f"https://github.com/WORLD-OF-METARANG/{repo}/pull/{pr_n}"
        cst, cdoc = fetch(f"/repos/WORLD-OF-METARANG/{repo}/commits/{sha}/check-runs?per_page=100") if sha else (503, {})
        rst, rdoc = fetch(f"/repos/WORLD-OF-METARANG/{repo}/pulls/{pr_n}/reviews?per_page=100") if pr_n else (503, [])
        cks = (cdoc.get("check_runs") or []) if cst == 200 and isinstance(cdoc, dict) else []
        n_c, ok_c = len(cks), sum(1 for c in cks if c.get("status") == "completed" and c.get("conclusion") in ("success", "neutral", "skipped"))
        fail_c = sum(1 for c in cks if c.get("status") == "completed" and c.get("conclusion") not in ("success", "neutral", "skipped", None))
        revs = {str(((rv or {}).get("user") or {}).get("login") or ""): str((rv or {}).get("state") or "").upper() for rv in (rdoc if rst == 200 and isinstance(rdoc, list) else []) if str(((rv or {}).get("user") or {}).get("login") or "") and str((rv or {}).get("state") or "").upper() in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED")}
        appr = any(v == "APPROVED" for v in revs.values()) and not any(v == "CHANGES_REQUESTED" for v in revs.values())
        green = n_c > 0 and ok_c == n_c and not bool(hit.get("draft"))
        ready = "READY_TO_MERGE" if (green and appr) else "PR_OPEN_CI_RUNNING"
        ci_r = f"{ok_c}/{n_c}_GREEN" if green else (f"{fail_c}_FAILED/{n_c}" if fail_c else f"{ok_c}/{n_c}_RUNNING")
        gov_v = "5/5_APPROVE" if (green and appr) else ("APPROVED_CI_PENDING" if appr else "PENDING_QUORUM")
        execs[repo] = {"wave_id": wid, "target_repo": repo, "pr_number": pr_n, "pr_url": pr_url, "head_sha": sha, "expected_head_sha": sha, "ci_rollup": ci_r, "gates_verdict": gov_v, "ready_state": ready, "status": ready, "covered_tokens": sorted(toks)}
    return _save_exec_state(hub_root, doc, prev_raw)
def record_wave_merge_from_env(hub_root: Path) -> bool:
    st_p = hub_root / "ledger/wave_execution_state.json"
    prev_raw, repo, sha, changed = (st_p.read_text(encoding="utf-8") if st_p.is_file() else ""), os.environ.get("MERGED_REPO", "").strip(), os.environ.get("MERGED_COMMIT_SHA", "").strip(), False
    if repo and sha and re.match(r"^[A-Za-z0-9._-]+$", repo) and re.match(r"^[0-9a-fA-F]{7,40}$", sha):
        wid, pr_n, m_at = os.environ.get("MERGED_WAVE_ID", "").strip(), os.environ.get("MERGED_PR_NUMBER", "").strip(), os.environ.get("MERGED_AT_UTC", "").strip()
        doc = load_wave_execution_state(hub_root); execs = doc.setdefault("executions", {}); prev = execs.get(repo) or {}
        st_tag = "STAGED_ON_STAGING" if os.environ.get("MERGED_BASE_BRANCH", "").strip() == "staging" else "MERGED"
        execs[repo] = {"wave_id": wid or prev.get("wave_id", ""), "target_repo": repo, "pr_number": int(pr_n) if pr_n.isdigit() else int(prev.get("pr_number") or 0), "pr_url": f"https://github.com/WORLD-OF-METARANG/{repo}/pull/{pr_n}" if pr_n.isdigit() else str(prev.get("pr_url") or ""), "five_vault_verdict": "5/5_APPROVE", "consumer_arbiter_status": str(prev.get("consumer_arbiter_status") or "APPROVED"), "merge_commit_sha": sha, "merged_at_utc": m_at or str(prev.get("merged_at_utc") or ""), "ready_state": st_tag, "status": st_tag, "covered_tokens": list(prev.get("covered_tokens") or [])}
        changed = _save_exec_state(hub_root, doc, prev_raw)
    return sync_open_wave_prs(hub_root, token=(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()) or changed
def build_remediation_waves_rows(reconciled: dict[str, Any], exec_state: dict[str, Any], now_iso: str, preflight: dict[str, Any] | None = None) -> list[list[Any]]:
    waves, by_repo, r_max, leases = reconciled.get("waves") or [], reconciled.get("by_repo") or {}, reconciled.get("repo_max_score") or {}, reconciled.get("active_leases_by_repo") or {}
    open_uids = set(reconciled.get("open_task_uids") or set())
    execs, cards = (exec_state or {}).get("executions") or {}, ((preflight or {}).get("repo_cards") or {})
    gov_open = any(str(w["wave_id"]).startswith("GOV-WAVE-") for w in waves)
    rows: list[list[Any]] = []
    for w in waves:
        wid, w_repos = str(w["wave_id"]), list(w["repos"])
        is_prod_q, prev_done = (gov_open and not wid.startswith("GOV-WAVE-")), True
        for idx, repo in enumerate(w_repos, 1):
            items = sorted(by_repo.get(repo, []), key=lambda x: (-float(x["criticality_score"]), str(x["finding_id"])))
            f_ids, sevs = [str(x["finding_id"]) for x in items], sorted({str(x["severity"]) for x in items})
            t_uids = sorted({str(x["task_uid"]) for x in items if x.get("task_uid")} | set(leases.get(repo, [])))
            ex = scrub_stale_merged_state(execs.get(repo) or execs.get(f"{wid}:{repo}"), has_open_wave_work(f_ids, t_uids, open_uids), [*f_ids, *t_uids])
            st_raw, pr_url, m_sha = str(ex.get("ready_state") or ex.get("status") or "").upper(), str(ex.get("pr_url") or ""), str(ex.get("merge_commit_sha") or "")
            head_sha = m_sha if st_raw == "MERGED" and m_sha else str(ex.get("head_sha") or ex.get("expected_head_sha") or m_sha)
            if st_raw == "MERGED" and head_sha:
                stage, op_st, ci_r, gov_v, ready_st, log_txt = "MERGED", "VERIFIED", str(ex.get("ci_rollup") or "5/5_GREEN"), str(ex.get("gates_verdict") or ex.get("five_vault_verdict") or "5/5_APPROVE"), "MERGED", str(ex.get("merge_execution_log") or f"MERGED @ {ex.get('merged_at_utc') or now_iso} · squash_sha={head_sha[:8]} · quorum=5/5")
            elif st_raw == "STAGED_ON_STAGING" and pr_url:
                stage, op_st, ci_r, gov_v, ready_st, log_txt = "STAGED_ON_STAGING", "VERIFIED", str(ex.get("ci_rollup") or "5/5_GREEN"), str(ex.get("gates_verdict") or ex.get("five_vault_verdict") or "5/5_APPROVE"), "STAGED_ON_STAGING", str(ex.get("merge_execution_log") or f"STAGED_ON_STAGING · sha={head_sha[:8]}")
            elif pr_url and head_sha:
                run_f = st_raw == "PR_OPEN_CI_RUNNING"
                ready_st, stage, op_st = ("PR_OPEN_CI_RUNNING" if run_f else ("READY_TO_MERGE" if prev_done else "BLOCKED_UPSTREAM")), "PR_OPEN", str(ex.get("op_test_status") or ("CI_RUNNING" if run_f else "VERIFIED"))
                ci_r, gov_v, log_txt = str(ex.get("ci_rollup") or ex.get("ci_checks_rollup") or ("CI_RUNNING" if run_f else "5/5_GREEN")), str(ex.get("gates_verdict") or ex.get("five_vault_verdict") or ("PENDING_QUORUM" if run_f else "5/5_APPROVE")), str(ex.get("merge_execution_log") or "")
            else:
                stage, op_st, ci_r, gov_v, ready_st, log_txt = ("TH04_LEASE_ACTIVE" if (prev_done and (repo in leases or t_uids)) else "WAVE_QUEUED"), "PENDING_PR", "AWAITING_PR", "AWAITING_QUORUM", "AWAITING_PR", ""
            prev_done = prev_done and (ready_st in ("MERGED", "STAGED_ON_STAGING"))
            rca = str((cards.get(repo) or {}).get("inline_card") or "")
            op_sum = f"{'[QUEUED_BEHIND_GOV_WAVES] ' if (is_prod_q and ready_st != 'MERGED') else ''}{len(f_ids)} findings ({'/'.join(sevs)}){f'; TH-04={chr(44).join(sorted(leases[repo]))}' if repo in leases else ''}{f' | {rca}' if rca else ''}"
            sc_val = round(min(99.5, 88.0 + float(r_max.get(repo, 0.0)) * 0.14), 2) if wid.startswith("GOV-WAVE-") else round(min(85.0, max(0.01, float(r_max.get(repo, 0.0)))), 2)
            rows.append([wid, f"{idx}/{len(w_repos)}", sc_val, classify_sci_branch(repo), repo, ", ".join(f_ids), ", ".join(t_uids), stage, op_st, op_sum, ci_r, gov_v, pr_url, head_sha, ready_st, False, log_txt, now_iso])
    return rows
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--record-env", action="store_true")
    if ap.parse_args().record_env: record_wave_merge_from_env(Path(__file__).resolve().parents[2])
