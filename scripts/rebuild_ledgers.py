#!/usr/bin/env python3
"""
Rebuilds all Markdown views (sciences/*.md, contributors/LEADERBOARD.md,
contributors/ACTIVE_ROSTER.md, and contributors/profiles/<HM-ID>.md)
for WORLD-OF-METARANG/task-hub.
"""
import json
import os
from collections import defaultdict


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_md(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    registry = load_json("schema/repo-registry.json")
    taxonomy = load_json("schema/taxonomy-sciences.json")
    tasks_data = load_json("ledger/tasks-index.json")
    applicants = load_json("ledger/applicants-log.json")
    completions = load_json("ledger/verified-completions.json")

    repos_by_branch = defaultdict(list)
    for r in registry["repositories"]:
        repos_by_branch[r["science_branch"]].append(r)

    tasks_by_branch = defaultdict(list)
    for t in tasks_data.get("tasks", []):
        tasks_by_branch[t["science_branch"]].append(t)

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
        "# 🏛️ نقشه طبقه‌بندی علوم، مخازن کوتاه استاندارد و متخصصان WORLD-OF-METARANG\n",
        "تمامی ۲۹ مخزن ارگانیزیشن [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG) و امتیازات معتبر مجریان در ۷ شاخه علمی زیر دسته‌بندی می‌شوند.\n",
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
            "| مخزن (نام جدید) | نام سابق (`iranpsc`) | پشته فناوری واقعی | موج | لایسنس هدف | تیم‌های مالک |",
            "| :--- | :--- | :--- | :---: | :---: | :--- |"
        ]
        for r in brepos:
            stack_txt = ", ".join(r["detected_stack"][:5]) if r["detected_stack"] else r["raw_tech_summary"]
            teams_txt = ", ".join(f"`{t}`" for t in r.get("owning_teams", []))
            lines.append(f"| [{r['name']}]({r['url']}) | `{r['legacy_name']}` | {stack_txt} | {r['wave']} | `{r['target_license']}` | {teams_txt} |")

        lines.append("\n## تسک‌های ثبت‌شده در صف این شاخه\n")
        if btasks:
            lines.append("| شناسه تسک | اپیک | مخزن مقصد | سطح | امتیاز پایه | نسخه تمپلیت | وضعیت |")
            lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
            for t in btasks:
                lines.append(f"| `{t['task_uid']}` | `{t.get('epic_uid', '-')}` | `{t['target_repo']}` | `{t['tier']}` | **{t['base_score']}** | `{t.get('template_version', 'v2.1.0')}` | `{t['stage']}` |")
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

    lb = [
        "# 🏆 جدول رتبه‌بندی و اعتبارسنجی مجریان WORLD-OF-METARANG\n",
        "امتیاز نهایی پس از عبور از تمام Hard Gateها (تست ۱۰۰٪، `security-gate` و **Gemini AI Spec Hard Gate**) و محاسبه ۵ شاخص KPI (`S_final = S_task × Q_exec`) ثبت می‌شود.\n",
        "| رتبه | شناسه شهروندی | گیت‌هاب | تسک‌های تکمیل‌شده | مجموع XP | شاخص اعتبار اجرایی | رزومه و کارنامه AI |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :--- |"
    ]
    ranked = sorted(contrib_stats.values(), key=lambda x: x["total_xp"], reverse=True)
    if ranked:
        for i, st in enumerate(ranked, start=1):
            rel = sum(st["kpi_scores"]) / len(st["kpi_scores"])
            lb.append(f"| {i} | `{st['citizen_id']}` | @{st['github']} | {len(st['completed'])} | **{st['total_xp']:.1f}** | **{rel:.1f} / 100** | [رزومه](./profiles/{st['citizen_id']}.md) |")
    else:
        lb.append("| - | آماده ثبت اولین مجری تأییدشده در WORLD-OF-METARANG | - | 0 | 0 | - | - |")
    write_md("contributors/LEADERBOARD.md", "\n".join(lb) + "\n")

    ar = [
        "# 🧑‍💻 فهرست زنده متقاضیان و مجریان فعال\n",
        "به‌روزرسانی خودکار از طریق Webhook سازمان (`WORLD-OF-METARANG Governance App`) برای دستورات `/apply` و `/assign`.\n",
        "| شناسه تسک | مخزن | شناسه شهروندی | گیت‌هاب | تاریخ تخصیص | مهلت SLA |",
        "| :--- | :--- | :--- | :--- | :---: | :---: |"
    ]
    active = applicants.get("active_assignments", [])
    if active:
        for a in active:
            ar.append(f"| `{a['task_uid']}` | `{a['target_repo']}` | `{a['citizen_id']}` | @{a['github']} | {a.get('assigned_at', '-')} | {a.get('sla_due', '-')} |")
    else:
        ar.append("| - | در انتظار تخصیص اولین تسک پایلوت (`EP-01-UI` در `ui-ux`) | - | - | - | - |")
    write_md("contributors/ACTIVE_ROSTER.md", "\n".join(ar) + "\n")

    for cid, st in contrib_stats.items():
        rel = sum(st["kpi_scores"]) / len(st["kpi_scores"]) if st["kpi_scores"] else 0
        pl = [
            f"# رزومه بین‌المللی متن‌باز — `{cid}` (@{st['github']})\n",
            f"- **ارگانیزیشن مرجع:** [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG)",
            f"- **مجموع امتیاز تخصصی (Total XP):** `{st['total_xp']:.1f}`",
            f"- **شاخص اعتبار اجرایی (Reliability Score):** `{rel:.1f} / 100`",
            f"- **تعداد تسک‌های تکمیل‌شده و تأییدشده:** `{len(st['completed'])}`\n",
            "## سابقه تسک‌ها و اسناد ارزیابی تخصصی AI\n",
            "| شناسه تسک | مخزن | شاخه علمی | امتیاز پایه | ضریب KPI | امتیاز نهایی | سند ارزیابی AI | لینک PR |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |"
        ]
        for c in st["completed"]:
            eval_link = f"[کارنامه AI](../evaluations/{cid}/{c['task_uid']}.md)" if c.get("evaluation_path") else "-"
            pl.append(f"| `{c['task_uid']}` | `{c['target_repo']}` | `{c['science_branch']}` | {c['base_score']} | {c['q_exec']} | **{c['final_score']}** | {eval_link} | [PR]({c['pr_url']}) |")
        write_md(f"contributors/profiles/{cid}.md", "\n".join(pl) + "\n")

    print("Rebuilt all WORLD-OF-METARANG science pages, leaderboard, active roster, and profiles.")


if __name__ == "__main__":
    main()
