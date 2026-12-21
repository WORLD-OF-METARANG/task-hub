#!/usr/bin/env python3
"""
Per-Specialist Historical Dossier Bale Card Dispatcher (`MR-RESUME-PILOT-01`).

Aggregates each contributor's historical deliveries (Merged PRs 100% vs Direct Pushes 50%),
attributed engineering incidents & Preview Miss (33%) penalties, and cumulative Net XP balance
across WORLD-OF-METARANG, then either:
  - `--dry-run` (DEFAULT): renders exact Persian plain-text Bale cards locally with ZERO network calls.
  - `--send`: dispatches HMAC-SHA256 signed POST requests to `POST /api/historical-specialist-summary`
    with explicit `User-Agent` header (`METARANG_USER_AGENT`) and KV idempotency (`hist_summary_sent:<repo>:<login>`).
"""
import argparse
import hashlib
import hmac
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import rebuild_ledgers  # noqa: E402

REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_REPO_SLUG = "web-nextjs"
REPO_TITLES_FA = {
    "web-nextjs": "وب‌سایت و پرتال عمومی متارنگ (Next.js)",
}


def format_xp_num(val):
    num = round(float(val or 0.0), 1)
    if num.is_integer():
        return f"{int(num):,}"
    return f"{num:,.1f}"


def format_signed_xp(val):
    num = round(float(val or 0.0), 1)
    if num > 0:
        return f"+{format_xp_num(num)}"
    if num < 0:
        return f"-{format_xp_num(abs(num))}"
    return "0"


def sign_historical_summary_payload(raw_body_bytes, secret, timestamp=None):
    ts_str = str(int(time.time()) if timestamp is None else int(timestamp))
    signing_input = ts_str.encode("utf-8") + b"." + raw_body_bytes
    digest = hmac.new(str(secret).encode("utf-8"), signing_input, hashlib.sha256).hexdigest()
    return ts_str, f"sha256={digest}"


