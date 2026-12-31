#!/usr/bin/env python3
"""24h Had-e-Tasar DAO Prompt Discussion Publisher, Monotonic Voter Guard & Dual Wave Tally (<= 122 LOC)."""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, re, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path: sys.path.insert(0, str(HUB_ROOT / "scripts"))
from sheets_compiler.citizen_impact_crawler import crawl_citizen_profile, load_contributor_bindings, resolve_voter_impact  # noqa: E402
from sheets_compiler.governance_plane_auditor import collect_governance_plane_audit  # noqa: E402
ORG_OWNER = "WORLD-OF-METARANG"
DAO_TARGETS = (("dao-governance", "R_kgDOVN18Ng", "DIC_kwDOVN18Ns4DI3-Q", "public-decisions"), ("task-hub", "R_kgDOWJ8niA", "DIC_kwDOWJ8niM4DNdD-", "general"))
VOTE_CMD_RE = re.compile(r"(?:^|\s)/(approve|veto)\b", re.IGNORECASE)
CLAIMED_CID_RE = re.compile(r"Citizen-ID\s*:\s*([A-Za-z]{2}-\d{5,10})", re.IGNORECASE)
PROMPT_SHA_RE = re.compile(r"PROMPT_SHA256\s*:\s*`?([0-9a-f]{64})`?", re.IGNORECASE)
LIST_Q = "query($owner:String!,$name:String!,$cat:ID!){repository(owner:$owner,name:$name){discussions(first:25,categoryId:$cat,orderBy:{field:CREATED_AT,direction:DESC}){nodes{id number title url createdAt body author{login} reactions(first:100){nodes{content createdAt user{login}}} comments(first:100){nodes{body createdAt author{login} replies(first:50){nodes{body createdAt author{login}}}}}}}}}"
CREATE_M = "mutation($repoId:ID!,$catId:ID!,$title:String!,$body:String!){createDiscussion(input:{repositoryId:$repoId,categoryId:$catId,title:$title,body:$body}){discussion{id number title url createdAt body author{login}}}}"
UPDATE_M = "mutation($id:ID!,$body:String!){updateDiscussion(input:{discussionId:$id,body:$body}){discussion{id number title url createdAt body author{login}}}}"
def github_graphql(token: str, query: str, variables: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    if not token: return 401, {"errors": [{"message": "MISSING_GH_TOKEN"}]}
    try:
        conn = http.client.HTTPSConnection("api.github.com", timeout=25)
        conn.request("POST", "/graphql", body=json.dumps({"query": query, "variables": variables}).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "MetaRang-DAO-Prompt-Engine/2.9"})
        resp = conn.getresponse(); raw = resp.read().decode("utf-8", errors="replace"); st = int(resp.status); conn.close()
        return st, (json.loads(raw) if raw.strip() else {})
    except (OSError, ValueError) as exc: return 503, {"errors": [{"message": type(exc).__name__}]}
def compute_canonical_prompt_sha256(wave_id: str, wave_rows: list[list[Any]], question_ids: list[str]) -> tuple[str, dict[str, Any]]:
    w_rows = [r for r in wave_rows if r and str(r[0]) == wave_id]
    spec = {"wave_id": wave_id, "coupled_repos": [str(r[4]) for r in w_rows], "findings": sorted({f.strip() for r in w_rows for f in str(r[5]).split(",") if f.strip()}), "registered_task_uids": sorted({u.strip() for r in w_rows for u in str(r[6]).split(",") if u.strip()}), "question_ids": list(question_ids)}
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(), spec
def compute_dao_prompt_verdict(dev_plus_net: float, total_net: float, is_expired: bool) -> str:
    if dev_plus_net < 0 or (is_expired and total_net < 0 and dev_plus_net <= 0): return "BLOCKED_BY_DAO_IMPACT"
    if dev_plus_net > 0: return "FINAL_DAO_APPROVED" if is_expired else "APPROVED_FAST_TRACK"
    return "FINAL_DAO_APPROVED" if (is_expired and total_net > 0) else "PENDING_24H_DAO_VOTE"
