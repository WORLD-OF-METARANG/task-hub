"""Companion module profile_header_renderer for rebuild_ledgers.py."""
from __future__ import annotations

from ledger_rebuilder.slice_01 import build_net_xp_badge, format_xp_mathjax
from ledger_rebuilder.slice_02 import build_claim_status_badge
from ledger_rebuilder.slice_03 import resolve_tier_badge
from ledger_rebuilder.slice_06 import compute_contributor_kpi, resolve_unclaimed_identity_label
def _render_profile_sections_1_to_2(st, roster_map=None):
    gh = st["github"]
    cid = st["citizen_id"]
    is_unclaimed = bool(st["is_unclaimed"])
    net_xp = round(float(st["total_xp"]), 1)
    live_xp = round(float(st["live_xp"]), 1)
    hist_xp = round(float(st["historical_xp"]), 1)
    sup_xp = round(float(st.get("supervisor_xp", 0.0)), 1)
    penalty_xp = round(float(st["penalty_xp"]), 1)
    author_pen_xp = round(float(st["author_penalty_xp"]), 1)
    pm_pen_xp = round(float(st["preview_miss_xp"]), 1)
    kpi_type, kpi_score = compute_contributor_kpi(st)
    tier_label, _, _ = resolve_tier_badge(net_xp)
    repos_set = sorted(st["repos_touched"])
    ht_count = len(st.get("historical_task_uids") or set()) or len(st["historical_deliveries"])
    unique_live_tasks = len(st.get("unique_live_task_uids") or {str(c.get("task_uid") or "").strip().upper() for c in st["completed"] if c.get("task_uid")})
    total_live_prs = len(st["completed"])
    sup_reviews = list(st.get("supervisor_reviews") or [])
    sup_awarded_cnt = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() == "AWARDED_DEFECT_FREE")

    unclaimed_label = resolve_unclaimed_identity_label(gh, roster_map)
    header_id = f"@{gh} ({unclaimed_label})" if is_unclaimed else f"`{cid}` (@{gh})"
    net_badge = build_net_xp_badge(net_xp)
    status_badge = build_claim_status_badge(cid, gh, is_unclaimed=is_unclaimed, roster_map=roster_map)

    pl = [
        f"# رزومه بین‌المللی متن‌باز — {header_id}\n",
        f"{net_badge} {status_badge}\n",
        "**Verified International Open-Source Engineering Portfolio — `WORLD-OF-METARANG`**\n",
        f"- **ارگانیزیشن مرجع (Organization):** [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG)",
        f"- **شناسه شهروندی (Citizen-ID):** `{unclaimed_label if is_unclaimed else cid}`",
        f"- **نشان سطح تخصصی (Engineering Tier):** {tier_label}",
        f"- **تراز خالص کل XP (Net XP Balance):** {format_xp_mathjax(net_xp)}",
        f"  - امتیاز زنده `task-hub` (Live Verified XP): {format_xp_mathjax(live_xp)}",
        f"  - امتیاز تاریخی تاییدشده (Historical-Verified Task XP): {format_xp_mathjax(hist_xp)}",
        f"  - امتیاز بازبینی، ضمانت کد و داوری نهایی سرپرست — ۲۰٪ (Supervisor/Arbiter Review XP): {format_xp_mathjax(sup_xp)}",
        f"  - جرائم پاسخگویی فعال (Active Accountability Penalties): {format_xp_mathjax(penalty_xp)} (Author: {format_xp_mathjax(author_pen_xp)} · Preview Miss 33%: {format_xp_mathjax(pm_pen_xp)})",
        f"- **شاخص کیفیت مهندسی ({kpi_type}):** `{kpi_type}: {kpi_score:.1f}/100`",
        f"- **دامنه مشارکت (Activity Footprint):** `✅ {unique_live_tasks} Tasks ({total_live_prs} PRs)` · `📜 {ht_count} HT-*` · `🏛 All-Time {unique_live_tasks + ht_count} Tasks / {total_live_prs + ht_count} Deliveries` · `{sup_awarded_cnt}` بازبینی داوری سرپرست (+20%) · `{len(st['accountability_incidents'])}` خطای منتسب · `{len(st['preview_miss_records'])}` Preview Miss در `{len(repos_set)}` مخزن (`{', '.join(repos_set) or '-'}`)\n",
    ]

    if is_unclaimed:
        pl.extend([
            "> 🪪 **پروفایل Unclaimed (در انتظار اتصال شناسه شهروندی):** با مرج اولین Pull Request شامل `Citizen-ID: HM-XXXXXXX` در هر یک از مخازن `WORLD-OF-METARANG`، تمام تسک‌های تاریخی (`HT-*`)، امتیاز داوری سرپرست و کارنامه پاسخگویی این صفحه به‌صورت خودکار به رزومه رسمی `contributors/profiles/HM-XXXXXXX.md` منتقل شده و فایل `contributors/profiles/" + gh + ".md` حذف می‌گردد.\n",
        ])

    # Section 1: Live Verified Deliveries
    pl.append("## ۱. تسک‌های زنده و ارزیابی‌های تخصصی AI | Live Task-Hub Deliveries & AI Audits\n")
    if st["completed"]:
        eval_prefix = "../evaluations"
        pl.extend([
            "| شناسه تسک | مخزن | شاخه علمی | امتیاز پایه | ضریب KPI | امتیاز نهایی | سند ارزیابی AI | لینک PR |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        for c in st["completed"]:
            eval_link = f"[کارنامه AI]({eval_prefix}/{cid}/{c['task_uid']}.md)" if c.get("evaluation_path") else "-"
            pl.append(
                f"| `{c['task_uid']}` | `{c['target_repo']}` | `{c['science_branch']}` | {c['base_score']} | {c['q_exec']} | {format_xp_mathjax(c['final_score'])} | {eval_link} | [PR]({c['pr_url']}) |"
            )
        pl.append("")
    else:
        pl.append("> هنوز تسک زنده جدیدی پس از راه‌اندازی `task-hub` برای این حساب ثبت نشده است.\n")

    # Section 2: Historical-Verified Deliveries (with HT-*, multi-author share_pct%, pool XP, awarded XP)
    pl.append("## ۲. تحویل‌های تاریخی تاییدشده (`HT-*`) | Historical-Verified Tasks (100% PR / Multi-Author Split / 50% Direct Push)\n")
    if st["historical_deliveries"]:
        merged_pr_items = [d for d in st["historical_deliveries"] if d.get("delivery_mode") == "merged_pr"]
        dp_items = [d for d in st["historical_deliveries"] if d.get("delivery_mode") == "direct_push"]
        multi_items = [d for d in merged_pr_items if d.get("is_multi_author")]
        dp_raw_sum = sum(float(d.get("base_xp", 0.0)) for d in dp_items)
        dp_awd_sum = sum(float(d.get("awarded_xp", 0.0)) for d in dp_items)
        pr_awd_sum = sum(float(d.get("awarded_xp", 0.0)) for d in merged_pr_items)
        pl.append(
            f"- **جمع‌بندی تاریخی:** `{len(merged_pr_items)}` PR مرج‌شده (`{len(multi_items)}` چندنفره → {format_xp_mathjax(pr_awd_sum)}) + `{len(dp_items)}` گروه پوش مستقیم (`50%` از `{dp_raw_sum:,.1f} XP` پایه → {format_xp_mathjax(dp_awd_sum)})\n"
        )
        pl.extend([
            "| شناسه تسک تاریخی (`HT-*`) | مخزن | تاریخ | سطح | سهم (`share_pct%`) | استخر پایه و تفکیک امتیاز (EN / FA) | امتیاز نهایی | مرجع |",
            "| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: |",
        ])
        for d in sorted(st["historical_deliveries"], key=lambda x: (x.get("merged_at") or "", x.get("historical_task_uid") or x.get("delivery_uid") or ""), reverse=True):
            mode = d.get("delivery_mode", "merged_pr")
            base_v = float(d.get("pool_base_xp", d.get("base_xp", 0.0)))
            awd_v = float(d.get("awarded_xp", 0.0))
            share_v = float(d.get("share_pct", 100.0))
            ht_id = d.get("historical_task_uid") or d.get("delivery_uid") or "-"
            if mode == "direct_push":
                detail_txt = f"50% of {base_v:,.0f} XP → +{awd_v:,.1f} XP (Direct Push) / ۵۰٪ از {base_v:,.0f} امتیاز پایه ← +{awd_v:,.1f} XP (پوش مستقیم)"
                if d.get("mass_format_capped"):
                    detail_txt += " · `L1 Format Cap`"
                ref_lbl = f"[Commit ({d.get('commit_count', len(d.get('commit_shas', [])))}c)]({d.get('pr_url', '')})"
            elif d.get("is_multi_author") or share_v < 99.99:
                detail_txt = f"{share_v:.2f}% share of {base_v:,.0f} XP pool → +{awd_v:,.1f} XP (Multi-Author PR) / سهم {share_v:.2f}٪ از استخر {base_v:,.0f} XP ← +{awd_v:,.1f} XP"
                ref_lbl = f"[PR #{d.get('pr_number')}]({d.get('pr_url', '')})"
            else:
                detail_txt = f"100% of {base_v:,.0f} XP → +{awd_v:,.1f} XP (Merged PR) / ۱۰۰٪ از {base_v:,.0f} امتیاز پایه ← +{awd_v:,.1f} XP (PR مرج‌شده)"
                if d.get("mass_format_capped"):
                    detail_txt += " · `L1 Format Cap`"
                ref_lbl = f"[PR #{d.get('pr_number')}]({d.get('pr_url', '')})"
            dt = str(d.get("merged_at") or "")[:10]
            pl.append(
                f"| `{ht_id}` | `{d.get('target_repo')}` | {dt} | `{d.get('tier')}` | `{share_v:.2f}%` | {detail_txt} | {format_xp_mathjax(awd_v)} | {ref_lbl} |"
            )
        pl.append("")
    else:
        pl.append("> رکورد تاریخی مجزایی ثبت نشده است.\n")

    return pl, gh, cid, is_unclaimed, penalty_xp, author_pen_xp, pm_pen_xp, sup_reviews, sup_awarded_cnt, sup_xp
