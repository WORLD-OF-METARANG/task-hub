#!/usr/bin/env python3
"""
MR-GOV-OPS-HARDEN-01 — Deterministic Taxonomy Label Inference & Backfill Engine
for WORLD-OF-METARANG/task-hub.

Parses [TASK-UID] / [EP-...], METARANG-HUB-META, target/shared repository references,
tier hints, and repo-registry.json across all active repositories in repo-registry.json to infer and enforce
the full canonical taxonomy label set:
  domain:*, target:<repo>, tier:L1..L4, track:open-source, tech:aligned,
  stage:*, and cross:dual-repo / cross:multi-repo / epic:cross-repo.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ORG = "WORLD-OF-METARANG"
HUB_REPO = "task-hub"

CANONICAL_LABEL_COLORS: dict[str, dict[str, str]] = {
    "domain:ui-ux": {"color": "EC4899", "description": "طراحی رابط و تجربه کاربری"},
    "domain:react": {"color": "06B6D4", "description": "توسعه فرانت‌اند React / Vite"},
    "domain:nextjs": {"color": "0F172A", "description": "توسعه فرانت‌اند Next.js"},
    "domain:golang": {"color": "00ADD8", "description": "میکروسرویس‌های Go و gRPC"},
    "domain:laravel": {"color": "EF4444", "description": "بک‌اند PHP 8.4 / Laravel 13"},
    "domain:unity": {"color": "6366F1", "description": "دنیای سه‌بعدی Unity 6 و سرور بازی"},
    "domain:3d-assets": {"color": "8B5CF6", "description": "مدل‌سازی سه‌بعدی، GLB و KTX2"},
    "domain:blockchain": {"color": "F59E0B", "description": "قرارداد هوشمند Solidity و دائو"},
    "domain:ai-mcp": {"color": "10B981", "description": "هوش مصنوعی، NPC و پروتکل MCP"},
    "domain:gis": {"color": "14B8A6", "description": "نقشه ملی و داده‌های جغرافیایی"},
    "domain:devops": {"color": "475569", "description": "امنیت، گیت CI/CD و زیرساخت"},
    "stage:backlog": {"color": "CBD5E1", "description": "در صف برنامه‌ریزی"},
    "stage:tech-review": {"color": "F97316", "description": "در انتظار تأیید گیت تکنولوژی روز"},
    "stage:blocked": {"color": "DC2626", "description": "مسدود به دلیل پیش‌نیاز تسک مشترک"},
    "stage:scheduled": {"color": "3B82F6", "description": "زمان‌بندی‌شده برای انتقال به مخزن مقصد"},
    "stage:in-progress": {"color": "0284C7", "description": "در حال پیاده‌سازی و بررسی فعال"},
    "stage:dispatched": {"color": "2563EB", "description": "منتقل‌شده به مخزن تخصصی"},
    "stage:completed": {"color": "16A34A", "description": "تکمیل، اعتبارسنجی و ثبت‌شده در رزومه"},
    "tier:L1-starter": {"color": "86EFAC", "description": "سطح ۱ پایه (امتیاز پایه 100)"},
    "tier:L2-standard": {"color": "60A5FA", "description": "سطح ۲ استاندارد (امتیاز پایه 250)"},
    "tier:L3-advanced": {"color": "C084FC", "description": "سطح ۳ تخصصی (امتیاز پایه 500)"},
    "tier:L4-architect": {"color": "F43F5E", "description": "سطح ۴ معماری/پژوهشی (امتیاز پایه 1000)"},
    "track:open-source": {"color": "0D9488", "description": "مشارکت متن‌باز و رزومه بین‌المللی"},
    "tech:aligned": {"color": "64748B", "description": "هم‌تراز با استک فعلی مخزن"},
    "tech:modern": {"color": "0EA5E9", "description": "بهره‌گیری از ابزار مدرن تأییدشده"},
    "tech:proposal": {"color": "E11D48", "description": "پیشنهاد تکنولوژی جدید (نیازمند بررسی معماری)"},
    "cross:dual-repo": {"color": "7C3AED", "description": "تسک هماهنگ دو مخزنی"},
    "cross:multi-repo": {"color": "6D28D9", "description": "تسک هماهنگ چندمخزنی (۳ مخزن یا بیشتر)"},
    "epic:cross-repo": {"color": "7C3AED", "description": "تسک مشترک میان‌مخزنی (Master Epic)"},
}

VALID_DOMAINS = {
    "ui-ux", "react", "nextjs", "golang", "laravel",
    "unity", "3d-assets", "blockchain", "ai-mcp", "gis", "devops",
}

SENTINEL_ALL_REPOS_RE = re.compile(r"^all[-_]\d+[-_]repos$", re.IGNORECASE)
IGNORED_REPO_TOKENS = {"", "none", "n/a", "-", "null", "undefined"}


def _load_domain_meta() -> dict[str, Any]:
    fp = ROOT / "schema" / "repo-domain-metadata.json"
    return json.loads(fp.read_text(encoding="utf-8")) if fp.is_file() else {}


_DOMAIN_META = _load_domain_meta()
TAXONOMY_DOMAIN_OVERRIDES: dict[str, str] = dict(_DOMAIN_META.get("taxonomy_domain_overrides", {}))
HUB_EXEMPT_REPOS: set[str] = set(_DOMAIN_META.get("hub_exempt_repos", []))


def _is_all_repos_sentinel(tok: str) -> bool:
    return bool(SENTINEL_ALL_REPOS_RE.match(str(tok or "").strip()))


def _is_ignored_repo_token(tok: str) -> bool:
    low = str(tok or "").strip().lower()
    return low in IGNORED_REPO_TOKENS or _is_all_repos_sentinel(low)


def load_repo_registry(path: Path | None = None) -> dict[str, Any]:
    fp = path or (ROOT / "schema" / "repo-registry.json")
    return json.loads(fp.read_text(encoding="utf-8"))


def parse_hub_meta(body: str) -> dict[str, Any]:
    m = re.search(r"<!--\s*METARANG-HUB-META\s*(\{.*?\})\s*-->", str(body or ""), flags=re.DOTALL)
    if not m:
        return {}
    try:
        parsed = json.loads(m.group(1))
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def clean_repo_slug(val: Any) -> str:
    s = str(val or "").strip().strip("`")
    s = re.sub(r"^https?://github\.com/[^/]+/", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^WORLD-OF-METARANG/", "", s, flags=re.IGNORECASE)
    parts = re.split(r"[/?#\s]+", s)
    return parts[0].strip() if parts else ""


def map_repo_to_domain(repo_slug: str, repo_entry: dict[str, Any] | None = None) -> str:
    clean = clean_repo_slug(repo_slug).lower()
    if clean in TAXONOMY_DOMAIN_OVERRIDES:
        return TAXONOMY_DOMAIN_OVERRIDES[clean]

    br = str((repo_entry or {}).get("science_branch") or "").strip().lower()
    if br == "ui-ux-design-systems":
        return "ui-ux"
    if br in {"frontend-engineering", "shared-client-runtime-sdk", "frontend-web3-engineering"}:
        return "nextjs"
    if br == "backend-distributed":
        return "golang"
    if br == "3d-spatial-unity":
        return "unity"
    if br == "blockchain-cryptography":
        return "blockchain"
    if br in {"ai-agents-mcp", "ai-codebase-intelligence"}:
        return "ai-mcp"
    return "devops"


def get_label_style(label_name: str) -> dict[str, str]:
    if label_name in CANONICAL_LABEL_COLORS:
        return CANONICAL_LABEL_COLORS[label_name]
    if label_name.startswith("target:"):
        slug = label_name[len("target:"):]
        return {"color": "1D4ED8", "description": f"مخزن مقصد WORLD-OF-METARANG/{slug}"}
    return {"color": "475569", "description": f"MetaRang taxonomy label {label_name}"}


def infer_issue_taxonomy_labels(
    issue: dict[str, Any],
    repo_registry: dict[str, Any],
    hub_repo: str = HUB_REPO,
) -> dict[str, Any]:
    title = str(issue.get("title") or "")
    body = str(issue.get("body") or "")
    existing_meta = parse_hub_meta(body)
    raw_labels = issue.get("labels") or []
    existing_labels = [
        (lbl["name"] if isinstance(lbl, dict) else str(lbl))
        for lbl in raw_labels
        if lbl
    ]
    existing_set = set(existing_labels)

    repo_by_lower: dict[str, dict[str, Any]] = {}
    for r in repo_registry.get("repositories", []):
        slug = str(r.get("name") or r.get("repo_slug") or "").strip()
        if slug:
            repo_by_lower[slug.lower()] = r

    m_uid = re.search(r"\[([A-Z0-9][A-Z0-9-]{2,35})\]", title, flags=re.IGNORECASE)
    task_uid = str(existing_meta.get("task_uid") or (m_uid.group(1) if m_uid else "")).strip().upper()
    is_epic = task_uid.startswith("EP-") or bool(re.search(r"اپیک|\bepic\b", title, flags=re.IGNORECASE))

    target_repo = clean_repo_slug(existing_meta.get("target_repo") or "")
    if not target_repo or _is_ignored_repo_token(target_repo):
        existing_target = next((l for l in existing_labels if l.startswith("target:")), "")
        if existing_target:
            target_repo = existing_target[len("target:"):].strip()

    combined = f"{title}\n{body}"
    if not target_repo or _is_ignored_repo_token(target_repo):
        mentions = [
            m.group(1)
            for m in re.finditer(r"WORLD-OF-METARANG/([a-zA-Z0-9._-]+)", combined)
            if m.group(1).lower() in repo_by_lower
        ]
        non_hub = next((s for s in mentions if s.lower() != hub_repo.lower()), "")
        target_repo = non_hub or (mentions[0] if mentions else "")

    if not target_repo or _is_ignored_repo_token(target_repo):
        lower_combined = combined.lower()
        for lower_slug, entry in repo_by_lower.items():
            if lower_slug in HUB_EXEMPT_REPOS or lower_slug == hub_repo.lower():
                continue
            if lower_slug in lower_combined:
                target_repo = str(entry.get("name") or lower_slug)
                break

    if not target_repo or _is_ignored_repo_token(target_repo):
        target_repo = hub_repo

    target_entry = repo_by_lower.get(target_repo.lower())
    if target_entry and target_entry.get("name"):
        target_repo = str(target_entry["name"])

    raw_shared = str(existing_meta.get("shared_repos") or "")
    shared_tokens = [clean_repo_slug(tok) for tok in re.split(r"[,;]+", raw_shared) if clean_repo_slug(tok)]
    mentions_all_repos = _is_all_repos_sentinel(any(t) for t in shared_tokens) or bool(
        re.search(r"\b(all[-_](39|40)[-_]repos)\b|39 مخزن|40 مخزن|۳۹ مخزن|۴۰ مخزن|12 مخزن|۱۲ مخزن|موج\s*[1-3۱-۳]", title, flags=re.IGNORECASE)
    )
    involved_repos = {target_repo.lower()}
    for tok in shared_tokens:
        if not _is_ignored_repo_token(tok):
            involved_repos.add(tok.lower())

    hint_m = re.search(r"\((\d+)\s*مخزن", title)
    hinted_repo_count = int(hint_m.group(1)) if hint_m else 0

    # Domain label
    domain_label = next((l for l in existing_labels if l.startswith("domain:")), "")
    if not domain_label:
        meta_dom = str(existing_meta.get("domain") or "").strip().lower()
        repo_dom = map_repo_to_domain(target_repo, target_entry)
        if meta_dom in VALID_DOMAINS and (meta_dom != "devops" or repo_dom == "devops"):
            domain_label = f"domain:{meta_dom}"
        elif re.search(r"web3|blockchain|defi|solidity", title, flags=re.IGNORECASE):
            domain_label = "domain:blockchain"
        elif re.search(r"unity|3d world", title, flags=re.IGNORECASE):
            domain_label = "domain:unity"
        elif re.search(r"3d marketplace|3d assets", title, flags=re.IGNORECASE):
            domain_label = "domain:3d-assets"
        elif re.search(r"ui/ux|frontend|i18n", title, flags=re.IGNORECASE):
            domain_label = "domain:ui-ux"
        elif re.search(r"ai\s*&\s*media|mcp|npc", title, flags=re.IGNORECASE):
            domain_label = "domain:ai-mcp"
        elif re.search(r"core backend|sso", title, flags=re.IGNORECASE):
            domain_label = "domain:golang"
        else:
            domain_label = f"domain:{repo_dom}"

    # Tier label
    tier_label = next((l for l in existing_labels if re.match(r"^tier:L[1-4]-", l, flags=re.IGNORECASE)), "")
    if not tier_label:
        meta_tier = str(existing_meta.get("tier") or "").strip()
        body_tier = re.search(r"\b(L1-starter|L2-standard|L3-advanced|L4-architect)\b", combined, flags=re.IGNORECASE)
        if re.fullmatch(r"L[1-4]-[a-z]+", meta_tier, flags=re.IGNORECASE):
            tier_label = f"tier:{meta_tier}"
        elif body_tier:
            tier_label = f"tier:{body_tier.group(1)}"
        elif is_epic or re.search(r"WAVE[1-3]|INTEL-MESH|HARDEN|ENGINE|BOOTSTRAP", task_uid, flags=re.IGNORECASE):
            tier_label = "tier:L4-architect"
        elif re.search(r"REM-\d+|DEDUP|CRON|BALE|SYNC|AUDIT", task_uid, flags=re.IGNORECASE):
            tier_label = "tier:L3-advanced"
        else:
            tier_label = "tier:L2-standard"

    track_label = next((l for l in existing_labels if l.startswith("track:")), "track:open-source")
    tech_label = next((l for l in existing_labels if l.startswith("tech:")), "tech:aligned")

    is_closed = str(issue.get("state") or "open").lower() == "closed"
    has_assignee = bool(issue.get("assignee") or issue.get("assignees"))
    raw_deps = str(existing_meta.get("depends_on") or "").strip()
    has_deps = bool(raw_deps and raw_deps.upper() != "NONE")

    stage_label = next((l for l in existing_labels if l.startswith("stage:")), "")
    if is_closed:
        stage_label = "stage:completed"
    elif not stage_label:
        if has_assignee:
            stage_label = "stage:in-progress"
        elif has_deps:
            stage_label = "stage:blocked"
        else:
            stage_label = "stage:scheduled"

    cross_labels: list[str] = []
    if is_epic:
        cross_labels.append("epic:cross-repo")
    effective_multi = is_epic or mentions_all_repos or len(involved_repos) >= 3 or hinted_repo_count >= 3
    effective_dual = (not effective_multi) and (len(involved_repos) == 2 or hinted_repo_count == 2)
    if effective_multi and "cross:multi-repo" not in existing_set:
        cross_labels.append("cross:multi-repo")
    elif effective_dual and "cross:multi-repo" not in existing_set and "cross:dual-repo" not in existing_set:
        cross_labels.append("cross:dual-repo")

    target_label = f"target:{target_repo}"
    desired = []
    for lbl in [domain_label, target_label, tier_label, track_label, tech_label, stage_label, *cross_labels]:
        if lbl and lbl not in desired:
            desired.append(lbl)

    labels_to_add = [lbl for lbl in desired if lbl not in existing_set]
    labels_to_remove: list[str] = []
    if is_closed:
        for lbl in existing_labels:
            if lbl.startswith("stage:") and lbl != "stage:completed":
                labels_to_remove.append(lbl)
    if effective_multi and "cross:dual-repo" in existing_set:
        labels_to_remove.append("cross:dual-repo")

    return {
        "number": issue.get("number"),
        "task_uid": task_uid,
        "target_repo": target_repo,
        "desired_labels": desired,
        "labels_to_add": labels_to_add,
        "labels_to_remove": sorted(set(labels_to_remove)),
    }


def gh_api(endpoint: str, method: str = "GET", payload: dict[str, Any] | None = None, paginate: bool = False) -> Any:
    cmd = ["gh", "api"]
    if paginate:
        cmd.append("--paginate")
    if method != "GET":
        cmd.extend(["-X", method])
    cmd.append(endpoint)
    input_bytes = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        input_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    proc = subprocess.run(cmd, input=input_bytes, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"gh api {method} {endpoint} failed ({proc.returncode}): {proc.stderr.decode('utf-8', 'replace')}")
    out = proc.stdout.decode("utf-8", "replace").strip()
    if not out:
        return None
    if paginate and out.startswith("[") and "][" in out:
        # Handle concatenated JSON arrays from --paginate
        merged: list[Any] = []
        dec = json.JSONDecoder()
        idx = 0
        while idx < len(out):
            while idx < len(out) and out[idx].isspace():
                idx += 1
            if idx >= len(out):
                break
            chunk, idx = dec.raw_decode(out, idx)
            if isinstance(chunk, list):
                merged.extend(chunk)
            else:
                merged.append(chunk)
        return merged
    return json.loads(out)


def backfill_hub_issues(
    min_issue: int = 74,
    only_issue: int | None = None,
    apply: bool = False,
    org: str = ORG,
    hub_repo: str = HUB_REPO,
) -> list[dict[str, Any]]:
    registry = load_repo_registry()
    if only_issue is not None:
        issues = [gh_api(f"repos/{org}/{hub_repo}/issues/{only_issue}")]
    else:
        raw_items = gh_api(f"repos/{org}/{hub_repo}/issues?state=all&per_page=100", paginate=True) or []
        issues = [
            it for it in raw_items
            if "pull_request" not in it and int(it.get("number", 0)) >= min_issue
        ]
        issues.sort(key=lambda x: int(x.get("number", 0)))

    existing_repo_labels = {
        str(lbl["name"])
        for lbl in (gh_api(f"repos/{org}/{hub_repo}/labels?per_page=100", paginate=True) or [])
        if isinstance(lbl, dict) and lbl.get("name")
    }

    results: list[dict[str, Any]] = []
    for iss in issues:
        plan = infer_issue_taxonomy_labels(iss, registry, hub_repo=hub_repo)
        plan["state"] = iss.get("state")
        plan["applied"] = False
        if apply and (plan["labels_to_add"] or plan["labels_to_remove"]):
            for lbl in plan["labels_to_add"]:
                if lbl not in existing_repo_labels:
                    style = get_label_style(lbl)
                    try:
                        gh_api(
                            f"repos/{org}/{hub_repo}/labels",
                            method="POST",
                            payload={
                                "name": lbl,
                                "color": style["color"],
                                "description": style["description"][:100],
                            },
                        )
                    except RuntimeError:
                        pass
                    existing_repo_labels.add(lbl)
            if plan["labels_to_add"]:
                gh_api(
                    f"repos/{org}/{hub_repo}/issues/{iss['number']}/labels",
                    method="POST",
                    payload={"labels": plan["labels_to_add"]},
                )
            for rm in plan["labels_to_remove"]:
                encoded = urllib.parse.quote(rm, safe="")
                try:
                    gh_api(
                        f"repos/{org}/{hub_repo}/issues/{iss['number']}/labels/{encoded}",
                        method="DELETE",
                    )
                except RuntimeError:
                    pass
            plan["applied"] = True
        results.append(plan)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Infer and enforce canonical taxonomy labels on task-hub issues.")
    parser.add_argument("--min-issue", type=int, default=74, help="Minimum issue number to scan (default: 74).")
    parser.add_argument("--issue", type=int, default=None, help="Single issue number to inspect/enforce.")
    parser.add_argument("--apply", action="store_true", help="Apply missing labels to GitHub (default is dry-run).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    results = backfill_hub_issues(min_issue=args.min_issue, only_issue=args.issue, apply=args.apply)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            status = "APPLIED" if r["applied"] else ("NEEDS_UPDATE" if (r["labels_to_add"] or r["labels_to_remove"]) else "OK")
            print(
                f"#{r['number']} [{r['task_uid']}] ({r['state']}) -> {status} "
                f"+{r['labels_to_add']} -{r['labels_to_remove']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