def build_discussion_markdown(wave_id: str, prompt_sha: str, pub_iso: str, exp_iso: str, questions: list[dict[str, Any]], synth_prompt: str, spec: dict[str, Any]) -> str:
    pid, q_lines = f"PROMPT-{wave_id}", [f"- **{q['question_id']} (`{q['step_stage']}` · {q['arbiter_and_law_codes']}):** {q['question_en']}" for q in questions]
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
        if lg and (m := VOTE_CMD_RE.search(body)) and not lg.lower().endswith("[bot]") and lg.lower() != "world-of-metarang-governance-app":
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
def merge_monotonic_dao_prompt(prev_p: dict[str, Any], tallied: dict[str, Any], now_dt: datetime | None = None) -> dict[str, Any]:
    by_v = {str(v.get("github_voter") or v.get("vote_id") or "").lower(): dict(v) for v in (prev_p.get("votes") or []) if isinstance(v, dict) and (v.get("github_voter") or v.get("vote_id"))}
    for v in (tallied.get("votes") or []):
        if isinstance(v, dict) and (k := str(v.get("github_voter") or v.get("vote_id") or "").lower()) and (k not in by_v or str(v.get("voted_at_utc") or "") >= str(by_v[k].get("voted_at_utc") or "")): by_v[k] = dict(v)
    merged_v = sorted(by_v.values(), key=lambda x: (str(x.get("voted_at_utc") or ""), str(x.get("github_voter") or "").lower()))
    tot_net, dev_net = sum(int(v.get("effective_vote_units") or 0) for v in merged_v), sum(int(v.get("effective_vote_units") or 0) for v in merged_v if v.get("developer_plus", True))
    is_exp = (now_dt or datetime.now(timezone.utc)) >= datetime.fromisoformat(str(tallied.get("expires_at_utc") or prev_p.get("expires_at_utc") or "2026-12-28T00:00:00Z").replace("Z", "+00:00")).astimezone(timezone.utc)
    return {**tallied, "votes": merged_v, "voter_count": len(merged_v), "total_net_units": tot_net, "developer_plus_net_units": dev_net, "verdict": compute_dao_prompt_verdict(dev_net, tot_net, is_exp)}
