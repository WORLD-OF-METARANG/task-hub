"""7-Language README & GEMINI.md Governance Graph Markdown renderers (AE-MOD-01).

Enforces proper Persian half-space (ZWNJ) typography in `fa` and `dir="rtl"` in `fa`/`ar`.
"""
from __future__ import annotations

from typing import Any

LANG_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "heading": "## Live Governance, Cross-Repo Topology & Master Sheet Graph",
        "role": "Canonical Role & Layer",
        "stage": "GOV-STAGE-11 Delivery Route",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "Direct governance-gated `PR -> main` (`dokploy_stage_enabled: false`)",
        "cp": "Governance Control Plane",
        "upstream": "Upstream Providers",
        "downstream": "Downstream Consumers (`LOCKSTEP` Peers)",
        "algos": "Cataloged Core Algorithms (`GOV-ALGO-10`)",
        "algos_none": "No repo-resident `ALG-*` entries yet — see central registry",
        "sheets": "Live 10-Tab Master Google Sheet (Public Commenter Deep-Links)",
        "none": "None (independent leaf/control-plane node)",
        "const": "Living Constitution",
        "registry": "Central Registry",
    },
    "fa": {
        "heading": "## گراف زندهٔ حاکمیت، توپولوژی میان‌مخزنی و گوگل‌شیت مرکزی",
        "role": "نقش رسمی و لایهٔ معماری",
        "stage": "مسیر تحویل GOV-STAGE-11",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "مسیر استاندارد `PR -> main` با گیت‌های حاکمیتی (`dokploy_stage_enabled: false`)",
        "cp": "مخزن‌های صفحهٔ کنترل حاکمیت",
        "upstream": "تأمین‌کنندگان بالادستی",
        "downstream": "مصرف‌کنندگان پایین‌دستی (همتایان `LOCKSTEP`)",
        "algos": "الگوریتم‌های ثبت‌شدهٔ هسته (`GOV-ALGO-10`)",
        "algos_none": "الگوریتم اختصاصی `ALG-*` در این مخزن ثبت نشده است — مشاهدهٔ رجیستری مرکزی",
        "sheets": "گوگل‌شیت مرکزی ۱۰ تبه (لینک‌های مستقیم عمومی با سطح Commenter)",
        "none": "ندارد (گره مستقل یا صفحهٔ کنترل)",
        "const": "قانون اساسی زنده",
        "registry": "رجیستری مرکزی",
    },
    "ar": {
        "heading": "## مخطط الحوكمة الحي وطوبولوجيا المستودعات وجدول البيانات المركزي",
        "role": "الدور المعماري والطبقة",
        "stage": "مسار التسليم GOV-STAGE-11",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "مسار قياسي محكوم بالبوابات `PR -> main` (`dokploy_stage_enabled: false`)",
        "cp": "مستودعات مستوى التحكم الحوكمي",
        "upstream": "المزودون الأعلى (Upstream)",
        "downstream": "المستهلكون الأدنى (أقران `LOCKSTEP`)",
        "algos": "الخوارزميات الأساسية المسجلة (`GOV-ALGO-10`)",
        "algos_none": "لا توجد خوارزميات `ALG-*` مقيمة في هذا المستودع — راجع السجل المركزي",
        "sheets": "جدول Google المركزي ذو 10 علامات تبويب (روابط مباشرة للتعليق)",
        "none": "لا يوجد (عقدة مستقلة أو مستوى تحكم)",
        "const": "الدستور الحي",
        "registry": "السجل المركزي",
    },
    "ru": {
        "heading": "## Живой граф управления, межрепозиторной топологии и Master Sheet",
        "role": "Каноническая роль и слой",
        "stage": "Маршрут доставки GOV-STAGE-11",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "Стандартный защищённый `PR -> main` (`dokploy_stage_enabled: false`)",
        "cp": "Репозитории плоскости управления",
        "upstream": "Поставщики вверх по потоку (Upstream)",
        "downstream": "Потребители вниз по потоку (`LOCKSTEP`)",
        "algos": "Каталогизированные алгоритмы ядра (`GOV-ALGO-10`)",
        "algos_none": "Локальных записей `ALG-*` нет — см. центральный реестр",
        "sheets": "Единая таблица Master Google Sheet (10 вкладок, публичные ссылки)",
        "none": "Нет (независимый узел)",
        "const": "Живая Конституция",
        "registry": "Центральный реестр",
    },
    "zh": {
        "heading": "## 实时治理、跨仓库拓扑与主表（Master Sheet）图谱",
        "role": "规范角色与架构层",
        "stage": "GOV-STAGE-11 交付路径",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "标准受控 `PR -> main` 流程 (`dokploy_stage_enabled: false`)",
        "cp": "治理控制平面仓库",
        "upstream": "上游提供方",
        "downstream": "下游消费方（`LOCKSTEP` 协同节点）",
        "algos": "已编目核心算法（`GOV-ALGO-10`）",
        "algos_none": "本仓库暂无 `ALG-*` 条目 — 请查看中央注册表",
        "sheets": "10 标签页主 Google Sheet 实时公开链接（Commenter 权限）",
        "none": "无（独立节点或控制平面）",
        "const": "动态治理宪章",
        "registry": "中央注册表",
    },
    "tr": {
        "heading": "## Canlı Yönetişim, Çapraz Depo Topolojisi ve Master Sheet Grafiği",
        "role": "Resmî Rol ve Mimari Katman",
        "stage": "GOV-STAGE-11 Teslimat Hattı",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "Standart yönetişim kapılı `PR -> main` (`dokploy_stage_enabled: false`)",
        "cp": "Yönetişim Kontrol Düzlemi Depoları",
        "upstream": "Üst Akış Sağlayıcılar",
        "downstream": "Alt Akış Tüketiciler (`LOCKSTEP` Eşleri)",
        "algos": "Kataloglanmış Çekirdek Algoritmalar (`GOV-ALGO-10`)",
        "algos_none": "Bu depoda kayıtlı `ALG-*` yok — merkezî kayıt defterine bakın",
        "sheets": "Canlı 10 Sekmeli Master Google Sheet (Herkese Açık Yorumcu Bağlantıları)",
        "none": "Yok (bağımsız düğüm)",
        "const": "Yaşayan Anayasa",
        "registry": "Merkezî Kayıt Defteri",
    },
    "ja": {
        "heading": "## ライブ・ガバナンス、リポジトリ間トポロジー＆マスターシート・グラフ",
        "role": "標準ロールとアーキテクチャ層",
        "stage": "GOV-STAGE-11 デリバリー経路",
        "stage_on": "`staging -> Dokploy Stage + Grafana k6 (AUD-05) -> main` (`dokploy_stage_enabled: true`)",
        "stage_off": "標準ガバナンス保護 `PR -> main` (`dokploy_stage_enabled: false`)",
        "cp": "ガバナンス制御プレーン",
        "upstream": "上流プロバイダー",
        "downstream": "下流コンシューマー（`LOCKSTEP` ピア）",
        "algos": "登録済みコアアルゴリズム（`GOV-ALGO-10`）",
        "algos_none": "このリポジトリ固有の `ALG-*` 項目はありません — 中央レジストリ参照",
        "sheets": "ライブ 10 タブ Master Google Sheet（公開コメント権限ディープリンク）",
        "none": "なし（独立ノード）",
        "const": "リビング憲法",
        "registry": "中央レジストリ",
    },
}


