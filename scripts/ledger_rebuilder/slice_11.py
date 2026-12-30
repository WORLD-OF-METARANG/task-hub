"""Companion module slice_11 for rebuild_ledgers.py."""
from __future__ import annotations

import re
from ledger_rebuilder.slice_01 import README_END_MARKER, README_START_MARKER, format_xp_mathjax
from ledger_rebuilder.slice_03 import build_profile_rel_path, resolve_tier_badge
from ledger_rebuilder.slice_06 import compute_contributor_kpi, resolve_unclaimed_identity_label
from ledger_rebuilder.slice_10 import README_I18N_LABELS, rank_medal
def build_readme_developer_component(ranked, branch_titles, lang="en", rel_prefix=".", roster_map=None):
    cfg = README_I18N_LABELS.get(lang, README_I18N_LABELS["en"])
    rel = rel_prefix.rstrip("/")
    prof_prefix = f"{rel}/contributors/profiles"
    eval_prefix = f"{rel}/contributors/evaluations"

    lines = [
        README_START_MARKER,
        '<div align="center">',
        "",
        cfg["heading"],
        "",
        cfg["subtitle"],
        "",
        "</div>",
        "",
    ]

    if ranked:
        lines.append('<table align="center">')
        lines.append("  <tr>")
        for idx, st in enumerate(ranked[:6], start=1):
            kpi_type, kpi_score = compute_contributor_kpi(st)
            tier_label, tier_slug, tier_hex = resolve_tier_badge(st["total_xp"])
            top_br_id = max(st["branches"].items(), key=lambda kv: kv[1])[0] if st["branches"] else "backend-distributed"
            top_br_info = branch_titles.get(top_br_id, {"fa": top_br_id, "en": top_br_id})
            repos_count = len(st.get("repos_touched") or {c.get("target_repo", "") for c in st["completed"] if c.get("target_repo")})
            gh_user = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st.get("is_unclaimed"))
            profile_rel = build_profile_rel_path(cid, gh_user, is_unclaimed=is_unclaimed, prefix=prof_prefix)
            medal = rank_medal(idx)
            id_badge = (
                f"<sub>{resolve_unclaimed_identity_label(gh_user, roster_map)}</sub>"
                if is_unclaimed
                else f"🆔 <code>{cid}</code>"
            )
            eval_suffix = "" if is_unclaimed else f' · <a href="{eval_prefix}/{cid}/">{cfg["ai_lbl"]}</a>'
            unique_live_tasks = len(st.get("unique_live_task_uids") or {str(c.get("task_uid") or "").strip().upper() for c in st["completed"] if c.get("task_uid")})
            total_live_prs = len(st["completed"])
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            sup_xp = round(float(st.get("supervisor_xp", 0.0)), 1)
            avatar_url = f"https://github.com/{gh_user}.png?size=120" if not gh_user.startswith("git-") else "https://github.com/ghost.png?size=120"
            gh_href = f"https://github.com/{gh_user}" if not gh_user.startswith("git-") else f"{profile_rel}"

            lines.extend([
                '    <td align="center" width="290">',
                f'      <a href="{gh_href}">',
                f'        <img src="{avatar_url}" width="96" height="96" alt="@{gh_user}" style="border-radius:50%;" />',
                "      </a><br/>",
                f"      <strong>{medal} — @{gh_user}</strong><br/>",
                f"      {id_badge}<br/>",
                f'      <img src="https://img.shields.io/badge/Tier-{tier_slug}-{tier_hex}?style=flat-square" alt="{tier_label}" /><br/>',
                f"      <sub><strong>{st['total_xp']:,.1f} Net XP</strong> · Sup+20%: <strong>+{sup_xp:,.1f}</strong> · {kpi_type}: <strong>{kpi_score:.1f}/100</strong></sub><br/>",
                f"      <sub>✅ {unique_live_tasks} Tasks ({total_live_prs} PRs) · 📜 {ht_cnt} HT-* ({repos_count} repos) · 🏛 All-Time {unique_live_tasks + ht_cnt} Tasks / {total_live_prs + ht_cnt} Deliveries</sub><br/>",
                f"      <sub>🔬 {top_br_info['en']}</sub><br/>",
                f'      <a href="{profile_rel}">{cfg["resume_lbl"]}</a>{eval_suffix}',
                "    </td>",
            ])
            if idx % 3 == 0 and idx < min(6, len(ranked)):
                lines.append("  </tr>\n  <tr>")
        lines.append("  </tr>")
        lines.append("</table>\n")

        c = cfg["cols"]
        lines.extend([
            f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} | {c[5]} | {c[6]} | {c[7]} | {c[8]} | {c[9]} | {c[10]} |",
            "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])

        for idx, st in enumerate(ranked, start=1):
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            gh_user = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st.get("is_unclaimed"))
            profile_rel = build_profile_rel_path(cid, gh_user, is_unclaimed=is_unclaimed, prefix=prof_prefix)
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            if gh_user.startswith("git-"):
                avatar_inline = f'`{gh_user}`'
            else:
                avatar_inline = f'<img src="https://github.com/{gh_user}.png?size=40" width="24" height="24" align="absmiddle" /> [**@{gh_user}**](https://github.com/{gh_user})'
            status_cell = resolve_unclaimed_identity_label(gh_user, roster_map) if is_unclaimed else f"`Claimed {cid}`"
            portfolio_links = (
                f"[{cfg['resume_lbl']}]({profile_rel})"
                if is_unclaimed
                else f"[{cfg['resume_lbl']}]({profile_rel}) · [{cfg['ai_lbl']}]({eval_prefix}/{cid}/)"
            )
            lines.append(
                f"| **{rank_medal(idx)}** | {avatar_inline} | {status_cell} | {tier_label} | {format_xp_mathjax(st.get('live_xp', 0.0))} | {format_xp_mathjax(st.get('historical_xp', 0.0))} | {format_xp_mathjax(st.get('supervisor_xp', 0.0))} | {format_xp_mathjax(st.get('penalty_xp', 0.0))} | {format_xp_mathjax(st['total_xp'])} | `{ht_cnt}` · `All-Time {len(st.get('unique_live_task_uids') or {str(c.get('task_uid') or '').strip().upper() for c in st.get('completed') or [] if c.get('task_uid')}) + ht_cnt}` | {portfolio_links} |"
            )
    else:
        lines.append("> ⏳ Awaiting first verified contributor.\n")

    lines.extend([
        "",
        "> " + cfg["footer"].format(rel=rel),
        README_END_MARKER,
    ])
    return "\n".join(lines)

DOC_REV_LINE_RE = re.compile(r"<!--\s*METARANG-DOC-REV:\s*[^\n]+-->")
