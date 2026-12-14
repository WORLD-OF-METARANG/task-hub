#!/usr/bin/env python3
"""
Rebuilds all Markdown views (sciences/*.md, contributors/LEADERBOARD.md,
contributors/ACTIVE_ROSTER.md, contributors/profiles/<HM-ID>.md) AND injects
the live Bilingual Developer Hall-of-Fame & XP Ranking Showcase directly into
the middle of README.md for WORLD-OF-METARANG/task-hub.
"""
import json
import os
import re
from collections import defaultdict

README_START_MARKER = "<!-- METARANG-DEVELOPER-RANKING:START -->"
README_END_MARKER = "<!-- METARANG-DEVELOPER-RANKING:END -->"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_md(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def resolve_tier_badge(total_xp):
    if total_xp >= 10000:
        return ("🏛️ Grand Architect / معمار ارشد", "L4_Grand_Architect", "FFB300")
    if total_xp >= 4000:
        return ("⚡ Principal Engineer / مهندس راهبر", "L3_Principal", "7E57C2")
    if total_xp >= 1200:
        return ("🛡️ Senior Builder / توسعه‌دهنده ارشد", "L2_Senior", "00897B")
    return ("🚀 Open-Source Pioneer / پیشگام متن‌باز", "L1_Pioneer", "1E88E5")


def rank_medal(rank):
    if rank == 1:
        return "🥇 #1"
    if rank == 2:
        return "🥈 #2"
    if rank == 3:
        return "🥉 #3"
    return f"🎖️ #{rank}"


def build_readme_developer_component(ranked, branch_titles):
    lines = [
        README_START_MARKER,
        '<div align="center">',
        "",
        "### 🏆 تالار افتخارات و رتبه‌بندی زنده توسعه‌دهندگان (بر اساس XP) | Developer Hall of Fame & Live XP Leaderboard",
        "",
        "در زیست‌بوم متن‌باز **`WORLD-OF-METARANG`**، توسعه‌دهندگان قلب تپنده معماری هستند. هر خط کد پس از تأیید گیت‌های امنیتی و داوری هوشمند **Gemini AI Spec Gate** به امتیاز تخصصی (**XP**) و **رزومه بین‌المللی قابل استناد** تبدیل شده و به‌صورت زنده در میانه این مخزن ارج نهاده می‌شود.",
        "",
        "*Every merged Pull Request audited by Gemini AI Spec Gate & Zero-Override CI automatically elevates a developer's live XP rank and verifiable international engineering portfolio below.*",
        "",
        "</div>",
        "",
    ]

    if ranked:
        # Spotlight Visual Cards for Top Ranked Developers (up to Top 6 cards)
        lines.append('<table align="center">')
        lines.append("  <tr>")
        for idx, st in enumerate(ranked[:6], start=1):
            rel = sum(st["kpi_scores"]) / len(st["kpi_scores"]) if st["kpi_scores"] else 0.0
            tier_label, tier_slug, tier_hex = resolve_tier_badge(st["total_xp"])
            top_br_id = max(st["branches"].items(), key=lambda kv: kv[1])[0] if st["branches"] else "backend-distributed"
            top_br_info = branch_titles.get(top_br_id, {"fa": top_br_id, "en": top_br_id})
            repos_count = len({c.get("target_repo", "") for c in st["completed"] if c.get("target_repo")})
            gh_user = st["github"]
            cid = st["citizen_id"]
            medal = rank_medal(idx)

            lines.extend([
                '    <td align="center" width="290">',
                f'      <a href="https://github.com/{gh_user}">',
                f'        <img src="https://github.com/{gh_user}.png?size=120" width="96" height="96" alt="@{gh_user}" style="border-radius:50%;" />',
                "      </a><br/>",
                f"      <strong>{medal} — @{gh_user}</strong><br/>",
                f"      <code>{cid}</code><br/>",
                f'      <img src="https://img.shields.io/badge/Tier-{tier_slug}-{tier_hex}?style=flat-square" alt="{tier_label}" /><br/>',
                f"      <sub><strong>{st['total_xp']:,.1f} XP</strong> · اعتبار: <strong>{rel:.1f}/100</strong></sub><br/>",
                f"      <sub>✅ {len(st['completed'])} تسک در {repos_count} مخزن</sub><br/>",
                f"      <sub>🔬 {top_br_info['en']}</sub><br/>",
                f'      <a href="./contributors/profiles/{cid}.md">📄 رزومه بین‌الملل | Portfolio</a> · <a href="./contributors/evaluations/{cid}/">🤖 کارنامه‌های AI</a>',
                "    </td>",
            ])
            if idx % 3 == 0 and idx < min(6, len(ranked)):
                lines.append("  </tr>\n  <tr>")
        lines.append("  </tr>")
        lines.append("</table>\n")

        # Full Bilingual Ranking Table sorted strictly by XP descending
        lines.extend([
            "| رتبه / Rank | توسعه‌دهنده / Developer | شناسه شهروندی / Citizen ID | سطح تخصصی / Tier Badge | مجموع امتیاز / Total XP | اعتبار اجرایی / Reliability | قوی‌ترین شاخه علمی / Top Science Domain | تسک‌ها (مخازن) / Tasks (Repos) | رزومه بین‌الملل و کارنامه AI / Verified Portfolio |",
            "| :---: | :--- | :---: | :--- | :---: | :---: | :--- | :---: | :--- |",
        ])

        for idx, st in enumerate(ranked, start=1):
            rel = sum(st["kpi_scores"]) / len(st["kpi_scores"]) if st["kpi_scores"] else 0.0
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            top_br_id = max(st["branches"].items(), key=lambda kv: kv[1])[0] if st["branches"] else "backend-distributed"
            top_br_info = branch_titles.get(top_br_id, {"fa": top_br_id, "en": top_br_id})
            repos_count = len({c.get("target_repo", "") for c in st["completed"] if c.get("target_repo")})
            gh_user = st["github"]
            cid = st["citizen_id"]
            avatar_inline = f'<img src="https://github.com/{gh_user}.png?size=40" width="24" height="24" align="absmiddle" /> [**@{gh_user}**](https://github.com/{gh_user})'
            domain_label = f"`{top_br_id}` ({top_br_info['fa']})"
            portfolio_links = f"[📘 رزومه / Resume](./contributors/profiles/{cid}.md) · [🤖 کارنامه AI](./contributors/evaluations/{cid}/)"

            lines.append(
                f"| **{rank_medal(idx)}** | {avatar_inline} | `{cid}` | {tier_label} | **{st['total_xp']:,.1f} XP** | **{rel:.1f} / 100** | {domain_label} | `{len(st['completed'])}` (`{repos_count}` repos) | {portfolio_links} |"
            )
    else:
        lines.append("> ⏳ آماده ثبت اولین مشارکت‌کننده تأییدشده توسط Gemini AI Spec Gate | *Awaiting first verified contributor.*\n")

    lines.extend([
        "",
        "> 📌 **فرمول شفاف پاداش مهندسی (`scoring-matrix.json`):** `S_final = B_level × (1 + W_tech + W_platform + W_cross) × Q_exec`  ",
        "> مشاهده جدول کامل و فهرست مجریان فعال: [**`contributors/LEADERBOARD.md`**](./contributors/LEADERBOARD.md) · [**`contributors/ACTIVE_ROSTER.md`**](./contributors/ACTIVE_ROSTER.md) · [**`sciences/README.md`**](./sciences/README.md)",
        README_END_MARKER,
    ])
    return "\n".join(lines)


def main():
    registry = load_json("schema/repo-registry.json")
    taxonomy = load_json("schema/taxonomy-sciences.json")
    tasks_data = load_json("ledger/tasks-index.json")
    applicants = load_json("ledger/applicants-log.json")
    completions = load_json("ledger/verified-completions.json")

    total_repos = registry.get("total_repositories") or len(registry.get("repositories", []))

    branch_titles = {
        "ai-codebase-intelligence": {"fa": "هوش مصنوعی و گراف دانش کدبیس", "en": "AI & Codebase Intelligence"},
        "frontend-web3-engineering": {"fa": "مهندسی فرانت‌اند و Web3 مرورگر", "en": "Frontend & Browser Web3"},
        "systems-governance": {"fa": "معماری سیستم و حاکمیت دائو", "en": "Systems Architecture & DAO"},
    }
    for br in taxonomy.get("branches", []):
        branch_titles[br["id"]] = {"fa": br["title_fa"], "en": br["title_en"]}

    repos_by_branch = defaultdict(list)
    for r in registry.get("repositories", []):
        repos_by_branch[r["science_branch"]].append(r)

    tasks_by_branch = defaultdict(list)
    for t in tasks_data.get("tasks", []):
        tasks_by_branch[t.get("science_branch", "backend-distributed")].append(t)

    contrib_stats = defaultdict(lambda: {
        "github": "", "citizen_id": "", "total_xp": 0.0,
        "kpi_scores": [], "branches": defaultdict(float), "completed": []
    })
    branch_top = defaultdict(lambda: defaultdict(float))

    for c in completions.get("completions", []):
        cid = c["citizen_id"]
        st = contrib_stats[cid]
        st["citizen_id"] = cid
        st["github"] = c.get("github", "")
        xp = float(c.get("final_score", 0))
        st["total_xp"] += xp
        st["kpi_scores"].append(float(c.get("reliability_100", 85)))
        br = c.get("science_branch", "backend-distributed")
        st["branches"][br] += xp
        st["completed"].append(c)
        branch_top[br][cid] += xp

    sci_index = [
        "# 🏛️ نقشه طبقه‌بندی علوم، مخازن استاندارد و متخصصان WORLD-OF-METARANG\n",
        f"تمامی **{total_repos} مخزن عمومی** ارگانیزیشن [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG) و امتیازات معتبر مجریان در ۷ شاخه علمی زیر دسته‌بندی می‌شوند.\n",
        "| شاخه علمی | تعداد مخازن | تسک‌های صف | فایل مرجع |",
        "| :--- | :---: | :---: | :--- |"
    ]

    for br in taxonomy["branches"]:
        bid = br["id"]
        brepos = repos_by_branch.get(bid, [])
        btasks = tasks_by_branch.get(bid, [])
        fname = os.path.basename(br["file"])
        sci_index.append(f"| **{br['title_fa']}** (`{br['title_en']}`) | {len(brepos)} | {len(btasks)} | [{fname}](./{fname}) |")

        lines = [
            f"# {br['title_fa']}",
            f"**{br['title_en']}**\n",
            f"**پشته فناوری مرجع:** `{'` · `'.join(br['core_stack'])}`\n",
            "## مخازن رسمی این شاخه در WORLD-OF-METARANG\n",
            "| مخزن | نام سابق (`iranpsc`) | پشته فناوری واقعی | موج | لایسنس هدف | تیم‌های مالک |",
            "| :--- | :--- | :--- | :---: | :---: | :--- |"
        ]
        for r in brepos:
            stack_txt = ", ".join(r.get("detected_stack", [])[:5]) if r.get("detected_stack") else r.get("raw_tech_summary", "-")
            teams_txt = ", ".join(f"`{t}`" for t in r.get("owning_teams", []))
            lines.append(f"| [{r['name']}]({r['url']}) | `{r.get('legacy_name', '-')}` | {stack_txt} | {r.get('wave', 1)} | `{r.get('target_license', 'AGPL-3.0')}` | {teams_txt} |")

        lines.append("\n## تسک‌های ثبت‌شده در صف این شاخه\n")
        if btasks:
            lines.append("| شناسه تسک | اپیک | مخزن مقصد | سطح | امتیاز پایه | نسخه تمپلیت | وضعیت |")
            lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
            for t in btasks:
                st_val = t.get("status") or t.get("stage", "scheduled")
                lines.append(f"| `{t['task_uid']}` | `{t.get('epic_uid', '-')}` | `{t['target_repo']}` | `{t['tier']}` | **{t['base_score']}** | `{t.get('template_version', 'v2.2.0')}` | `{st_val}` |")
        else:
            lines.append("> هنوز تسکی در صف این شاخه ثبت نشده است.\n")

        lines.append("\n## برترین مجریان تأییدشده این شاخه\n")
        leaders = sorted(branch_top[bid].items(), key=lambda x: x[1], reverse=True)
        if leaders:
            lines.append("| رتبه | شناسه شهروندی | گیت‌هاب | مجموع XP | رزومه |")
            lines.append("| :---: | :--- | :--- | :---: | :--- |")
            for rank, (cid, xp) in enumerate(leaders, start=1):
                gh = contrib_stats[cid]["github"]
                lines.append(f"| {rank} | `{cid}` | @{gh} | **{xp:.1f}** | [مشاهده رزومه](../contributors/profiles/{cid}.md) |")
        else:
            lines.append("> پس از مرج اولین Pull Request تأییدشده توسط Gemini Spec Gate، امتیاز مجریان به‌صورت خودکار اینجا ثبت می‌شود.\n")

        write_md(br["file"], "\n".join(lines) + "\n")

    write_md("sciences/README.md", "\n".join(sci_index) + "\n")

    ranked = sorted(contrib_stats.values(), key=lambda x: x["total_xp"], reverse=True)

    lb = [
        "# 🏆 جدول رتبه‌بندی و اعتبارسنجی مجریان WORLD-OF-METARANG | Verified Developer Leaderboard\n",
        "امتیاز نهایی پس از عبور از تمام Hard Gateها (تست ۱۰۰٪، `security-gate` و **Gemini AI Spec Hard Gate**) و محاسبه ۵ شاخص KPI (`S_final = S_task × Q_exec`) ثبت می‌شود.\n",
        "| رتبه | توسعه‌دهنده | شناسه شهروندی | سطح تخصصی | تسک‌های تکمیل‌شده | مجموع XP | شاخص اعتبار اجرایی | رزومه و کارنامه AI |",
        "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :--- |"
    ]
    if ranked:
        for i, st in enumerate(ranked, start=1):
            rel = sum(st["kpi_scores"]) / len(st["kpi_scores"])
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            lb.append(f"| {rank_medal(i)} | @{st['github']} | `{st['citizen_id']}` | {tier_label} | {len(st['completed'])} | **{st['total_xp']:,.1f}** | **{rel:.1f} / 100** | [رزومه](./profiles/{st['citizen_id']}.md) · [کارنامه‌های AI](./evaluations/{st['citizen_id']}/) |")
    else:
        lb.append("| - | آماده ثبت اولین مجری تأییدشده در WORLD-OF-METARANG | - | - | 0 | 0 | - | - |")
    write_md("contributors/LEADERBOARD.md", "\n".join(lb) + "\n")

    ar = [
        "# 🧑‍💻 فهرست زنده متقاضیان و مجریان فعال | Live Active Roster & SLA Tracker\n",
        "به‌روزرسانی خودکار از طریق Webhook سازمان (`WORLD-OF-METARANG Governance App`) برای دستورات `/apply` و `/assign` و پایش خودکار مهلت زمانی (SLA).\n",
        "| شناسه تسک | مخزن | شناسه شهروندی | گیت‌هاب | تاریخ تخصیص | مهلت SLA |",
        "| :--- | :--- | :--- | :--- | :---: | :---: |"
    ]
    active = applicants.get("active_assignments", [])
    if active:
        for a in active:
            ar.append(f"| `{a['task_uid']}` | `{a['target_repo']}` | `{a['citizen_id']}` | @{a['github']} | {a.get('assigned_at', '-')} | {a.get('sla_due', '-')} |")
    else:
        ar.append("| - | آماده تخصیص تسک‌های تاییدشده (`status:approved`) با دستور `/apply` | - | - | - | - |")
    write_md("contributors/ACTIVE_ROSTER.md", "\n".join(ar) + "\n")

    for cid, st in contrib_stats.items():
        rel = sum(st["kpi_scores"]) / len(st["kpi_scores"]) if st["kpi_scores"] else 0
        tier_label, _, _ = resolve_tier_badge(st["total_xp"])
        repos_set = sorted({c.get("target_repo", "") for c in st["completed"] if c.get("target_repo")})
        pl = [
            f"# رزومه بین‌المللی متن‌باز — `{cid}` (@{st['github']})\n",
            f"**Verified International Open-Source Engineering Portfolio — `WORLD-OF-METARANG`**\n",
            f"- **ارگانیزیشن مرجع (Organization):** [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG)",
            f"- **نشان سطح تخصصی (Engineering Tier):** {tier_label}",
            f"- **مجموع امتیاز تخصصی (Total Verified XP):** `{st['total_xp']:,.1f} XP`",
            f"- **شاخص اعتبار اجرایی (Reliability Score):** `{rel:.1f} / 100`",
            f"- **تعداد تسک‌های تکمیل‌شده (Verified Tasks):** `{len(st['completed'])}` در `{len(repos_set)}` مخزن (`{', '.join(repos_set)}`)\n",
            "## سابقه تسک‌ها و اسناد ارزیابی تخصصی AI | Verified Deliveries & AI Audits\n",
            "| شناسه تسک | مخزن | شاخه علمی | امتیاز پایه | ضریب KPI | امتیاز نهایی | سند ارزیابی AI | لینک PR |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |"
        ]
        for c in st["completed"]:
            eval_link = f"[کارنامه AI](../evaluations/{cid}/{c['task_uid']}.md)" if c.get("evaluation_path") else "-"
            pl.append(f"| `{c['task_uid']}` | `{c['target_repo']}` | `{c['science_branch']}` | {c['base_score']} | {c['q_exec']} | **{c['final_score']}** | {eval_link} | [PR]({c['pr_url']}) |")
        write_md(f"contributors/profiles/{cid}.md", "\n".join(pl) + "\n")

    # Inject live Developer Hall-of-Fame & XP Ranking into the middle of README.md
    if os.path.exists("README.md"):
        readme_txt = open("README.md", "r", encoding="utf-8").read()
        component_md = build_readme_developer_component(ranked, branch_titles)
        if README_START_MARKER in readme_txt and README_END_MARKER in readme_txt:
            pattern = re.compile(re.escape(README_START_MARKER) + r"[\s\S]*?" + re.escape(README_END_MARKER))
            updated_readme = pattern.sub(lambda _: component_md, readme_txt)
            if updated_readme != readme_txt:
                write_md("README.md", updated_readme)
                print("Updated live Developer Hall-of-Fame component inside README.md.")

    print(f"Rebuilt all WORLD-OF-METARANG science pages ({total_repos} repos), leaderboard, active roster, profiles, and README showcase.")


if __name__ == "__main__":
    main()
