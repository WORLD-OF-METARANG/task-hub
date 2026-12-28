"""Companion module slice_10 for rebuild_ledgers.py."""
from __future__ import annotations

import json
import urllib.request
from ledger_rebuilder.slice_08 import METARANG_USER_AGENT, sign_xp_award_payload
def post_signed_xp_award_callback(payload, webhook_url, hmac_secret, timeout=15):
    if not webhook_url or not hmac_secret:
        return {"ok": False, "skipped": True, "reason": "missing_url_or_secret"}
    raw_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ts_str, sig_header = sign_xp_award_payload(raw_bytes, hmac_secret)
    req = urllib.request.Request(
        webhook_url,
        data=raw_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": METARANG_USER_AGENT,
            "X-MetaRang-Signature-256": sig_header,
            "X-MetaRang-Timestamp": ts_str,
            "X-MetaRang-Delivery-Id": str(payload.get("delivery_id", "")),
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

def rank_medal(rank):
    if rank == 1:
        return "🥇 #1"
    if rank == 2:
        return "🥈 #2"
    if rank == 3:
        return "🥉 #3"
    return f"🎖️ #{rank}"

README_I18N_LABELS = {
    "en": {
        "heading": "### 🏆 Unified All-Contributor Hall of Fame & Net XP Leaderboard | تالار افتخارات و رتبه‌بندی جامع مشارکت‌کنندگان",
        "subtitle": "Transparent multi-ledger ranking across all 41 `WORLD-OF-METARANG` repositories: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (strictly no zero floor).",
        "cols": ("Rank", "Developer", "Profile ID / Status", "Career Tier", "Live XP", "Historical XP", "Supervisor (+20%)", "Penalties", "Net Total XP", "HT-* Tasks", "Portfolio"),
        "resume_lbl": "📘 Resume",
        "ai_lbl": "🤖 AI Audits",
        "footer": "📌 **Formula:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Full ledger: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json) · [**`ledger/historical-tasks-catalog.json`**]({rel}/ledger/historical-tasks-catalog.json)",
    },
    "fa": {
        "heading": "### 🏆 تالار افتخارات، کاتالوگ تسک‌های تاریخی (`HT-*`) و رتبه‌بندی جامع تمامی مشارکت‌کنندگان ۴۱ مخزن",
        "subtitle": "در زیست‌بوم متن‌باز **`WORLD-OF-METARANG`**، تراز خالص کل هر مشارکت‌کننده برابر است با `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون کف صفر).",
        "cols": ("رتبه", "توسعه‌دهنده", "وضعیت شناسه", "سطح تخصصی", "زنده (Live)", "تاریخی (Hist)", "داوری سرپرست (۲۰٪)", "جرائم پاسخگویی", "تراز خالص (Net XP)", "تسک‌های HT-*", "رزومه بین‌الملل"),
        "resume_lbl": "📘 رزومه",
        "ai_lbl": "🤖 کارنامه AI",
        "footer": "📌 **فرمول شفاف:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · جدول کامل: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json) · [**`ledger/historical-tasks-catalog.json`**]({rel}/ledger/historical-tasks-catalog.json)",
    },
    "ar": {
        "heading": "### 🏆 لوحة الشرف الموحدة وتصنيف جميع المساهمين عبر ٤١ مستودعًا (Net XP)",
        "subtitle": "تصنيف شفاف متعدد الدفاتر عبر جميع مستودعات `WORLD-OF-METARANG`: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون حد أدنى صفري).",
        "cols": ("الترتيب", "المطور", "حالة الهوية", "المستوى المهني", "Live XP", "التاريخي", "مراجعة المشرف (+20%)", "الخصومات", "صافي Net XP", "مهام HT-*", "السيرة الذاتية"),
        "resume_lbl": "📘 السيرة",
        "ai_lbl": "🤖 تقييمات AI",
        "footer": "📌 **المعادلة:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · السجل الكامل: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "ru": {
        "heading": "### 🏆 Единый рейтинг всех контрибьюторов и каталог исторических задач (41 репозиторий)",
        "subtitle": "Прозрачный мультилиджер-рейтинг `WORLD-OF-METARANG`: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (без нулевого порога).",
        "cols": ("Ранг", "Разработчик", "Статус ID", "Уровень", "Live XP", "Исторический XP", "Ревью (+20%)", "Штрафы", "Итого Net XP", "Задачи HT-*", "Портфолио"),
        "resume_lbl": "📘 Резюме",
        "ai_lbl": "🤖 AI-отчёты",
        "footer": "📌 **Формула:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Полный реестр: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "zh": {
        "heading": "### 🏆 41 仓库全员贡献者统一排行榜与历史任务目录（Net XP）",
        "subtitle": "`WORLD-OF-METARANG` 透明多账本排名：`Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties`（无零底限）。",
        "cols": ("排名", "开发者", "身份状态", "专业等级", "实时 XP", "历史 XP", "主管评审 (+20%)", "问责扣分", "净总 XP", "HT-* 任务数", "国际履历"),
        "resume_lbl": "📘 履历",
        "ai_lbl": "🤖 AI 评审",
        "footer": "📌 **公式：** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · 完整榜单：[**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "tr": {
        "heading": "### 🏆 Birleşik Tüm Katılımcılar Liderlik Tablosu ve 41 Depo Tarihsel Görev Kataloğu (Net XP)",
        "subtitle": "Tüm 41 `WORLD-OF-METARANG` deposunda şeffaf çoklu defter sıralaması: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (sıfır taban yok).",
        "cols": ("Sıra", "Geliştirici", "Kimlik Durumu", "Kariyer Seviyesi", "Canlı XP", "Tarihsel XP", "Yönetici (+20%)", "Cezalar", "Net Toplam XP", "HT-* Görev", "Portföy"),
        "resume_lbl": "📘 Özgeçmiş",
        "ai_lbl": "🤖 AI Denetimleri",
        "footer": "📌 **Formül:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Tam liste: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "ja": {
        "heading": "### 🏆 全41リポジトリ統合コントリビューター・リーダーボード & 履歴タスクカタログ（Net XP）",
        "subtitle": "`WORLD-OF-METARANG` 全41リポジトリの透明なマルチ台帳ランキング：`Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties`（ゼロ下限なし）。",
        "cols": ("順位", "開発者", "ID ステータス", "キャリア階層", "ライブ XP", "履歴 XP", "レビュアー (+20%)", "ペナルティ", "純合計 Net XP", "HT-* タスク", "ポートフォリオ"),
        "resume_lbl": "📘 履歴書",
        "ai_lbl": "🤖 AI監査",
        "footer": "📌 **計算式:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · 全記録: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
}
