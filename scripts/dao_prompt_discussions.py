#!/usr/bin/env python3
"""24h Had-e-Tasar DAO Prompt Discussion Publisher & Vote Tally Engine (<= 124 LOC, Pure HTTPSConnection)."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.citizen_impact_crawler import crawl_citizen_profile, load_contributor_bindings, resolve_voter_impact  # noqa: E402

ORG_OWNER = "WORLD-OF-METARANG"
DAO_TARGETS = (("dao-governance", "R_kgDOVN18Ng", "DIC_kwDOVN18Ns4DI3-Q", "public-decisions"), ("task-hub", "R_kgDOWJ8niA", "DIC_kwDOWJ8niM4DNdD-", "general"))
VOTE_CMD_RE = re.compile(r"(?:^|\s)/(approve|veto)\b", re.IGNORECASE)
CLAIMED_CID_RE = re.compile(r"Citizen-ID\s*:\s*([A-Za-z]{2}-\d{5,10})", re.IGNORECASE)
PROMPT_SHA_RE = re.compile(r"PROMPT_SHA256\s*:\s*`?([0-9a-f]{64})`?", re.IGNORECASE)
LIST_Q = "query($owner:String!,$name:String!,$cat:ID!){repository(owner:$owner,name:$name){discussions(first:25,categoryId:$cat,orderBy:{field:CREATED_AT,direction:DESC}){nodes{id number title url createdAt body author{login} reactions(first:100){nodes{content createdAt user{login}}} comments(first:100){nodes{body createdAt author{login} replies(first:50){nodes{body createdAt author{login}}}}}}}}}"
CREATE_M = "mutation($repoId:ID!,$catId:ID!,$title:String!,$body:String!){createDiscussion(input:{repositoryId:$repoId,categoryId:$catId,title:$title,body:$body}){discussion{id number title url createdAt body author{login}}}}"
UPDATE_M = "mutation($id:ID!,$body:String!){updateDiscussion(input:{discussionId:$id,body:$body}){discussion{id number title url createdAt body author{login}}}}"


def github_graphql(token: str, query: str, variables: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    if not token:
        return 401, {"errors": [{"message": "MISSING_GH_TOKEN"}]}
    try:
        conn = http.client.HTTPSConnection("api.github.com", timeout=25)
        conn.request("POST", "/graphql", body=json.dumps({"query": query, "variables": variables}).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "MetaRang-DAO-Prompt-Engine/2.9"})
        resp = conn.getresponse(); raw = resp.read().decode("utf-8", errors="replace"); st = int(resp.status); conn.close()
        return st, (json.loads(raw) if raw.strip() else {})
    except (OSError, ValueError) as exc:
        return 503, {"errors": [{"message": type(exc).__name__}]}

def compute_canonical_prompt_sha256(wave_id: str, wave_rows: list[list[Any]], question_ids: list[str]) -> tuple[str, dict[str, Any]]:
    w_rows = [r for r in wave_rows if r and str(r[0]) == wave_id]
    spec = {"wave_id": wave_id, "coupled_repos": [str(r[4]) for r in w_rows], "findings": sorted({f.strip() for r in w_rows for f in str(r[5]).split(",") if f.strip()}), "registered_task_uids": sorted({u.strip() for r in w_rows for u in str(r[6]).split(",") if u.strip()}), "question_ids": list(question_ids)}
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(), spec

def compute_dao_prompt_verdict(dev_plus_net: float, total_net: float, is_expired: bool) -> str:
    if dev_plus_net < 0 or (is_expired and total_net < 0 and dev_plus_net <= 0): return "BLOCKED_BY_DAO_IMPACT"
    if dev_plus_net > 0: return "FINAL_DAO_APPROVED" if is_expired else "APPROVED_FAST_TRACK"
    return "FINAL_DAO_APPROVED" if (is_expired and total_net > 0) else "PENDING_24H_DAO_VOTE"

def build_discussion_markdown(wave_id: str, prompt_sha: str, pub_iso: str, exp_iso: str, questions: list[dict[str, Any]], synth_prompt: str, spec: dict[str, Any]) -> str:
    pid = f"PROMPT-{wave_id}"
    q_lines = [f"- **{q['question_id']} (`{q['step_stage']}` · {q['arbiter_and_law_codes']}):** {q['question_en']}" for q in questions]
    return "\n".join([f'<!-- METARANG-DAO-PROMPT-VOTE {{"prompt_id":"{pid}","wave_id":"{wave_id}","prompt_sha256":"{prompt_sha}"}} -->', f"## 🏛️ Decentralized 24h Had-e-Tasar DAO Prompt Vote — `{pid}` (`{wave_id}`)", f"- **PROMPT_SHA256:** `{prompt_sha}`", f"- **Coupled Wave Repositories:** `{', '.join(spec['coupled_repos'])}` · **Target Tier:** `L13 (Legislator / Org-Wide Infrastructure)`", f"- **24h Voting Window (UTC):** `{pub_iso}` -> `{exp_iso}`", "- **How to Vote:** Comment `/approve` or `/veto` (optionally with `Citizen-ID: <CODE>` if unbound; verified `contributors-xp.json` citizens auto-resolve), or react with 👍 (`THUMBS_UP`) / 👎 (`THUMBS_DOWN`). Explicit text overrides emoji.", "", "### 12-Step Inquiry Checklist (`Q-01..Q-12`)", *q_lines, "", "### Synthesized Wave Prompt", "```text", synth_prompt.strip(), "```"])


def extract_net_voter_actions(disc_node: dict[str, Any]) -> list[dict[str, Any]]:
    by_user: dict[str, dict[str, Any]] = {}
    for r in ((disc_node.get("reactions") or {}).get("nodes") or []):
        lg, cnt = str(((r or {}).get("user") or {}).get("login") or "").strip(), str((r or {}).get("content") or "").upper()
        if lg and not lg.lower().endswith("[bot]") and lg.lower() != "world-of-metarang-governance-app" and cnt in ("THUMBS_UP", "THUMBS_DOWN") and not (by_user.get(lg.lower()) or {}).get("is_text"):
            by_user[lg.lower()] = {"login": lg, "direction": 1 if cnt == "THUMBS_UP" else -1, "claimed_cid": "", "voted_at": str(r.get("createdAt") or ""), "is_text": False}
    all_c = [x for c in ((disc_node.get("comments") or {}).get("nodes") or []) if isinstance(c, dict) for x in ([c] + [rp for rp in ((c.get("replies") or {}).get("nodes") or []) if isinstance(rp, dict)])]
    for c in sorted(all_c, key=lambda x: str(x.get("createdAt") or "")):
        lg, body = str((c.get("author") or {}).get("login") or "").strip(), str(c.get("body") or "")
        m = VOTE_CMD_RE.search(body)
        if lg and m and not lg.lower().endswith("[bot]") and lg.lower() != "world-of-metarang-governance-app":
            cm = CLAIMED_CID_RE.search(body)
            by_user[lg.lower()] = {"login": lg, "direction": 1 if m.group(1).lower() == "approve" else -1, "claimed_cid": cm.group(1).upper() if cm else "", "voted_at": str(c.get("createdAt") or ""), "is_text": True}
    return sorted(by_user.values(), key=lambda x: (str(x["voted_at"]), x["login"].lower()))

def tally_discussion_votes(wave_id: str, disc_node: dict[str, Any], prompt_sha: str, hub_root: Path, repo_name: str = "dao-governance", category_slug: str = "public-decisions", now_dt: datetime | None = None, allow_network: bool = True, spent_by_cid: dict[str, float] | None = None, contributors_doc: dict[str, Any] | None = None, http_get_fn=None) -> dict[str, Any]:
    pub_dt = datetime.fromisoformat(str(disc_node.get("createdAt") or "2026-12-27T00:00:00Z").replace("Z", "+00:00")).astimezone(timezone.utc)
    exp_dt, is_expired = pub_dt + timedelta(hours=24), (now_dt or datetime.now(timezone.utc)) >= (pub_dt + timedelta(hours=24))
    spent, votes, dev_net, tot_net, disc_url, pid = dict(spent_by_cid or {}), [], 0, 0, str(disc_node.get("url") or ""), f"PROMPT-{wave_id}"
    for act in extract_net_voter_actions(disc_node):
        imp = resolve_voter_impact(act["login"], act["claimed_cid"], hub_root=hub_root, target_level=13, spent_budget=spent.get(act["claimed_cid"] or act["login"].upper(), 0.0), allow_network=allow_network, persist_cache=allow_network, contributors_doc=contributors_doc, http_get_fn=http_get_fn)
        cid_key = str(imp["citizen_id"]).upper()
        if cid_key not in ("GUEST", "SPOOF_REJECTED") and not is_expired: spent[cid_key] = spent.get(cid_key, 0.0) + float(imp["effective_units"])
        signed = int(act["direction"]) * int(imp["effective_units"]); tot_net += signed; dev_net += (signed if imp["developer_plus"] else 0)
        votes.append({"vote_id": f"VOTE-{wave_id}-{act['login'].upper()}", "prompt_id": pid, "wave_id": wave_id, "discussion_url": disc_url, "github_voter": act["login"], "citizen_id": imp["citizen_id"], "api_verify_status": imp["status"], "crawled_citizen_score": int(imp["score"]), "citizen_level_role": f"L{imp['level']} ({imp['role']})", "had_e_tasar_capacity": int(imp["had_e_tasar_capacity"]), "vote_direction": "APPROVE" if act["direction"] > 0 else "VETO", "effective_vote_units": signed, "voted_at_utc": act["voted_at"] or pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "developer_plus": bool(imp["developer_plus"])})
    return {"prompt_id": pid, "wave_id": wave_id, "repository": f"{ORG_OWNER}/{repo_name}", "category_slug": category_slug, "discussion_id": str(disc_node.get("id") or ""), "discussion_number": int(disc_node.get("number") or 0), "discussion_url": disc_url, "author_login": str((disc_node.get("author") or {}).get("login") or ""), "prompt_sha256": prompt_sha, "published_at_utc": pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "expires_at_utc": exp_dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "verdict": compute_dao_prompt_verdict(dev_net, tot_net, is_expired), "developer_plus_net_units": dev_net, "total_net_units": tot_net, "voter_count": len(votes), "votes": votes}

def publish_and_tally_dao_prompts(hub_root: Path = HUB_ROOT, token: str = "", wave_id: str = "WAVE-01", allow_network: bool = True, gql_fn=None) -> dict[str, Any]:
    rw = json.loads((hub_root / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8")) if (hub_root / "ledger/sheets/remediation_waves.json").is_file() else {"rows": []}
    bank = json.loads((hub_root / "ledger/inquiry_questions_bank.json").read_text(encoding="utf-8")) if (hub_root / "ledger/inquiry_questions_bank.json").is_file() else {"questions": []}
    ipb = json.loads((hub_root / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8")) if (hub_root / "ledger/sheets/inquiry_prompt_bench.json").is_file() else {"rows": []}
    questions = list(bank.get("questions") or []); prompt_sha, spec = compute_canonical_prompt_sha256(wave_id, rw.get("rows") or [], [str(q["question_id"]) for q in questions])
    synth_txt = next((str(r[1]) for r in (ipb.get("rows") or []) if len(r) > 1 and str(r[0]) == "BASELINE_WAVE01_PROMPT"), f"TARGET_WAVE: {wave_id}")
    if allow_network:
        for cid, slug in sorted(load_contributor_bindings(hub_root)[2].items()): crawl_citizen_profile(cid, hub_root, fallback_tier_slug=slug, allow_network=True, persist_cache=True)
    call_gql, pid, out_path = (gql_fn or (lambda q, v: github_graphql(token, q, v))), f"PROMPT-{wave_id}", hub_root / "ledger/dao_prompt_votes.json"
    prev_doc = json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else {}
    if not allow_network or not (token or gql_fn): return prev_doc or {"schema_version": "1.0.0", "prompts": {}}
    chosen_node, chosen_repo, chosen_cat = None, "", ""
    for repo_name, repo_id, cat_id, cat_slug in DAO_TARGETS:
        st, doc = call_gql(LIST_Q, {"owner": ORG_OWNER, "name": repo_name, "cat": cat_id})
        nodes = (((doc.get("data") or {}).get("repository") or {}).get("discussions") or {}).get("nodes")
        if st != 200 or nodes is None: continue
        hit = next((n for n in nodes if isinstance(n, dict) and (f"[DAO-PROMPT-VOTE] {pid}" in str(n.get("title") or "") or f'"prompt_id":"{pid}"' in str(n.get("body") or ""))), None)
        if not hit:
            now_u = datetime.now(timezone.utc); pub_s, exp_s = now_u.strftime("%Y-%m-%dT%H:%M:%SZ"), (now_u + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
            cst, cdoc = call_gql(CREATE_M, {"repoId": repo_id, "catId": cat_id, "title": f"[DAO-PROMPT-VOTE] {pid} — Decentralized Remediation Wave 01 (24h Had-e-Tasar Vote)", "body": build_discussion_markdown(wave_id, prompt_sha, pub_s, exp_s, questions, synth_txt, spec)})
            hit = (((cdoc.get("data") or {}).get("createDiscussion") or {}).get("discussion")) if cst == 200 else None
            if not hit: continue
        elif (old_m := PROMPT_SHA_RE.search(str(hit.get("body") or ""))) is None or old_m.group(1).lower() != prompt_sha.lower():
            pub_dt = datetime.fromisoformat(str(hit.get("createdAt") or "2026-12-27T00:00:00Z").replace("Z", "+00:00")).astimezone(timezone.utc)
            call_gql(UPDATE_M, {"id": hit["id"], "body": build_discussion_markdown(wave_id, prompt_sha, pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ"), (pub_dt + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ"), questions, synth_txt, spec)})
        chosen_node, chosen_repo, chosen_cat = hit, repo_name, cat_slug; break
    if not chosen_node: return prev_doc or {"schema_version": "1.0.0", "prompts": {}}
    rec = tally_discussion_votes(wave_id, chosen_node, prompt_sha, hub_root, repo_name=chosen_repo, category_slug=chosen_cat, allow_network=allow_network)
    prompts = {**(prev_doc.get("prompts") or {}), wave_id: rec}
    digest = hashlib.sha256(json.dumps(prompts, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    new_doc = {"schema_version": "1.0.0", "task_uid": "MR-GOV-DAO-PROMPT-VOTING-01", "content_sha256": digest, "prompts": prompts}
    if prev_doc.get("content_sha256") != digest: out_path.write_text(json.dumps(new_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return new_doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--publish-and-tally", action="store_true"); ap.add_argument("--wave-id", default="WAVE-01")
    args = ap.parse_args()
    if args.publish_and_tally: print(json.dumps(publish_and_tally_dao_prompts(HUB_ROOT, os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "", wave_id=args.wave_id), indent=2, ensure_ascii=False))