def build_specialist_summary_payloads(repo_slug=DEFAULT_REPO_SLUG, hub_root=REPO_ROOT):
    hub_root = pathlib.Path(hub_root)
    clean_repo = repo_slug.replace("WORLD-OF-METARANG/", "").strip().lower()

    completions_doc = rebuild_ledgers.load_json(hub_root / "ledger/verified-completions.json")
    historical_path = hub_root / "ledger/historical-deliveries.json"
    historical_doc = rebuild_ledgers.load_json(historical_path) if historical_path.exists() else {"deliveries": []}
    supervisor_path = hub_root / "ledger/supervisor-reviews.json"
    supervisor_doc = rebuild_ledgers.load_json(supervisor_path) if supervisor_path.exists() else {"reviews": []}
    accountability_path = hub_root / "ledger/accountability-log.json"
    accountability_doc = rebuild_ledgers.load_json(accountability_path) if accountability_path.exists() else {"records": []}
    registry = rebuild_ledgers.load_json(hub_root / "schema/repo-registry.json")

    dual = rebuild_ledgers.compute_dual_ledger_stats(
        completions_doc,
        historical_doc,
        accountability_doc,
        registry=registry,
        supervisor_doc=supervisor_doc,
    )
    ranked = dual["ranked"]
    total_contributors = len(ranked)
    rank_by_key = {st["profile_key"]: idx for idx, st in enumerate(ranked, start=1)}

    # Collect per-specialist metrics scoped to target repo + cumulative org Net XP
    specialists = {}
    for st in ranked:
        gh = st["github"]
        key = st["profile_key"]
        repo_hist = [
            d for d in st["historical_deliveries"]
            if str(d.get("target_repo", "")).strip().lower() == clean_repo
        ]
        repo_inc = [
            r for r in st["accountability_incidents"]
            if str(r.get("pilot_repo") or r.get("repository", "")).replace("WORLD-OF-METARANG/", "").strip().lower() == clean_repo
        ]
        repo_pm = [
            r for r in st["preview_miss_records"]
            if str(r.get("pilot_repo") or r.get("repository", "")).replace("WORLD-OF-METARANG/", "").strip().lower() == clean_repo
        ]
        if not repo_hist and not repo_inc and not repo_pm:
            continue

        merged_prs = [d for d in repo_hist if d.get("delivery_mode") == "merged_pr"]
        direct_pushes = [d for d in repo_hist if d.get("delivery_mode") == "direct_push"]
        merged_pr_xp = round(sum(float(d.get("awarded_xp", 0.0)) for d in merged_prs), 1)
        direct_push_raw_xp = round(sum(float(d.get("base_xp", 0.0)) for d in direct_pushes), 1)
        direct_push_xp = round(sum(float(d.get("awarded_xp", 0.0)) for d in direct_pushes), 1)
        hist_xp = round(merged_pr_xp + direct_push_xp, 1)

        incidents_xp = round(sum(float(r.get("active_xp_penalty", 0.0)) for r in repo_inc), 1)
        preview_miss_xp = round(sum(float(r.get("preview_miss_xp", 0.0)) for r in repo_pm), 1)
        total_penalty_xp = round(incidents_xp + preview_miss_xp, 1)

        net_xp = round(float(st["total_xp"]), 1)
        tier_label, tier_slug, _ = rebuild_ledgers.resolve_tier_badge(net_xp)
        is_unclaimed = bool(st["is_unclaimed"])
        cid = st["citizen_id"]
        resume_url = rebuild_ledgers.build_profile_url(cid, gh, is_unclaimed=is_unclaimed)

        specialists[gh.lower()] = {
            "schema_version": "1.0.0",
            "idempotency_key": f"hist_summary_sent:{clean_repo}:{gh.lower()}",
            "repo_slug": clean_repo,
            "repo_title_fa": REPO_TITLES_FA.get(clean_repo, clean_repo),
            "github_login": gh,
            "citizen_id": cid if not is_unclaimed else "PENDING_CITIZEN_ID",
            "is_unclaimed": is_unclaimed,
            "historical_deliveries_count": len(repo_hist),
            "merged_pr_count": len(merged_prs),
            "merged_pr_xp": merged_pr_xp,
            "direct_push_count": len(direct_pushes),
            "direct_push_raw_xp": direct_push_raw_xp,
            "direct_push_xp": direct_push_xp,
            "historical_xp": hist_xp,
            "live_task_hub_xp": round(float(st["live_xp"]), 1),
            "incidents_count": len(repo_inc),
            "incidents_xp": incidents_xp,
            "preview_miss_count": len(repo_pm),
            "preview_miss_xp": preview_miss_xp,
            "total_penalty_xp": total_penalty_xp,
            "assigned_bug_issues_count": len({r.get("finding_id") for r in repo_inc if r.get("finding_id")}),
            "self_remediation_forgiveness_pct": 75,
            "cumulative_net_xp": net_xp,
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "leaderboard_rank": rank_by_key.get(key, total_contributors),
            "total_contributors": total_contributors,
            "resume_url": resume_url,
        }

    return sorted(
        specialists.values(),
        key=lambda p: (-float(p["cumulative_net_xp"]), p["github_login"].lower()),
    )


def render_historical_specialist_card_preview(payload):
    repo_title_fa = payload.get("repo_title_fa") or payload["repo_slug"]
    gh = payload["github_login"]
    is_unclaimed = bool(payload.get("is_unclaimed"))
    cid_display = (
        "در انتظار ثبت شناسه شهروندی — پروفایل Unclaimed"
        if is_unclaimed
        else str(payload.get("citizen_id", ""))
    )
    lines = [
        f"📋 کارنامه جامع تاریخی و پاسخگویی مهندسی متخصص | {repo_title_fa}",
        "━━━━━━━━━━━━━━━━━━━━",
        f"🏛 مخزن پایلوت: WORLD-OF-METARANG/{payload['repo_slug']}",
        f"👤 متخصص: @{gh} | شناسه شهروندی: {cid_display}",
        f"📦 تحویل‌های تاریخی تاییدشده ({payload['historical_deliveries_count']} مورد): +{format_xp_num(payload['historical_xp'])} XP",
        f"  ▫️ پول‌ریکوئست‌های مرج‌شده (100%): {payload['merged_pr_count']} مورد ← +{format_xp_num(payload['merged_pr_xp'])} XP",
        f"  ▫️ پوش مستقیم روی main (50%): {payload['direct_push_count']} مورد ← +{format_xp_num(payload['direct_push_xp'])} XP (۵۰٪ از {format_xp_num(payload['direct_push_raw_xp'])} XP پایه)",
        f"⚖️ کارنامه پاسخگویی و خطاهای فنی (GOV-PROTO-2026-001): {format_signed_xp(payload['total_penalty_xp'])} XP",
        f"  ▫️ خطاهای مهندسی منتسب (Author Incidents): {payload['incidents_count']} مورد ({format_signed_xp(payload['incidents_xp'])} XP)",
        f"  ▫️ مسئولیت بازبینی/مرج (Preview Miss 33%): {payload['preview_miss_count']} مورد ({format_signed_xp(payload['preview_miss_xp'])} XP)",
    ]
    if payload["incidents_count"] > 0 or payload["assigned_bug_issues_count"] > 0:
        lines.append(
            f"  🛡️ بخشودگی خوداصلاحی (75% Self-Remediated): با رفع {payload['assigned_bug_issues_count']} باگ منتسب‌شده همراه با تست رگرسیون و عبور از ۴ گیت CI، ۷۵٪ از جریمه بخشوده شده و نشان Self-Remediated ثبت می‌شود."
        )
    else:
        lines.append("  ✅ بدون خطای منتسب باز در این مخزن (سازوکار 75% Self-Remediated فعال است).")

    lines.extend([
        f"💎 تراز خالص کل XP در WORLD-OF-METARANG: {format_signed_xp(payload['cumulative_net_xp'])} XP (زنده: +{format_xp_num(payload['live_task_hub_xp'])} | تاریخی: +{format_xp_num(payload['historical_xp'])} | جرائم فعال: {format_signed_xp(payload['total_penalty_xp'])})",
        f"🎖 سطح تخصصی و رتبه فعلی: {payload['developer_level']} | رتبه #{payload['leaderboard_rank']} از {payload['total_contributors']}",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📘 لینک مستقیم رزومه گیت‌هاب: {payload['resume_url']}",
    ])
    if is_unclaimed:
        lines.append(
            "🪪 راهنمای اتصال خودکار رزومه: با مرج اولین PR شامل Citizen-ID: HM-XXXXXXX، پروفایل Unclaimed شما به‌صورت خودکار به رزومه رسمی متصل می‌شود."
        )
    return "\n".join(lines)