def publish_and_tally_dao_prompts(hub_root: Path = HUB_ROOT, token: str = "", wave_id: str = "", allow_network: bool = True, gql_fn=None, tally_only: bool = False) -> dict[str, Any]:
    if allow_network and token and gql_fn is None and not tally_only: collect_governance_plane_audit(hub_root, hub_root.parent, token=token)
    rw_rows = [r for r in ((json.loads((hub_root / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8")).get("rows") or []) if (hub_root / "ledger/sheets/remediation_waves.json").is_file() else []) if r and not str(r[0]).startswith("📊")]
    questions = list((json.loads((hub_root / "ledger/inquiry_questions_bank.json").read_text(encoding="utf-8")).get("questions") or [])) if (hub_root / "ledger/inquiry_questions_bank.json").is_file() else []
    ipb_rows = (json.loads((hub_root / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8")).get("rows") or []) if (hub_root / "ledger/sheets/inquiry_prompt_bench.json").is_file() else []
    top_wid, out_path = (str(rw_rows[0][0]) if (rw_rows and rw_rows[0]) else "WAVE-01"), hub_root / "ledger/dao_prompt_votes.json"
    primary_wid, prev_doc = (wave_id or top_wid), (json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else {})
    if not allow_network or not (token or gql_fn): return prev_doc or {"schema_version": "1.0.0", "prompts": {}}
    if gql_fn is None:
        for cid, slug in sorted(load_contributor_bindings(hub_root)[2].items()): crawl_citizen_profile(cid, hub_root, fallback_tier_slug=slug, allow_network=True, persist_cache=True)
    call_gql, qids, prompts = (gql_fn or (lambda q, v: github_graphql(token, q, v))), [str(q["question_id"]) for q in questions], dict(prev_doc.get("prompts") or {})
    top_synth, now_u = next((str(r[1]) for r in ipb_rows if len(r) > 1 and str(r[0]) == "BASELINE_WAVE01_PROMPT" and not str(r[1]).startswith("=")), f"TARGET_WAVE: {primary_wid}"), datetime.now(timezone.utc)
    target_wids = list(dict.fromkeys([w for w in ([primary_wid, *[w for w, p in prompts.items() if isinstance(p, dict) and w != primary_wid]] if not tally_only else list(prompts.keys())) if w]))
    for repo_name, repo_id, cat_id, cat_slug in DAO_TARGETS:
        st, doc = call_gql(LIST_Q, {"owner": ORG_OWNER, "name": repo_name, "cat": cat_id})
        nodes = (((doc.get("data") or {}).get("repository") or {}).get("discussions") or {}).get("nodes")
        if st != 200 or nodes is None:
            if repo_name == "dao-governance" and prompts: break
            continue
        for wid in target_wids:
            pid, (psha, spec) = f"PROMPT-{wid}", compute_canonical_prompt_sha256(wid, rw_rows, qids)
            if not spec["coupled_repos"] and wid in prompts: psha = str(prompts[wid].get("prompt_sha256") or psha)
            synth = top_synth if wid == top_wid else f"TARGET_WAVE: {wid} | COUPLED_REPOS: {', '.join(spec['coupled_repos'])}\nFINDINGS: {', '.join(spec['findings'])}"
            hit = next((n for n in nodes if isinstance(n, dict) and (f"[DAO-PROMPT-VOTE] {pid}" in str(n.get("title") or "") or f'"prompt_id":"{pid}"' in str(n.get("body") or ""))), None)
            if not hit and wid == primary_wid and not tally_only:
                pub_s, exp_s = now_u.strftime("%Y-%m-%dT%H:%M:%SZ"), (now_u + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
                cst, cdoc = call_gql(CREATE_M, {"repoId": repo_id, "catId": cat_id, "title": f"[DAO-PROMPT-VOTE] {pid} — Decentralized Remediation {wid} (24h Had-e-Tasar Vote)", "body": build_discussion_markdown(wid, psha, pub_s, exp_s, questions, synth, spec)})
                hit = (((cdoc.get("data") or {}).get("createDiscussion") or {}).get("discussion")) if cst == 200 else None
            prev_p = prompts.get(wid) if isinstance(prompts.get(wid), dict) else {}
            if hit and prev_p.get("published_at_utc"): hit = {**hit, "createdAt": str(prev_p["published_at_utc"])}
            if hit and not tally_only and spec["coupled_repos"] and ((om := PROMPT_SHA_RE.search(str(hit.get("body") or ""))) is None or om.group(1).lower() != psha.lower()):
                pdt = datetime.fromisoformat(str(hit.get("createdAt") or "2026-12-27T00:00:00Z").replace("Z", "+00:00")).astimezone(timezone.utc)
                call_gql(UPDATE_M, {"id": hit["id"], "body": build_discussion_markdown(wid, psha, pdt.strftime("%Y-%m-%dT%H:%M:%SZ"), (pdt + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ"), questions, synth, spec)})
            if hit:
                tallied = tally_discussion_votes(wid, hit, psha, hub_root, repo_name=repo_name, category_slug=cat_slug, allow_network=(gql_fn is None))
                prompts[wid] = {**merge_monotonic_dao_prompt(prev_p, tallied, now_u), "coupled_repos": spec["coupled_repos"] or prev_p.get("coupled_repos") or []}
        break
    digest = hashlib.sha256(json.dumps(prompts, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    new_doc = {"schema_version": "1.0.0", "task_uid": "MR-GOV-DAO-PROMPT-VOTING-01", "content_sha256": digest, "prompts": prompts}
    if prev_doc.get("content_sha256") != digest: out_path.write_text(json.dumps(new_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return new_doc
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--publish-and-tally", action="store_true"); ap.add_argument("--tally-only", action="store_true"); ap.add_argument("--wave-id", default="")
    args = ap.parse_args()
    if args.publish_and_tally or args.tally_only: print(json.dumps(publish_and_tally_dao_prompts(HUB_ROOT, os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "", wave_id=args.wave_id, tally_only=args.tally_only), indent=2, ensure_ascii=False))
