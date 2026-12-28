"""Companion module profile_sup_renderer for rebuild_ledgers.py."""
from __future__ import annotations

from ledger_rebuilder.slice_01 import format_xp_mathjax
def _append_profile_section_3_supervisor(pl, sup_reviews, sup_awarded_cnt, sup_xp) -> None:
    # Section 3: Supervisor & Final Human Code Arbiter Credit (+20%)
    pl.append("## ۳. امتیاز بازبینی، ضمانت کد و داوری نهایی سرپرست — ۲۰٪ | Supervisor & Final Human Code Arbiter Credit (+20%)\n")
    if sup_reviews:
        denied_cnt = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() != "AWARDED_DEFECT_FREE")
        pl.append(
            f"- **جمع‌بندی داوری سرپرست:** `{sup_awarded_cnt}` PR بدون خطا تأیید/ادغام‌شده ({format_xp_mathjax(sup_xp)}) · `{denied_cnt}` PR دارای خطای ثبت‌شده در `accountability-log.json` (`0.0 XP` پاداش)\n"
        )
        pl.extend([
            "| شناسه داوری | تسک تاریخی | مخزن | نقش سرپرست | نویسندگان PR | امتیاز پایه PR | سهم پاداش | وضعیت ممیزی | امتیاز داوری | مرجع |",
            "| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        for sr in sorted(sup_reviews, key=lambda x: (x.get("merged_at") or "", x.get("review_uid") or ""), reverse=True):
            status_u = str(sr.get("status") or "").upper()
            authors_txt = ", ".join(f"`@{a}`" for a in (sr.get("pr_authors") or [])) or "-"
            if status_u == "AWARDED_DEFECT_FREE":
                st_lbl = "✅ Defect-Free (+20%)"
            else:
                incs = ", ".join(sr.get("linked_incident_ids") or [])
                st_lbl = f"🚫 Denied Faulty PR ({incs or 'Accountability'})"
            pl.append(
                f"| `{sr.get('review_uid')}` | `{sr.get('historical_task_uid', '-')}` | `{sr.get('target_repo')}` | `{sr.get('role')}` | {authors_txt} | `{float(sr.get('pr_base_xp', 0.0)):,.0f}` | `{float(sr.get('bonus_pct', 0.0)):.2f}%` | {st_lbl} | {format_xp_mathjax(sr.get('awarded_xp', 0.0))} | [PR #{sr.get('pr_number')}]({sr.get('pr_url', '')}) |"
            )
        pl.append("")
    else:
        pl.append("> تاکنون بازبینی/داوری نهایی سرپرستی (`+20%`) برای PRهای سایر توسعه‌دهندگان روی `main` برای این حساب ثبت نشده است.\n")