def _repo_link(org: str, slug: str) -> str:
    return f"[`{slug}`](https://github.com/{org}/{slug})"


def _format_peer_links(org: str, peers: list[str], empty_label: str) -> str:
    if not peers:
        return empty_label
    return " · ".join(_repo_link(org, p) for p in peers)


def render_readme_gov_graph(ctx: dict[str, Any], lang: str) -> str:
    L = LANG_LABELS.get(lang, LANG_LABELS["en"])
    org = ctx["organization"]
    repo = ctx["repo"]
    slug = repo["name"]
    dokploy = bool(repo.get("dokploy_stage_enabled"))
    layer = str(repo.get("layer") or "core")
    branch = str(repo.get("science_branch") or "architecture")
    ci_prof = str(repo.get("ci_profile") or "auto")
    about = str(repo.get("about_description") or repo.get("description") or "").strip()
    c_ver = ctx["constitution_version"]

    stage_badge = (
        "![GOV-STAGE-11](https://img.shields.io/badge/GOV--STAGE--11-staging_%E2%86%92_Dokploy_%2B_k6_%E2%86%92_main-0ea5e9)"
        if dokploy
        else "![GOV-STAGE-11](https://img.shields.io/badge/Governance-PR_%E2%86%92_main_(ci--actions%40v2)-10b981)"
    )

    cp_links = " · ".join(_repo_link(org, s) for s in ctx["control_plane_repos"])
    cp_line = f"{cp_links} · [{L['const']} `v{c_ver}`]({ctx['constitution_url']})"

    algos = ctx["algos"]
    if algos:
        algo_items = [
            f"[`{a['algo_id']}`]({a['permalink']}) ({a.get('name_en') or a.get('symbol_name')})"
            for a in algos
        ]
        algo_line = " · ".join(algo_items) + f" · [{L['registry']}]({ctx['algo_registry_url']})"
    else:
        algo_line = f"{L['algos_none']}: [{L['registry']}]({ctx['algo_registry_url']})"

    tab_links = " · ".join(
        f"[{t['order']}. `{t['name']}`]({t['url']})" for t in ctx["sheet_tabs"]
    )

    lines = [
        L["heading"],
        "",
        stage_badge,
        "",
        f"- **{L['role']}:** `{slug}` · `{layer}` / `{branch}` (`ci_profile: {ci_prof}`) — {about}",
        f"- **{L['stage']}:** {L['stage_on'] if dokploy else L['stage_off']}",
        f"- **{L['cp']}:** {cp_line}",
        f"- **{L['upstream']}:** {_format_peer_links(org, ctx['upstream'], L['none'])}",
        f"- **{L['downstream']}:** {_format_peer_links(org, ctx['downstream'], L['none'])}",
        f"- **{L['algos']}:** {algo_line}",
        f"- **{L['sheets']}:** {tab_links}",
    ]
    return "\n".join(lines)


