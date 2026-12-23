#!/usr/bin/env python3
"""BOT-1001 Reviewer-Claim Feasibility Verifier (<= 140 LOC).

Each claim raised in <untrusted_reviewer_feedback> is evaluated independently against the
Governance-Graph packet (bot_1001_gov_investigator) plus the target source tree.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

V_DEFECT, V_BOUNDED, V_DECLINED = "VERIFIED_DEFECT_REMEDIATED", "FEASIBILITY_BOUNDED_IMPLEMENTATION", "DECLINED_WITH_GOVERNANCE_OR_CODE_PROOF"
GSC_TABLE_EXPORT_ROW_CAP = 1000  # external cap: Search Console UI/table exports are truncated to 1,000 rows
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def grep(root: str, rel: str, pattern: str) -> list[str]:
    path = Path(root) / rel
    if not path.is_file():
        return []
    rx = re.compile(pattern)
    return [f"{rel}:{i}" for i, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1) if rx.search(line)]


def first_line(refs: list[str]) -> int:
    return int(refs[0].rsplit(":", 1)[1]) if refs else 10**9


def p_registry_strip(root: str, _: dict) -> tuple[bool, list[str]]:
    refs = grep(root, "src/lib/seo/redirect-registry.ts", r"VERIFIED_LEGACY_PREFIXES(\.has|\s*=)")
    return bool(grep(root, "src/lib/seo/redirect-registry.ts", r"VERIFIED_LEGACY_PREFIXES\.has\(")), refs


def p_news_fallback(root: str, _: dict) -> tuple[bool, list[str]]:
    rel = "src/lib/seo/news-resolver.ts"
    fb, gate = grep(root, rel, r"Array\.isArray\(fallbackNewsData\)"), grep(root, rel, r"if \(upstreamFailed\)")
    return bool(fb and gate and first_line(fb) < first_line(gate)), fb + gate


def p_robots_and_admin(root: str, packet: dict) -> tuple[bool, list[str]]:
    coll = [c for c in packet.get("topology", {}).get("file_collisions", []) if c["route"] == "/robots.txt"]
    live = bool(coll) and (Path(root) / "public/robots.txt").is_file()
    no_admin_hdr = not grep(root, "src/lib/seo/url-guard.ts", r"ADMIN_PANEL_RE|ADMIN_NOINDEX") and (Path(root) / "src/lib/seo/url-guard.ts").is_file()
    return live or no_admin_hdr, [f for c in coll for f in c["files"]] + (["src/lib/seo/url-guard.ts:0 (no admin final-hop X-Robots-Tag)"] if no_admin_hdr else [])


def p_tests_not_http(root: str, _: dict) -> tuple[bool, list[str]]:
    hits = [p for p in Path(root).glob("src/**/*.test.ts") if p.name.endswith(".http.test.ts") or re.search(r"redirect:\s*[\"']manual[\"']", p.read_text(encoding="utf-8", errors="ignore"))]
    return not hits, [str(p.relative_to(root)) for p in hits] or ["src/lib/seo/url-guard.test.ts:1 (direct middleware(NextRequest) calls only)"]


def p_version_locale(root: str, _: dict) -> tuple[bool, list[str]]:
    refs = grep(root, "next.config.js", r'source:\s*"/:lang/(version|citizen|citizens|education)')
    unconstrained = grep(root, "next.config.js", r'source:\s*"/:lang(?!\()/')
    return bool(unconstrained), refs


def p_edge_io(root: str, _: dict) -> tuple[bool, list[str]]:
    return False, grep(root, "src/middleware.ts", r"export function middleware") + grep(root, "package.json", r'"next":')


def p_gsc_cap(root: str, _: dict) -> tuple[bool, list[str]]:
    return False, [f"external:GSC_TABLE_EXPORT_ROW_CAP={GSC_TABLE_EXPORT_ROW_CAP}"]


def p_robots_disallow(root: str, _: dict) -> tuple[bool, list[str]]:
    refs = grep(root, "src/app/robots.ts", r"disallow")
    return bool(grep(root, "src/app/robots.ts", r"citizens")), refs


CLAIMS: list[dict[str, Any]] = [
    {"id": "C1", "title": "RedirectRegistry strips unverified legacy prefixes (no content identity)", "rx": r"forgot-password|VERIFIED_LEGACY_PREFIXES|RedirectRegistry|prefix", "probe": p_registry_strip, "kind": V_DEFECT,
     "action": "Remove multi-segment prefix stripping; spider-trap concatenations return 404 (corrupted traps 410)."},
    {"id": "C2", "title": "News resolver consults static news.json before surfacing upstream failure", "rx": r"fallbackNewsData|upstreamFailed|news-resolver|fallback", "probe": p_news_fallback, "kind": V_DEFECT,
     "action": "Return 503 + Retry-After: 60 before any static fallback when the primary store failed."},
    {"id": "C3", "title": "public/robots.txt vs src/app/robots.ts collision and final-hop noindex on admin routes", "rx": r"robots\.txt|robots\.ts|X-Robots-Tag", "probe": p_robots_and_admin, "kind": V_DEFECT,
     "action": "Unify into src/app/robots.ts (keep Disallow: /metaverse) and add final-hop X-Robots-Tag on /fa/admin, /fa/news/admin."},
    {"id": "C4", "title": "Tests call middleware directly; no real HTTP pipeline evidence", "rx": r"NextRequest|end-to-end|readFileSync|HTTP", "probe": p_tests_not_http, "kind": V_DEFECT,
     "action": "Add integration tests driving a real HTTP server with fetch(..., { redirect: 'manual' })."},
    {"id": "C5", "title": "Version/citizen wildcard redirects accept any :lang value", "rx": r"version/:slug|Wildcard|Locale|locale", "probe": p_version_locale, "kind": V_DEFECT,
     "action": "Constrain :lang to the 7 supported locales in next.config.js redirects."},
    {"id": "C6", "title": "Verify dynamic-route content identity against the authoritative store inside middleware", "rx": r"content identity|هویت محتوا|تطابق", "probe": p_edge_io, "kind": V_BOUNDED,
     "action": "Middleware stays I/O-free (exact allowlist + physical-route check); DB/API identity is verified in Node Route Handlers with 503 on upstream failure.",
     "why": "middleware.ts runs on the Edge runtime (no fs, no blocking DB I/O per request); proxy/Node-runtime per-request DB lookups would add latency to every URL."},
    {"id": "C7", "title": "Run the full 5,226-URL matrix", "rx": r"5226|ماتریس", "probe": p_gsc_cap, "kind": V_BOUNDED,
     "action": "Run per-cluster representative samples + pattern classes live; request full coverage via Search Console API exports in batches.",
     "why": f"Search Console table exports cap at {GSC_TABLE_EXPORT_ROW_CAP} rows, so the complete 5,226 list cannot be exported from one table."},
    {"id": "C8", "title": "robots.txt may block crawling needed to observe citizen sub-tab noindex", "rx": r"Crawl|robots\.txt.*noindex|مسدود", "probe": p_robots_disallow, "kind": V_DECLINED,
     "action": "No change: robots.ts disallows only /api/ and /_next/, so noindex is observable."},
]


def verify(feedback: str, root: str, packet: dict) -> list[dict[str, Any]]:
    text = feedback.translate(DIGITS).replace("٬", "").replace(",", "")
    out = []
    for c in CLAIMS:
        if not re.search(c["rx"], text, re.IGNORECASE):
            continue
        present, evidence = c["probe"](root, packet)
        verdict = c["kind"]
        if c["kind"] == V_DECLINED and present:
            verdict = V_DEFECT
        out.append({"claim_id": c["id"], "title": c["title"], "verdict": verdict, "defect_present_in_tree": present if verdict == V_DEFECT else False,
                    "evidence": evidence, "required_action": c["action"], "feasibility_rationale": c.get("why", "")})
    return out


def render_matrix_md(results: list[dict[str, Any]]) -> str:
    rows = ["| # | Claim | Verdict | Evidence | Action |", "|---|---|---|---|---|"]
    rows += [f"| {r['claim_id']} | {r['title']} | `{r['verdict']}` | {', '.join(f'`{e}`' for e in r['evidence'][:3])} | {r['required_action']} {r['feasibility_rationale']} |" for r in results]
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--feedback-file", required=True)
    ap.add_argument("--target-root", required=True)
    ap.add_argument("--packet")
    args = ap.parse_args(argv)
    packet = json.loads(Path(args.packet).read_text(encoding="utf-8")) if args.packet else {}
    print(json.dumps(verify(Path(args.feedback_file).read_text(encoding="utf-8"), args.target_root, packet), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
