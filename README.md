<!-- METARANG-7LANG-HEADER-START -->
<div itemscope itemtype="https://schema.org/SoftwareSourceCode">
  <meta itemprop="name" content="WORLD-OF-METARANG / task-hub" />
  <meta itemprop="codeRepository" content="https://github.com/WORLD-OF-METARANG/task-hub" />
  <meta itemprop="programmingLanguage" content="Python, Cloudflare Workers, JSON Schema" />
  <meta itemprop="version" content="AUDIT-v2026.12.19-R3" />
  <meta itemprop="inLanguage" content="en-US" />
</div>

![Audit Version](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-audit-version.svg) ![40-Repo Readiness](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-stability.svg) ![8 Operational Flows](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-operational-flows.svg)

**Official Languages (7/7):** [English](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/README.md) · [فارسی](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.fa.md) · [العربية](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ar.md) · [Русский](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ru.md) · [简体中文](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.zh.md) · [Türkçe](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.tr.md) · [日本語](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ja.md)
> **Architectural Role (`Task, Algorithms & Code Graph`):** Master single-point-of-entry task registry, fair XP equity ledger, science pages, and contributor resume orchestrator.
<!-- METARANG-7LANG-HEADER-END -->

<div align="center">

# 🌐 WORLD-OF-METARANG — `task-hub`
### مرکز فرماندهی تسک‌های متن‌باز، معماری خودتوسعه‌گر ۳۹ مخزنی، ارزش‌گذاری XP و رزومه بین‌المللی توسعه‌دهندگان
### Central Open-Source Task Orchestrator, 39-Repo Autonomous Governance, XP Ledger & Verified Developer Portfolios