def render_gemini_gov_graph(ctx: dict[str, Any]) -> str:
    org = ctx["organization"]
    repo = ctx["repo"]
    slug = repo["name"]
    dokploy = bool(repo.get("dokploy_stage_enabled"))
    stage_branch = str(repo.get("stage_branch") or "staging")
    c_ver = ctx["constitution_version"]
    up = ", ".join(f"`{p}`" for p in ctx["upstream"]) or "None"
    down = ", ".join(f"`{p}`" for p in ctx["downstream"]) or "None"
    algos = ", ".join(f"`{a['algo_id']}`" for a in ctx["algos"]) or "None (see `core-algorithms`)"
    test_cmds = " && ".join(f"`{c}`" for c in ctx["test_commands"])
    tabs = " · ".join(f"[{t['name']}]({t['url']})" for t in ctx["sheet_tabs"])

    stage_rule = (
        f"Runtime bugfix PRs MUST target `{stage_branch}` first (`TH-05`), verify Dokploy Stage + Grafana `k6` (`AUD-05`), then promote `{stage_branch} -> main`."
        if dokploy
        else "Non-Dokploy repository (`dokploy_stage_enabled: false`): open DCO-signed PRs directly against `main` with `ci-actions@v2` gates."
    )

    return "\n".join([
        f"## Live Governance Graph & Agent Preflight (`v{c_ver}`)",
        f"- **Preflight CLI:** `python3 ../task-hub/scripts/metarang_preflight.py --repos {slug} --format markdown --live-leases`",
        f"- **Edge MCP Tool:** `metarang_get_live_governance_context({{ \"repos\": [\"{slug}\"] }})`",
        f"- **Living Constitution:** [`governance-constitution.json`]({ctx['constitution_url']}) (`v{c_ver}` · `AE-MOD-01`, `AE-HC-02`, `GOV-STAGE-11`, `GOV-RCA-12`)",
        f"- **GOV-STAGE-11 Branch Rule:** {stage_rule}",
        f"- **Upstream Providers:** {up} · **Downstream `LOCKSTEP` Consumers:** {down}",
        f"- **Cataloged `ALG-*` Guards (`CG-ALGO-01`):** {algos} ([registry]({ctx['algo_registry_url']}))",
        f"- **Local Verification Commands:** {test_cmds}",
        f"- **Master Google Sheet (10 Live Commenter Tabs):** {tabs}",
    ])
