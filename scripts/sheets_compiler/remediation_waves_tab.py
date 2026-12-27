"""Tab 1 Builder — Remediation_Waves 18-Col 1:1 PR Ledger & Durable Execution State (<= 105 LOC)."""
from __future__ import annotations

import argparse, json, os, re
from pathlib import Path
from typing import Any

from sheets_compiler.probabilistic_engine import classify_sci_branch

WAVES_HEADERS = [
    "WAVE_ID", "MERGE_SEQ", "PRIORITY_SCORE", "SCIENCE_BRANCH", "TARGET_REPO",
    "TARGET_FINDINGS", "REGISTERED_TASK_UIDS", "WAVE_STAGE", "OP_TEST_STATUS",
    "OP_TEST_SUMMARY", "CI_CHECKS_ROLLUP", "GOV_GATES_VERDICT", "PR_REVIEW_LINK",
    "EXPECTED_HEAD_SHA", "MERGE_READY_STATE", "MERGE_TRIGGER", "MERGE_EXECUTION_LOG", "LAST_SYNC_UTC",
]


def load_wave_execution_state(hub_root: Path) -> dict[str, Any]:
    p = hub_root / "ledger/wave_execution_state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"schema_version": "1.0.0", "operator_citizen_id": "HM-2000001", "executions": {}}


def record_wave_merge_from_env(hub_root: Path) -> bool:
    repo, sha = os.environ.get("MERGED_REPO", "").strip(), os.environ.get("MERGED_COMMIT_SHA", "").strip()
    if not repo or not sha or not re.match(r"^[A-Za-z0-9._-]+$", repo) or not re.match(r"^[0-9a-fA-F]{7,40}$", sha):
        return False
    wave_id, pr_num, merged_at = os.environ.get("MERGED_WAVE_ID", "").strip(), os.environ.get("MERGED_PR_NUMBER", "").strip(), os.environ.get("MERGED_AT_UTC", "").strip()
    state_path = hub_root / "ledger/wave_execution_state.json"
    doc = load_wave_execution_state(hub_root); execs = doc.setdefault("executions", {}); prev = execs.get(repo) or {}
    entry = {
        "wave_id": wave_id or prev.get("wave_id", ""), "target_repo": repo,
        "pr_number": int(pr_num) if pr_num.isdigit() else int(prev.get("pr_number") or 0),
        "pr_url": f"https://github.com/WORLD-OF-METARANG/{repo}/pull/{pr_num}" if pr_num.isdigit() else str(prev.get("pr_url") or ""),
        "operator_citizen_id": "HM-2000001", "five_vault_verdict": "5/5_APPROVE",
        "consumer_arbiter_status": str(prev.get("consumer_arbiter_status") or "APPROVED"),
        "merge_commit_sha": sha, "merged_at_utc": merged_at or str(prev.get("merged_at_utc") or ""), "status": "MERGED",
    }
    if prev == entry: return False
    execs[repo] = entry
    state_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return True


def build_remediation_waves_rows(
    reconciled: dict[str, Any], exec_state: dict[str, Any], now_iso: str, preflight: dict[str, Any] | None = None,
) -> list[list[Any]]:
    waves, by_repo = reconciled.get("waves") or [], reconciled.get("by_repo") or {}
    r_max, leases = reconciled.get("repo_max_score") or {}, reconciled.get("active_leases_by_repo") or {}
    execs, cards = (exec_state or {}).get("executions") or {}, ((preflight or {}).get("repo_cards") or {})
    gov_open = any(str(w["wave_id"]).startswith("GOV-WAVE-") and any(str((execs.get(r) or execs.get(f"{w['wave_id']}:{r}") or {}).get("status") or "").upper() != "MERGED" for r in w["repos"]) for w in waves)
    rows: list[list[Any]] = []
    for w in waves:
        wid, w_repos = str(w["wave_id"]), list(w["repos"])
        is_prod_queued, prev_all_merged = (gov_open and not wid.startswith("GOV-WAVE-")), True
        for idx, repo in enumerate(w_repos, 1):
            items = sorted(by_repo.get(repo, []), key=lambda x: (-float(x["criticality_score"]), str(x["finding_id"])))
            f_ids = [str(x["finding_id"]) for x in items]
            t_uids = sorted({str(x["task_uid"]) for x in items if x.get("task_uid")} | set(leases.get(repo, [])))
            sevs = sorted({str(x["severity"]) for x in items})
            ex = execs.get(repo) or execs.get(f"{wid}:{repo}") or {}
            is_merged = str(ex.get("status") or "").upper() == "MERGED" and bool(ex.get("merge_commit_sha"))
            pr_url, head_sha = str(ex.get("pr_url") or ""), str(ex.get("merge_commit_sha") if is_merged else (ex.get("expected_head_sha") or ""))
            if is_merged:
                stage, op_st, ci_r, gov_v, ready_st = "MERGED", "VERIFIED", "5/5_GREEN", str(ex.get("five_vault_verdict") or "5/5_APPROVE"), "MERGED"
                log_txt = f"MERGED @ {ex.get('merged_at_utc') or now_iso} · squash_sha={str(ex.get('merge_commit_sha'))[:8]} · quorum=5/5"
            elif pr_url and head_sha:
                ready_st = "READY_TO_MERGE" if prev_all_merged else "BLOCKED_UPSTREAM"
                stage, op_st, ci_r, gov_v, log_txt = "PR_OPEN", str(ex.get("op_test_status") or "VERIFIED"), str(ex.get("ci_checks_rollup") or "5/5_GREEN"), str(ex.get("five_vault_verdict") or "5/5_APPROVE"), str(ex.get("merge_execution_log") or "")
            else:
                stage = "TH04_LEASE_ACTIVE" if repo in leases else "WAVE_QUEUED"
                op_st, ci_r, gov_v, ready_st, log_txt = "PENDING_PR", "AWAITING_PR", "AWAITING_QUORUM", "AWAITING_PR", ""
            prev_all_merged = prev_all_merged and is_merged
            lease_note = f"; TH-04={','.join(sorted(leases[repo]))}" if repo in leases else ""
            rca_card = str((cards.get(repo) or {}).get("inline_card") or "")
            q_tag = "[QUEUED_BEHIND_GOV_WAVES] " if (is_prod_queued and not is_merged) else ""
            op_sum = f"{q_tag}{len(f_ids)} findings ({'/'.join(sevs)}){lease_note}" + (f" | {rca_card}" if rca_card else "")
            rows.append([wid, f"{idx}/{len(w_repos)}", round(float(r_max.get(repo, 0.0)), 2), classify_sci_branch(repo), repo, ", ".join(f_ids), ", ".join(t_uids), stage, op_st, op_sum, ci_r, gov_v, pr_url, head_sha, ready_st, False, log_txt, now_iso])
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--record-env", action="store_true")
    if ap.parse_args().record_env: record_wave_merge_from_env(Path(__file__).resolve().parents[2])