[![Organization](https://img.shields.io/badge/GitHub-WORLD--OF--METARANG-0A66C2?style=for-the-badge&logo=github)](https://github.com/WORLD-OF-METARANG)
[![Public Repositories](https://img.shields.io/badge/Open--Source_Repos-39_Active-00897B?style=for-the-badge)](./schema/repo-registry.json)
[![AI Spec Gate](https://img.shields.io/badge/AI_Audit-Gemini_3.8_Hard_Gate-7E57C2?style=for-the-badge)](https://github.com/WORLD-OF-METARANG/ci-actions)
[![Edge MCP](https://img.shields.io/badge/Cloudflare_Edge-/mcp_%26_/mcp/dev-F38020?style=for-the-badge&logo=cloudflare)](https://github.com/WORLD-OF-METARANG/ai-mcp-server)
[![License: AGPL-3.0](https://img.shields.io/badge/License-GNU_AGPLv3-blue?style=for-the-badge)](./LICENSE)

[**🇮🇷 راهنمای جامع فارسی**](#-معرفی-و-فلسفه-معماری-فارسی) · [**🏆 رتبه‌بندی زنده توسعه‌دهندگان (XP)**](#-تالار-افتخارات-و-رتبهبندی-زنده-توسعهدهندگان-بر-اساس-xp--developer-hall-of-fame--live-xp-leaderboard) · [**🇬🇧 Complete English Guide**](#-executive-overview--architecture-english) · [**🚀 ثبت تسک جدید / Open New Task**](https://github.com/WORLD-OF-METARANG/task-hub/issues/new/choose) · [**📡 دیسکاشن و رسانه / Media Hub**](https://github.com/WORLD-OF-METARANG/metarang-media/discussions)

![WORLD-OF-METARANG 3D Architecture Graph](./docs/architecture/preview.png)

</div>

---

## 🇮🇷 معرفی و فلسفه معماری (فارسی)

مخزن **`WORLD-OF-METARANG/task-hub`** نقطه ورودی یکپارچه (**Single Point of Entry**)، موتور ممیزی معماری و دفتر کل رسمی امتیازدهی (**XP**) و صدور **رزومه بین‌المللی متن‌باز** برای تمام **۳۹ مخزن عمومی** متاورس رنگ ([**Metaverse Rang — metarang.com**](https://metarang.com)) است.

در این زیست‌بوم:
* **مسدودسازی تسک‌های پراکنده:** در ۳۸ مخزن دیگر سازمان، ایجاد دستی فیچر یا تسک توسط `reusable-issue-guard.yml` بسته شده و تنها گزارش باگ (`bug`) مجاز است؛ تمامی تسک‌های مهندسی از همین مخزن یا پل رسمی **Google Sheets + Gemini** آغاز می‌شوند.
* **بها دادن واقعی و قابل استناد به توسعه‌دهندگان:** هر مشارکت‌کننده با شناسه شهروندی (`HM-xxxxxxx`) پس از مرج هر Pull Request و عبور از گیت‌های امنیتی و داوری هوشمند **Gemini 3.8**، امتیاز وزنی (`XP`)، ضریب کیفیت اجرایی (`Q_exec`) و سند کارنامه مستقل هوش مصنوعی دریافت می‌کند که بلافاصله جایگاه او را در تالار افتخارات میانه همین صفحه ارتقا می‌دهد.

---

## 🔄 چرخه حیات هوشمند تسک‌ها (تک‌مخزنی و مشترک چندمخزنی)

1. **ثبت دوکاناله تسک (مستقیم در GitHub یا از طریق Gemini + Google Sheets):**
   * تسک‌ها از طریق یکی از **۶ قالب رسمی** در `.github/ISSUE_TEMPLATE/` یا از طریق شیت مرکزی (`apps-script/Code.gs`) ثبت می‌شوند.
   * **قانون طلایی خرد کردن تسک‌ها (حداکثر ۱۰ روز):** هیچ تسک اجرایی منفردی نباید بیش از **۱۰ روز** زمان ببرد. اپیک‌ها و تسک‌های بزرگ به زیرتسک‌های شفاف ۱ تا ۱۰ روزه شکسته می‌شوند و به‌صورت خودکار به **مایلستون‌های دوگانه (بر اساس Epic + فصل/ماه)** و برچسب‌های استاندارد متصل می‌گردند.
2. **ممیزی عمیق پیش از اجرا توسط هوش مصنوعی (AI Deep Architectural Audit):**
   * به محض باز شدن تسک در `task-hub`، موتور ممیزی با خواندن شناسنامه مخزن (`metarang.dna.json` از `repo-topology`)، گراف وابستگی کد (`code-graph`) و قراردادهای مرجع (`shared-contracts`)، گزارشی جامع زیر ایشو کامنت می‌کند که شامل:
     * **پیشنهادات دقیق زیرساخت و ارتقای سازگار تکنولوژی** در مرز همان تسک.
     * **ارجاع خودکار تغییرات بنیادین به حاکمیت دائو:** اگر ارتقای تکنولوژی نیازمند تغییر ساختاری یا شکننده باشد، به‌صورت مجزا با برچسب `rfc:dao-governance` به مخازن [`dao-governance`](https://github.com/WORLD-OF-METARANG/dao-governance) و [`executive-specs`](https://github.com/WORLD-OF-METARANG/executive-specs) لینک و ثبت می‌شود.
     * **تعیین آدرس دقیق دایرکتوری هدف و چرایی معماری ایجاد آن.**
3. **دروازه تأیید دو مرحله‌ای (`status:approved`) و ساخت خودکار دایرکتوری، `README.md` و شاخه:**
   * هیچ پوشه یا شاخه‌ای پیش از تأیید معمار ساخته نمی‌شود. به محض الصاق برچسب **`status:approved`**:
     * شاخه استاندارد `task/{TASK-UID}` در مخزن (یا مخازن) هدف ایجاد می‌شود.
     * دایرکتوری ماژول در مسیر استاندارد فریم‌ورک مخزن ساخته می‌شود؛ اگر آن دایرکتوری فاقد `README.md` باشد، یک **`README.md` کامل** (شامل شرح تسک، علت معماری ایجاد دایرکتوری، قراردادهای ورودی/خروجی و معیارهای پذیرش) در آن تولید می‌شود و اگر از قبل `README.md` داشته باشد، به‌صورت غیرمخرب به‌روزرسانی می‌گردد.
     * فایل مانیفست ماشین‌خوان `.metarang/tasks/{TASK-UID}.json` ثبت و **Draft PR** اولیه همراه با چک‌لیست مراحل باز می‌شود.
4. **شفافیت ۱۰۰٪ در تسک‌های مشترک (چندمخزنی):**
   * در تسک‌های مشترک (`cross:dual-repo` یا `cross:multi-repo`)، علاوه بر حفظ ایشوی مادر در `task-hub`، در **تمامی مخازن مشترک نیز ایشوهای همگام ایجاد می‌شود** که حاوی **جدول زنده وضعیت وابستگی‌ها (`depends_on`)** است. بنابراین هر توسعه‌دهنده بدون نیاز به جستجو در مخازن دیگر، دقیقاً در همان ایشوی متعلق به خودش می‌بیند کدام پیش‌نیاز همکارش تکمیل یا مرج شده است.
5. **به‌روزرسانی هم‌زمان نقشه راه و انتشار در دیسکاشن‌های `metarang-media`:**
   * در لحظه ثبت و تأیید تسک، بوردهای نقشه راه **GitHub Projects V2** (بورد کلان + بورد تخصصی) به‌روز شده و رویداد ویژگی/تسک جدید به‌صورت دوزبانه در بخش **Discussions** مخزن رسانه [`WORLD-OF-METARANG/metarang-media`](https://github.com/WORLD-OF-METARANG/metarang-media/discussions) منتشر می‌گردد.
6. **مکانیزم ضدخطا و اصلاح دایرکتوری اشتباه (`task:reprovision` و `task:abort`):**
   * از آنجا که اسکلت تسک روی شاخه `task/{TASK-UID}` (در قالب Draft PR) و با مانیفست `.metarang/tasks/{TASK-UID}.json` ساخته می‌شود، تاریخچه `main` هرگز آلوده نمی‌شود:
     * اگر مسیر دایرکتوری یا نام مخزن در ایشو اصلاح شود و برچسب **`task:reprovision`** بخورد: در صورتی که توسعه‌دهنده هنوز کدنویسی نکرده باشد، مسیر قبلی پاک و مسیر و `README.md` جدید جایگزین می‌شود؛ و اگر توسعه‌دهنده کدنویسی را آغاز کرده باشد، تمام فایل‌ها بدون سوختن حتی یک خط کد با انتقال درختی Git (`git mv`) به دایرکتوری صحیح منتقل می‌شوند.
     * با برچسب **`task:abort`**، شاخه و Draft PR اشتباه بدون هیچ ردپایی روی `main` بسته و پاک‌سازی می‌شوند.
7. **ارزیابی مرحله‌به‌مرحله (`review:stage`) و پایش خودکار مهلت زمانی (SLA):**
   * توسعه‌دهنده در حین کار روی Draft PR می‌تواند با هر Push و الصاق برچسب **`review:stage`**، بازخورد و امتیاز مرحله‌ای هوش مصنوعی Gemini را پیش از مرج نهایی دریافت کند.
   * کرون‌جاب ۳۰ دقیقه‌ای سازمان، تسک‌های تخصیص‌یافته را رصد می‌کند: **۲۴ ساعت پیش از اتمام مهلت SLA** هشدار خودکار (`sla:warning`) در ایشو و پیام‌رسان بله ارسال می‌شود و در صورت عدم فعالیت پس از سررسید، تسک به‌طور خودکار آزاد (**Auto-Unassign**) می‌گردد تا روند توسعه متوقف نماند.

---

<!-- METARANG-DEVELOPER-RANKING:START -->
<div align="center">

### 🏆 تالار افتخارات و رتبه‌بندی زنده توسعه‌دهندگان (بر اساس XP) | Developer Hall of Fame & Live XP Leaderboard

در زیست‌بوم متن‌باز **`WORLD-OF-METARANG`**، توسعه‌دهندگان قلب تپنده معماری هستند. هر خط کد پس از تأیید گیت‌های امنیتی و داوری هوشمند **Gemini AI Spec Gate** به امتیاز تخصصی (**XP**) و **رزومه بین‌المللی قابل استناد** تبدیل شده و به‌صورت زنده در میانه این مخزن ارج نهاده می‌شود.

*Every merged Pull Request audited by Gemini AI Spec Gate & Zero-Override CI automatically elevates a developer's live XP rank and verifiable international engineering portfolio below.*

</div>

<table align="center">
  <tr>
    <td align="center" width="290">
      <a href="https://github.com/hosseinqadiri">
        <img src="https://github.com/hosseinqadiri.png?size=120" width="96" height="96" alt="@hosseinqadiri" style="border-radius:50%;" />
      </a><br/>
      <strong>🥇 #1 — @hosseinqadiri</strong><br/>
      <code>HM-2000001</code><br/>
      <img src="https://img.shields.io/badge/Tier-L4_Grand_Architect-FFB300?style=flat-square" alt="🏛️ Grand Architect / معمار ارشد" /><br/>
      <sub><strong>71,143.0 XP</strong> · اعتبار: <strong>97.8/100</strong></sub><br/>
      <sub>✅ 49 تسک در 15 مخزن</sub><br/>
      <sub>🔬 governance-task-ledger</sub><br/>
      <a href="./contributors/profiles/HM-2000001.md">📄 رزومه بین‌الملل | Portfolio</a> · <a href="./contributors/evaluations/HM-2000001/">🤖 کارنامه‌های AI</a>
    </td>
    <td align="center" width="290">
      <a href="https://github.com/theAwmin">
        <img src="https://github.com/theAwmin.png?size=120" width="96" height="96" alt="@theAwmin" style="border-radius:50%;" />
      </a><br/>
      <strong>🥈 #2 — @theAwmin</strong><br/>
      <code>HM-2000007</code><br/>
      <img src="https://img.shields.io/badge/Tier-L3_Principal-7E57C2?style=flat-square" alt="⚡ Principal Engineer / مهندس راهبر" /><br/>
      <sub><strong>7,030.0 XP</strong> · اعتبار: <strong>97.5/100</strong></sub><br/>
      <sub>✅ 3 تسک در 1 مخزن</sub><br/>
      <sub>🔬 Modern Frontend Engineering & Web Rendering</sub><br/>
      <a href="./contributors/profiles/HM-2000007.md">📄 رزومه بین‌الملل | Portfolio</a> · <a href="./contributors/evaluations/HM-2000007/">🤖 کارنامه‌های AI</a>
    </td>
  </tr>
</table>

| رتبه / Rank | توسعه‌دهنده / Developer | شناسه شهروندی / Citizen ID | سطح تخصصی / Tier Badge | مجموع امتیاز / Total XP | اعتبار اجرایی / Reliability | قوی‌ترین شاخه علمی / Top Science Domain | تسک‌ها (مخازن) / Tasks (Repos) | رزومه بین‌الملل و کارنامه AI / Verified Portfolio |
| :---: | :--- | :---: | :--- | :---: | :---: | :--- | :---: | :--- |
| **🥇 #1** | <img src="https://github.com/hosseinqadiri.png?size=40" width="24" height="24" align="absmiddle" /> [**@hosseinqadiri**](https://github.com/hosseinqadiri) | `HM-2000001` | 🏛️ Grand Architect / معمار ارشد | **71,143.0 XP** | **97.8 / 100** | `governance-task-ledger` (governance-task-ledger) | `49` (`15` repos) | [📘 رزومه / Resume](./contributors/profiles/HM-2000001.md) · [🤖 کارنامه AI](./contributors/evaluations/HM-2000001/) |
| **🥈 #2** | <img src="https://github.com/theAwmin.png?size=40" width="24" height="24" align="absmiddle" /> [**@theAwmin**](https://github.com/theAwmin) | `HM-2000007` | ⚡ Principal Engineer / مهندس راهبر | **7,030.0 XP** | **97.5 / 100** | `frontend-engineering` (مهندسی فرانت‌اند مدرن، وب‌اپلیکیشن و رندرینگ وب) | `3` (`1` repos) | [📘 رزومه / Resume](./contributors/profiles/HM-2000007.md) · [🤖 کارنامه AI](./contributors/evaluations/HM-2000007/) |

> 📌 **فرمول شفاف پاداش مهندسی (`scoring-matrix.json`):** `S_final = B_level × (1 + W_tech + W_platform + W_cross) × Q_exec`  
> مشاهده جدول کامل و فهرست مجریان فعال: [**`contributors/LEADERBOARD.md`**](./contributors/LEADERBOARD.md) · [**`contributors/ACTIVE_ROSTER.md`**](./contributors/ACTIVE_ROSTER.md) · [**`sciences/README.md`**](./sciences/README.md)
<!-- METARANG-DEVELOPER-RANKING:END -->

---

## 🧬 ۷ شاخه علمی و ماتریس ارزش‌گذاری مهندسی (`scoring-matrix.json`)

تمامی ۳۹ مخزن عمومی سازمان در **۷ شاخه علمی** طبقه‌بندی شده‌اند ([مشاهده نقشه کامل علوم و مخازن](./sciences/README.md)):

| شاخه علمی / Scientific Domain | پشته فناوری مرجع / Core Stack | صفحه تخصصی و مخازن |
| :--- | :--- | :---: |
| **۱. معماری UI/UX و دیزاین سیستم** (`UI/UX & Spatial Design`) | `Figma` · `Design Tokens` · `RTL/LTR` · `VR Spatial UX` | [`ui-ux-design-systems.md`](./sciences/ui-ux-design-systems.md) |
| **۲. مهندسی فرانت‌اند و رندرینگ وب** (`Modern Frontend & Web3`) | `Next.js 16` · `React 19` · `TypeScript` · `Tailwind v4` · `viem + wagmi v2` | [`frontend-engineering.md`](./sciences/frontend-engineering.md) |
| **۳. سیستم‌های توزیع‌شده و میکروسرویس** (`Distributed Backend`) | `Go 1.26` · `gRPC/Protobuf` · `Laravel 13` · `PHP 8.4` · `Redis` | [`backend-distributed.md`](./sciences/backend-distributed.md) |
| **۴. جهان سه‌بعدی، یونیتی ۶ و GIS** (`3D Worlds, Unity 6 & GIS`) | `Unity 6` · `C#` · `WebGL / Quest 3` · `GLB/KTX2` · `PostGIS / 3D Globe` | [`3d-spatial-unity.md`](./sciences/3d-spatial-unity.md) |
| **۵. بلاک‌چین، قرارداد هوشمند و دائو** (`Blockchain & Tokenomics`) | `Solidity 0.8.24` · `Foundry` · `Arbitrum One` · `Uniswap V3` · `DAO` | [`blockchain-cryptography.md`](./sciences/blockchain-cryptography.md) |
| **۶. هوش مصنوعی، گراف کد و MCP** (`AI Agents, AST Graph & MCP`) | `Cloudflare Workers` · `D1 FTS5` · `Dual /mcp & /mcp/dev` · `Gemini 3.8` | [`ai-agents-mcp.md`](./sciences/ai-agents-mcp.md) |
| **۷. امنیت سایبری و زیرساخت CI/CD** (`DevSecOps & Edge Infra`) | `ci-actions@v2` · `Semgrep SAST` · `Trivy` · `Gitleaks` · `Dokploy` | [`devops-cybersecurity.md`](./sciences/devops-cybersecurity.md) |

### فرمول محاسبه امتیاز نهایی مجری (`XP`)
$$\text{Base Task Score } (S_{\text{task}}) = B_{\text{level}} \times (1 + W_{\text{tech}} + W_{\text{platform}} + W_{\text{cross}})$$
$$\text{Final Developer XP } (S_{\text{final}}) = S_{\text{task}} \times Q_{\text{exec}} \quad \text{where } Q_{\text{exec}} \in [0.70, 1.25]$$

* **سطوح پایه (`B_level`):** `L1-starter = 100` · `L2-standard = 250` · `L3-advanced = 500` · `L4-architect = 1000`
* **۵ شاخص ارزیابی کیفیت (`Q_exec`):** امنیت و انطباق ساختاری (`25%`) + پوشش تست و نمره کیفی Gemini AI (`25%`) + بهره‌وری بازبینی کد (`20%`) + تحویل به‌موقع در مهلت SLA (`15%`) + کیفیت مستندسازی و استاندارد کامیت (`15%`).

---

## 🇬🇧 Executive Overview & Architecture (English)

**`WORLD-OF-METARANG/task-hub`** is the **Single Point of Entry**, Autonomous Architecture Governance Engine, and Verified **XP & International Open-Source Portfolio Ledger** governing all **39 public repositories** of the [**Metaverse Rang (MetaRang)**](https://metarang.com) ecosystem.

### Key Engineering & Governance Capabilities
1. **Dual-Channel Task Authoring (GitHub Forms + Gemini/Google Sheets Bridge):**
   * Tasks are authored either directly via the **6 domain YAML templates** (`.github/ISSUE_TEMPLATE/`) or classified in batches via the dedicated Gemini Task-Authoring workflow synced through **Google Sheets (`apps-script/Code.gs`)** with automated template schema archival (`schema/templates-archive/`).
   * **Strict `≤ 10-Day` Decomposition Rule & Dual Milestones:** Large initiatives are decomposed into focused tasks of **at most 10 days**, automatically categorized under **Dual Milestones** (*Epic Milestone* + *Quarterly/Monthly Delivery Milestone*) and standardized taxonomy labels.
2. **Deep Pre-Flight AI Audit & Two-Stage Directory Scaffolding (`status:approved`):**
   * Upon issue creation, the AI Architect inspects `metarang.dna.json` (`repo-topology`), AST blast radius (`code-graph`), and canonical schemas (`shared-contracts`), posting an architectural audit comment with non-breaking infrastructure/technology recommendations, proposed target module path, and architectural rationale.
   * Fundamental or breaking technology upgrades are automatically spun out and linked as formal **RFC / ADR proposals** for [`dao-governance`](https://github.com/WORLD-OF-METARANG/dao-governance) and [`executive-specs`](https://github.com/WORLD-OF-METARANG/executive-specs) (`rfc:dao-governance`).
   * Once an architect applies **`status:approved`**, the orchestrator automatically creates branch `task/{TASK-UID}`, scaffolds the target directory, generates a comprehensive module **`README.md`** (or non-destructively updates an existing `README.md`), writes `.metarang/tasks/{TASK-UID}.json`, and opens a linked **Draft PR**.
3. **100% Transparent Multi-Repository Tasks & Live Roadmap / Media Broadcast:**
   * For shared cross-repository tasks (`cross:dual-repo`, `cross:multi-repo`), `task-hub` retains the master issue while **automatically mirroring linked child issues into every participating repository** with a live **Cross-Repo Dependency Status Table**—allowing every developer to track upstream/downstream peer dependencies directly inside their assigned issue.
   * Simultaneously, **GitHub Projects V2** roadmaps update in real time and bilingual event announcements publish automatically to [**`WORLD-OF-METARANG/metarang-media` Discussions**](https://github.com/WORLD-OF-METARANG/metarang-media/discussions).
4. **Error-Proof Directory Relocation (`task:reprovision`) & Stage Checkpoints (`review:stage`):**
   * If a scaffolded directory path or target repository needs correction, editing the issue and applying **`task:reprovision`** reconciles `.metarang/tasks/{TASK-UID}.json`—cleanly replacing untouched scaffolds or executing a lossless Git tree move (`git mv`) if developer commits already exist on `task/{TASK-UID}`, without ever polluting `main`.
   * Applying **`review:stage`** on a Draft PR triggers an intermediate Gemini 3.8 stage-checkpoint review prior to final merge.
   * Automated 30-minute SLA timers post a **24-hour warning (`sla:warning`)** via GitHub & Bale and **auto-unassign** stalled tasks upon SLA expiration.

---

## 🗂️ ساختار مخزن و قالب‌های رسمی | Repository Map & Official Task Templates

| مسیر / Path | نقش در معماری / Architectural Role |
| :--- | :--- |
| `.github/ISSUE_TEMPLATE/` | ۶ قالب رسمی ثبت تسک (`01-ui-ux`, `02-frontend`, `03-backend`, `04-3d-unity`, `05-blockchain-ai-security`, `06-cross-repo-epic`) |
| `contributors/` | تالار افتخارات (`LEADERBOARD.md`)، مجریان فعال (`ACTIVE_ROSTER.md`)، رزومه‌های بین‌الملل (`profiles/HM-*.md`) و کارنامه‌های هوش مصنوعی (`evaluations/`) |
| `ledger/` | دفتر کل ماشین‌خوان تسک‌ها (`tasks-index.json`)، تکمیل‌های تأییدشده (`verified-completions.json`) و لاگ متقاضیان (`applicants-log.json`) |
| `schema/` | رجیستری ۳۹ مخزن (`repo-registry.json`)، گراف معماری سه‌بعدی (`architecture-graph.json`)، ماتریس امتیاز (`scoring-matrix.json`) و اسکیمای قالب‌ها (`v2.2.0`) |
| `sciences/` | صفحات زنده ۷ شاخه علمی، پشته فناوری و برترین متخصصان هر حوزه |
| `apps-script/` & `worker/` | پل دوطرفه Google Sheets (`Code.gs`) و ورکر حکمرانی کلودفلر (توزیع تسک، محاسبه ۵ شاخص KPI، همگام‌سازی Projects V2 و `metarang-media`) |
| `docs/architecture/` | نمایشگر تعاملی گراف سه‌بعدی WebGL/Three.js معماری ۳۹ مخزن سازمان |

### 🚀 راهنمای سریع مشارکت برای توسعه‌دهندگان | Quick Start for Contributors
1. در بخش [**Issues**](https://github.com/WORLD-OF-METARANG/task-hub/issues) تسک دارای برچسب `status:approved` متناسب با تخصص خود را انتخاب کرده و زیر آن کامنت بگذارید:  
   `/apply @YourGitHubUsername HM-XXXXXXX`
2. روی شاخه ازپیش‌ساخته‌شده `task/{TASK-UID}` و Draft PR مربوطه کدنویسی کنید (برای دریافت بازخورد میانی هوش مصنوعی در هر مرحله، برچسب `review:stage` بزنید).
3. پس از تکمیل تست‌ها، PR را از حالت Draft خارج کنید تا پس از تأیید گیت‌های امنیتی و **Gemini 3.8 AI Spec Hard Gate**، امتیاز XP و رزومه بین‌المللی شما به‌طور خودکار در میانه همین صفحه ثبت شود.

---

<div align="center">
  <sub>Built with Open-Source Transparency by <strong><a href="https://github.com/WORLD-OF-METARANG">WORLD-OF-METARANG</a></strong> · Powered by <a href="https://metarang.com">Metaverse Rang</a> · Licensed under <a href="./LICENSE">GNU AGPL-3.0</a></sub>
</div>