def post_signed_historical_summary(payload, endpoint_url, hmac_secret, timeout=15):
    if not endpoint_url or not hmac_secret:
        return {"ok": False, "skipped": True, "reason": "missing_url_or_secret"}
    raw_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ts_str, sig_header = sign_historical_summary_payload(raw_bytes, hmac_secret)
    req = urllib.request.Request(
        endpoint_url,
        data=raw_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": rebuild_ledgers.METARANG_USER_AGENT,
            "X-MetaRang-Signature-256": sig_header,
            "X-MetaRang-Timestamp": ts_str,
            "X-MetaRang-Delivery-Id": payload["idempotency_key"],
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body_text = resp.read().decode("utf-8", errors="replace")
            return {"ok": 200 <= resp.status < 300, "status": resp.status, "body": body_text}
    except urllib.error.HTTPError as err:
        return {"ok": False, "status": err.code, "error": err.read().decode("utf-8", errors="replace")}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render or dispatch per-specialist historical Bale summary cards.")
    parser.add_argument("--repo", default=DEFAULT_REPO_SLUG, help="Pilot repository slug (default: web-nextjs).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Render cards locally without dispatching (default).")
    mode.add_argument("--send", action="store_true", help="Dispatch signed HMAC-SHA256 POSTs to Bale Router.")
    parser.add_argument("--login", default="", help="Optional single @github_login filter.")
    parser.add_argument("--endpoint", default=os.environ.get("BALE_ROUTER_HIST_SUMMARY_URL", ""), help="Bale router POST /api/historical-specialist-summary URL.")
    args = parser.parse_args(argv)

    payloads = build_specialist_summary_payloads(repo_slug=args.repo)
    if args.login:
        target = args.login.lstrip("@").lower()
        payloads = [p for p in payloads if p["github_login"].lower() == target]

    if not args.send:
        print(f"=== DRY-RUN Per-Specialist Historical Bale Cards ({args.repo} — {len(payloads)} specialists) ===\n")
        for idx, p in enumerate(payloads, start=1):
            print(f"--- Card {idx}/{len(payloads)} [{p['idempotency_key']}] ---")
            print(render_historical_specialist_card_preview(p))
            print()
        return 0

    hmac_secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if not args.endpoint or not hmac_secret:
        print("ERROR: --send requires --endpoint (or BALE_ROUTER_HIST_SUMMARY_URL) and XP_AWARD_HMAC_SECRET.", file=sys.stderr)
        return 2

    for p in payloads:
        res = post_signed_historical_summary(p, args.endpoint, hmac_secret)
        print(json.dumps({"github_login": p["github_login"], "idempotency_key": p["idempotency_key"], **res}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
