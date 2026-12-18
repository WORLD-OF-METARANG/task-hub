#!/usr/bin/env python3
"""
Compiles the complete, deduplicated historical & current event ledger up to today
across all standardized Discussion categories in WORLD-OF-METARANG/metarang-media.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_queue() -> dict:
    tasks_idx = json.loads((ROOT / "ledger" / "tasks-index.json").read_text(encoding="utf-8")).get("tasks", [])
    completions = json.loads((ROOT / "ledger" / "verified-completions.json").read_text(encoding="utf-8")).get("completions", [])
    repos_raw = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
    repos = repos_raw.get("repositories", repos_raw) if isinstance(repos_raw, dict) else repos_raw
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    items = []

    def add(canonical_id, category, badge, uid, target_repo, title_en, title_fa, summary_en, summary_fa, **extra):
        rec = {
            "canonicalId": canonical_id,
            "categorySlug": category,
            "eventKind": extra.pop("eventKind", category.upper().replace("-", "_")),
            "badgePrefix": badge,
            "uid": uid,
            "targetRepo": target_repo,
            "titleEn": title_en,
            "titleFa": title_fa,
            "summaryEn": summary_en,
            "summaryFa": summary_fa,
            "timestampIso": extra.pop("timestampIso", now_iso),
            "status": "QUEUED",
            **extra,
        }
        items.append(rec)

    # 1. NEWS
    add(
        "NEWS:ORG-LAUNCH-V23", "news", "ECOSYSTEM NEWS", "ORG-METARANG-V2.3", "metarang-media",
        "Official Launch of WORLD-OF-METARANG 39-Repository Open-Source Ecosystem & Governance v2.3",
        "راه‌اندازی رسمی اکوسیستم متن‌باز ۳۹ مخزنی WORLD-OF-METARANG و زیرساخت حاکمیتی نسخه ۲.۳",
        "WORLD-OF-METARANG unifies 39 open-source repositories across Web3 (Arbitrum One), Golang microservices, Unity 6 3D clients, PostGIS spatial maps, 7-language localization, and Edge AI MCP gateways under a transparent specialist credit ledger.",
        "سازمان بین‌المللی WORLD-OF-METARANG با یکپارچه‌سازی ۳۹ مخزن متن‌باز در حوزه‌های بلاک‌چین، میکروسرویس‌های Go، دنیای سه‌بعدی Unity 6، نقشه مکانی، موتور ۷ زبانه و هوش مصنوعی لبه، زیرساخت حاکمیتی و کارنامه شفاف متخصصان نسخه ۲.۳ را عملیاتی کرد.",
        sourceUrl="https://github.com/WORLD-OF-METARANG"
    )

    # 2. EXECUTIVE DOCS
    add(
        "EXEC:CHARTER-V23", "executive-docs", "EXECUTIVE CHARTER", "GOV-CHARTER-V2.3", "task-hub",
        "Constitutional Issue-First Governance, 4 Zero-Override Hard Gates & Bidirectional Media Back-Links",
        "منشور حاکمیتی ثبت تسک، دروازه‌های چهارگانه Zero-Override و لینک‌سازی بازگشتی رسانه",
        "Establishes task-hub as the single point of task intake, enforces 4 blocking CI/Security/AI gates via ci-actions@v2, automates specialist XP & resume attribution, and links every engineering milestone bidirectionally with Organization Discussions.",
        "تثبیت مخزن task-hub به‌عنوان درگاه واحد تعریف تسک، اعمال ۴ دروازه مسدودکننده تست، امنیت و تطبیق مشخصات هوش مصنوعی، ثبت خودکار امتیاز در رزومه بین‌الملل و لینک‌سازی دوطرفه با دیسکاشن‌های سازمان.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub"
    )
    add(
        "EXEC:INFRA-READINESS-SIGNOFF", "executive-docs", "AUDIT SIGN-OFF", "AUDIT-v2026.12.18-READINESS", "ci-actions",
        "End-to-End Infrastructure Readiness Sign-Off Certificate (EP-INFRA-00 Completed)",
        "گواهی رسمی آماده‌باش کامل زیرساخت‌های سازمان و تکمیل اپیک EP-INFRA-00",
        "Formal verification across task-hub, ci-actions@v2, code-graph, ai-mcp-server, shared-contracts, shared-sdk, blockchain-abi, i18n-engine, github-bale-router, metarang-media, and security-http3-api unlocking product execution waves.",
        "تأییدیه رسمی ممیزی سرتاسری زیرساخت‌های ۱۱گانه سازمان و بازگشایی رسمی موج‌های اجرایی اپیک‌های ورود به ملک، تقویم، اتحاد و تست بار ایجنتی.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub/issues/41"
    )
    add(
        "EXEC:ALLIANCE-ARCH-V2", "executive-docs", "ARCHITECTURE RFC", "EP-ALN-00-SPEC", "executive-specs",
        "Contract-First Alliance Ecosystem, Dual Collaborative Land Gate & 1300-Level Citizenship Spec",
        "مشخصات کلان سامانه اتحاد، شرط دو زمین مشارکتی و اتصال به الگوریتم ۱۳۰۰ سطح شهروندی",
        "Defines the 4-wave cross-repository architecture for MetaRang Alliances including 2-parcel escrow gating, Uniswap V3 PSC/PSD treasury, 3D marketplace booths, and Zero-Leak STEALTH_HIDDEN privacy.",
        "تعریف معماری ۴ موجی سامانه اتحاد شامل قفل حداقل ۲ زمین مشارکتی، خزانه PSC/PSD متصل به استخر نقدینگی، غرفه مارکت‌پلیس سه‌بعدی و حفاظت کامل از اتحادهای مخفی.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub/issues/24"
    )
    add(
        "EXEC:PROPERTY-ENTRY-SPEC", "executive-docs", "ARCHITECTURE RFC", "EP-ENTRY-00-SPEC", "shared-contracts",
        "Authoritative 3D Property-Entry & Cross-Platform Calendar Synchronization Specification",
        "سند معماری ورود معتبر به ملک سه‌بعدی و همگام‌سازی تقویم میان‌مخزنی",
        "Specifies gRPC/Protobuf & WebSocket contracts connecting core-microservices, world-3d-server, app-reactjs, and i18n-engine for real-time citizen property entry and event scheduling.",
        "تعیین قراردادهای gRPC/Protobuf و WebSocket میان میکروسرویس‌های هسته، سرور سه‌بعدی یونیتی و کلاینت ری‌اکت جهت ورود امن شهروندان به املاک و مدیریت تقویم رویدادها.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/shared-contracts"
    )

    # 3. ALGORITHMS
    add(
        "ALGO:MULTI-REPO-EQUITY-XP", "algorithms", "ALGORITHM SPEC", "ALGO-XP-EQUITY-V2.3", "task-hub",
        "Effort-Preserving Multi-Repo XP Equity Pool (gamma) & 5-KPI Execution Quality Scoring",
        "فرمول ریاضی استخر هم‌افزایی امتیاز چندمخزنی و ارزیابی ۵ شاخص کیفیت اجرا",
        "Prevents multi-PR score inflation while protecting specialist engineering rights across N repositories via Pool(N) = S_task * min(2.0, 1 + 0.25*(N-1)) combined with 5 weighted KPI multipliers.",
        "جلوگیری از تورم کاذب امتیاز در تسک‌های چندمخزنی هم‌زمان با حفظ کامل حقوق مهندسی متخصصان از طریق ضریب سربار مخازن مستقل و ۵ شاخص کیفی ارزیابی کد.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub"
    )
    add(
        "ALGO:USL-1M-CCU-SSU", "algorithms", "SCALABILITY MATH", "ALGO-USL-SSU-1M", "core-algorithms",
        "Universal Scalability Law (1M CCU), 3x Pioneer Bonus, 36-Day Reverse Timer & 100% Stability Share Pool",
        "مدل ریاضی ظرفیت ۱ میلیون کاربر هم‌زمان (USL)، پاداش ۳ برابری پیشگام، تایمر ۳۶ روزه و واحد سهم پایداری",
        "Models contention (sigma) and coherency locks (kappa) up to 1,000,000 concurrent users, awards 3.0x on a specialist's first bottleneck fix, decays velocity bonus smoothly over 864h with zero penalty floor, and normalizes 100% Organization Stability Share.",
        "مدل‌سازی ریاضی گلوگاه‌ها تا سقف ۱ میلیون کاربر هم‌زمان همراه با پاداش ۳ برابری اولین حل گلوگاه، تایمر معکوس ترکیبی ۳۶ روزه بدون جریمه منفی و توزیع ۱۰۰٪ سهم پایداری سازمان.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/core-algorithms"
    )
    add(
        "ALGO:CITIZEN-1300-ALLIANCE", "algorithms", "GOVERNANCE MATH", "MR-ALN-01-ALGO", "core-algorithms",
        "1300-Level Exponential Alliance Capacity, Equity Dilution & Sybil-Resistant Weighted Voting",
        "الگوریتم ظرفیت تصاعدی ۱۳۰۰ سطح شهروندی، رقیق‌شدگی سهام و رأی‌گیری مقاوم در برابر سیبیل",
        "Overflow-safe mathematical formulation linking Founding_Level_Threshold and Exponential_Member_Capacity to citizen progression levels and territory power ranking.",
        "فرموله‌سازی ریاضی بدون سرریز برای سطح مجاز تأسیس اتحاد، رشد تصاعدی سقف اعضا بر پایه ۱۳۰۰ سطح شهروندی و وزن‌دهی رأی.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub/issues/25"
    )

    # 4. SERVICE ANNOUNCEMENTS
    add(
        "ANNOUNCE:ZERO-OVERRIDE-SHA-PIN", "service-announcements", "GOVERNANCE POLICY", "SEC-POLICY-2026-12", "ci-actions",
        "Mandatory 40-Char GitHub Action SHA Pinning, GOTOOLCHAIN=auto & Child-Repo Bug-Only Lock",
        "الزام پین کردن هش ۴۰ کاراکتری اکشن‌ها، ارتقای امنیتی Go 1.26 و قفل Bug-Only مخازن فرعی",
        "All third-party workflow actions across 39 repositories require immutable 40-char commit SHAs; child repositories accept bug reports only while all scored tasks route through task-hub.",
        "تمامی اکشن‌های خارجی در ورک‌فلوهای ۳۹ مخزن ملزم به استفاده از هش ۴۰ کاراکتری کامیت هستند و ثبت تسک‌های امتیازدار منحصراً از مسیر task-hub انجام می‌شود.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/ci-actions"
    )
    add(
        "ANNOUNCE:ZERO-SPAM-MEDIA-BRIEF", "service-announcements", "OPS UPDATE", "BALE-MEDIA-V2.3", "github-bale-router",
        "Zero-Spam Workgroup Bot Filtering & Automated Bilingual Media Brief Dispatch Activated",
        "فعال‌سازی فیلتر حذف اسپم کامیت‌های ربات در گروه‌های کاری و ارسال خودکار بسته خبری رسانه",
        "Automated 30-minute archive/ledger bot commits are now muted in team chatrooms; workgroups receive clean engineering events and actionable bilingual Media Briefs upon official Discussion publication.",
        "پیام‌های تکراری کامیت‌های خودکار آرشیو ربات در گروه‌های کاری متوقف شد و گروه رسانه صرفاً بسته‌های خبری آماده بازنشر برای شبکه‌های اجتماعی را دریافت می‌کند.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/github-bale-router/pull/4"
    )

    # 5. TUTORIALS & GUIDES
    add(
        "GUIDE:CONTRIBUTOR-XP-RESUME", "tutorials-guides", "DEVELOPER GUIDE", "GUIDE-TASK-HUB-XP", "task-hub",
        "How to Contribute to WORLD-OF-METARANG, Pass the 4 Hard Gates & Build Your Verified International Resume",
        "راهنمای جامع مشارکت در متارنگ، عبور از ۴ گیت کنترل کیفیت و ثبت رزومه بین‌المللی متن‌باز",
        "Step-by-step workflow for claiming unblocked tasks in task-hub, signing DCO commits (-s), linking Citizen-ID, passing local tests & security scans, and earning verified XP.",
        "آموزش گام‌به‌گام انتخاب تسک‌های باز در task-hub، ثبت امضای حقوقی DCO، درج شناسه شهروندی، پاس کردن گیت‌های چهارگانه و دریافت امتیاز در کارنامه بین‌المللی.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub"
    )
    add(
        "GUIDE:GEMINI-CLI-MCP-DEV", "tutorials-guides", "AI WORKFLOW GUIDE", "GUIDE-GEMINI-CLI-MCP", "ai-mcp-server",
        "Autonomous Multi-Repo Engineering with Gemini CLI, GEMINI.md & /mcp/dev CodeGraphRPC",
        "راهنمای توسعه هوشمند میان‌مخزنی با Gemini CLI، فایل‌های GEMINI.md و سرور /mcp/dev",
        "Configure .gemini/settings.json via metarang://cli/gemini-config to inspect task specs, 11 Arbitrum ABIs, 7-language manifests, and AST blast radius across 39 repositories.",
        "نحوه پیکربندی Gemini CLI و استفاده از ابزارهای تحلیل تسک، قراردادهای مرجع و شعاع اثر گراف کد در سراسر ۳۹ مخزن سازمان.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/ai-mcp-server/pull/12"
    )

    # 6. FEATURES
    add(
        "FEAT:ABI-I18N-7LANG-PIPELINE", "features", "PLATFORM FEATURE", "FEAT-ABI-I18N-V1.1", "shared-sdk",
        "Deterministic 11-Contract Arbitrum One ABI Pipeline & 7-Language (1,819 Keys) Parity Engine",
        "بهره‌برداری از پایپ‌لاین ۱۱ قرارداد هوشمند Arbitrum و موتور هم‌تراز ۷ زبان رسمی (۱,۸۱۹ کلید)",
        "Delivers SHA-256 verified ABI bundles and full key parity across Persian, English, Arabic, Russian, Chinese, Turkish, and Japanese in blockchain-abi, i18n-engine, shared-contracts, and shared-sdk.",
        "انتشار خودکار ۱۱ قرارداد هوشمند با هش SHA-256 و هم‌ترازسازی کامل ۱,۸۱۹ کلید ترجمه در ۷ زبان رسمی متارنگ همراه با ماژول تایپ‌شده در SDK مشترک.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/shared-sdk/pull/3"
    )
    add(
        "FEAT:NEXTJS-JSONLD-SEO-GATE", "features", "FRONTEND FEATURE", "FEAT-NEXTJS-SEO-V2", "web-nextjs",
        "Canonical 32-Route Schema.org JSON-LD Registry, Multilingual Playwright Crawler & Lighthouse CI Gate",
        "راه‌اندازی رجیستری ۳۲ مسیره JSON-LD، خزشگر چندزبانه Playwright و گیت کیفیت Lighthouse در web-nextjs",
        "Provides isolated MSW mock API testing, 32-route structured data schemas, automated SEO character length validation, and WCAG axe-core accessibility verification.",
        "پیاده‌سازی محیط تست ایزوله MSW، اسکیماهای ساختاریافته سئو در ۳۲ مسیر، ممیزی خودکار کاراکترهای متا، دسترس‌پذیری axe-core و ارزیابی Lighthouse CI.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/web-nextjs/pull/227"
    )
    add(
        "FEAT:EDGE-MCP-FEDERATION", "features", "AI INFRA FEATURE", "FEAT-MCP-EDGE-V2", "ai-mcp-server",
        "Zero-Dependency Cloudflare Edge MCP Gateway (/mcp Public Citizens & /mcp/dev Engineering Plane)",
        "راه‌اندازی درگاه لبه کلودفلر MCP با دو سطح عمومی شهروندان و فدراسیون مهندسی",
        "Serves edge-cached tokenomics, spatial GIS, and 3D catalog tools publicly on /mcp while isolating AST blast-radius and contract analysis tools behind bearer auth on /mcp/dev.",
        "ارائه ابزارهای عمومی توکنومیکس، نقشه مکانی و کاتالوگ سه‌بعدی روی لبه کلودفلر و جداسازی کامل ابزارهای مهندسی گراف کد و تحلیل تسک در مسیر امن /mcp/dev.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/ai-mcp-server/pull/12"
    )
    add(
        "FEAT:SEO-GEO-16CAT-MEDIA-HUB", "features", "MEDIA & SEO FEATURE", "FEAT-MEDIA-GEO-V2.3", "metarang-media",
        "16-Category Organization Discussions Hub, llms.txt AI Crawler Index & Bidirectional Repo Back-Links",
        "راه‌اندازی هاب ۱۶ دسته‌ای دیسکاشن سازمان، شاخص هوش مصنوعی llms.txt و لینک بازگشتی مخازن",
        "Connects Organization Discussions to metarang-media with bilingual EN/FA TechArticle JSON-LD, HTML5 Microdata, sitemap-discussions.xml, and automatic issue/PR back-linking.",
        "اتصال تب دیسکاشن صفحه اصلی سازمان به مخزن رسانه همراه با استاندارد دوزبانه خزشگرهای جستجو و هوش مصنوعی و ثبت خودکار لینک بازگشتی در مخازن کد.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/metarang-media/pull/22"
    )

    # 7. STABILITY & BOTTLENECKS + BUGS
    add(
        "STAB:SUPPLY-CHAIN-ZERO-CVE", "stability-bottlenecks", "SECURITY & STABILITY", "STAB-ZERO-CVE-2026-12", "ci-actions",
        "Supply-Chain & Static Analysis Hardening Across Core SDK, OpenAPI, Go AST Indexer & Semgrep Registry",
        "پایدارسازی زنجیره تأمین و رفع گلوگاه‌های امنیتی در SDK مشترک، OpenAPI، ایندکسر Go و قوانین Semgrep",
        "Remediated 25 transitive Web3 dependencies (ws, uuid, zod, decode-uri-component), upgraded OpenAPI auth to Bearer JWT, hardened Go AST indexer to SHA-256 & 0600 permissions, and verified Semgrep registry rulesets.",
        "رفع ۲۵ آسیب‌پذیری وابستگی‌های غیرمستقیم Web3، ارتقای احراز هویت OpenAPI به Bearer JWT، ایمن‌سازی هش SHA-256 در ایندکسر Go و پایدارسازی کامل اسکنر Semgrep.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/ci-actions/pull/13"
    )
    add(
        "STAB:K6-1M-CCU-ARCHITECTURE", "stability-bottlenecks", "CAPACITY ARCHITECTURE", "EP-PERF-K6-00-PREVIEW", "task-hub",
        "Agentic Grafana k6 1,000,000 CCU Load Intelligence, Quarantined SSO Realm & 90% Zabbix Circuit Breaker",
        "معماری سامانه ایجنتی تست بار ۱ میلیون کاربر هم‌زمان (k6)، قرنطینه تونل زمان و کلید قطع ۹۰٪ Zabbix",
        "Staged post-audit architecture for continuous 80%-utilization adaptive load testing on quarantined synthetic-k6-* SSO realms with White-Box Zabbix/Grafana root-cause correlation.",
        "طراحی سامانه تست بار تطبیقی بدون زمان‌بندی ایستا روی محیط قرنطینه تونل زمان با دسترسی کامل White-Box به Zabbix/Grafana و توقف خودکار در مرز ۹۰٪ منابع.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/task-hub"
    )
    add(
        "BUGS:LEGACY-VS-TASK-ISOLATION", "bugs", "BUG GOVERNANCE", "BUG-TRIAGE-WEB-243-244", "web-nextjs",
        "Verified Bug-Isolation Protocol: Separating Pre-Existing Technical Debt (#243) from Active Task Scope (#244)",
        "پروتکل تفکیک بدهی فنی قدیمی از باگ‌های تسک جاری در ممیزی مخزن web-nextjs",
        "Establishes non-blocking tracking of pre-existing repository warnings (#243) versus task-scoped defect verification (#244) so contributors are evaluated fairly on their own diff.",
        "ایجاد رویه شفاف ثبت جداگانه هشدارهای قدیمی مخزن از خطاهای مربوط به تسک جاری جهت حفظ دقت ممیزی و عدالت در امتیازدهی متخصصان.",
        sourceUrl="https://github.com/WORLD-OF-METARANG/web-nextjs/issues/243",
        issueNumber=243
    )

    # 8. TASK DELIVERIES (Aggregate per completed task_uid from verified-completions.json + completed tasks)
    by_uid = {}
    for c in completions:
        uid = (c.get("task_uid") or "").upper()
        if not uid:
            continue
        by_uid.setdefault(uid, []).append(c)

    for uid, rows in sorted(by_uid.items()):
        first = rows[0]
        tot_xp = round(sum(float(r.get("final_score", 0)) for r in rows), 1)
        avg_q = round(sum(float(r.get("q_exec", 1.2)) for r in rows) / len(rows), 2)
        tot_base = round(sum(float(r.get("base_score", 0)) for r in rows), 1)
        repos_list = sorted({str(r.get("target_repo", "")) for r in rows if r.get("target_repo")})
        pr_links = [str(r.get("pr_url", "")) for r in rows if r.get("pr_url")]
        t_meta = next((t for t in tasks_idx if (t.get("task_uid") or "").upper() == uid), {})
        t_title_fa = t_meta.get("title") or f"تکمیل تسک مهندسی {uid}"
        primary_repo = repos_list[0] if repos_list else "task-hub"
        hub_num = t_meta.get("hub_issue_number")

        add(
            f"DELIVERY:{uid}", "task-deliveries", "TASK DELIVERY", uid, primary_repo,
            f"Verified Task Completion: {uid} across {', '.join(repos_list)} (+{tot_xp} XP)",
            f"تکمیل و ممیزی موفق تسک {uid} در {', '.join(repos_list)} (+{tot_xp} XP)",
            f"Specialist @{first.get('github')} ({first.get('citizen_id')}) delivered {len(rows)} verified Pull Request(s) across {', '.join(repos_list)} passing all 4 Zero-Override Hard Gates. Merged PRs: {', '.join(pr_links)}",
            f"متخصص @{first.get('github')} (شناسه شهروندی {first.get('citizen_id')}) تمامی الزامات تسک «{t_title_fa}» را در {len(rows)} پول‌ریکوئست با عبور کامل از گیت‌های چهارگانه تحویل داد و مجموع +{tot_xp} XP در رزومه بین‌المللی وی ثبت شد.",
            eventKind="TASK_DELIVERY",
            specialistGithub=first.get("github"),
            citizenId=first.get("citizen_id"),
            baseScore=tot_base,
            qExec=avg_q,
            finalXp=tot_xp,
            mergedAt=rows[-1].get("merged_at") or now_iso,
            createdAt=t_meta.get("created_at") or "2026-12-17T08:00:00Z",
            estimatedDays=t_meta.get("estimated_days") or 3,
            sourceUrl=pr_links[-1] if pr_links else t_meta.get("hub_issue_url", ""),
            prUrls=pr_links,
            hubIssueNumber=hub_num,
        )

    # Also ensure MR-NEXT-QA-01, 02A, 02B deliveries by @theAwmin (HM-2000007) are included even if recorded under earlier schema key
    for n_uid, n_pr, n_xp, n_en, n_fa in [
        ("MR-NEXT-QA-01", "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/221", 2337.0,
         "Phase 1 Isolated Jules Env, Vitest/MSW 100% Mock Layer & Multilingual Playwright Crawler",
         "تکمیل فاز ۱ تست فرانت‌اند: محیط ایزوله، لایه MSW و خزشگر چندزبانه Playwright در web-nextjs"),
        ("MR-NEXT-QA-02A", "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/227", 2346.5,
         "Phase 2.1 Canonical Schema.org JSON-LD Registry & 32-Route Migration in web-nextjs",
         "تکمیل فاز ۲.۱: رجیستری مرجع اسکیماهای JSON-LD و مهاجرت کامل ۳۲ مسیر در web-nextjs"),
        ("MR-NEXT-QA-02B", "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/227", 2346.5,
         "Phase 2.2 Automated SEO Character Audit, JSON-LD E2E Validator, axe-core & Lighthouse CI",
         "تکمیل فاز ۲.۲: پایپ‌لاین ممیزی خودکار کاراکترهای سئو، دسترس‌پذیری axe-core و Lighthouse CI"),
    ]:
        if n_uid not in by_uid:
            add(
                f"DELIVERY:{n_uid}", "task-deliveries", "TASK DELIVERY", n_uid, "web-nextjs",
                f"Verified Task Completion: {n_uid} — {n_en} (+{n_xp} XP)",
                f"{n_fa} (+{n_xp} XP)",
                f"Specialist @theAwmin (HM-2000007) delivered {n_uid} via {n_pr} passing automated QA, SEO, accessibility, and governance checks.",
                f"متخصص @theAwmin (شناسه شهروندی HM-2000007) تسک {n_uid} را با موفقیت در {n_pr} تکمیل و ادغام نمود و امتیاز +{n_xp} XP در کارنامه وی ثبت گردید.",
                eventKind="TASK_DELIVERY",
                specialistGithub="theAwmin",
                citizenId="HM-2000007",
                baseScore=1900,
                qExec=1.23,
                finalXp=n_xp,
                mergedAt="2026-12-17T18:00:00Z",
                createdAt="2026-12-16T12:00:00Z",
                estimatedDays=3,
                sourceUrl=n_pr,
                prUrls=[n_pr],
            )

    # 9. ACTIVE REGISTERED TASKS (Open / Ready tasks in task-hub)
    for t in tasks_idx:
        uid = (t.get("task_uid") or "").upper()
        stage = (t.get("stage") or "").lower()
        if not uid or stage in ("completed", "draft") or uid in by_uid:
            continue
        t_repo = str(t.get("target_repo") or "task-hub").split("/")[-1]
        t_title = str(t.get("title") or uid)
        hub_url = t.get("hub_issue_url") or f"https://github.com/WORLD-OF-METARANG/task-hub"
        add(
            f"TASK:{uid}", "tasks", "OPEN TASK", uid, t_repo,
            f"Registered Engineering Task {uid} ({t.get('tier', 'L3-advanced')} — Base {t.get('base_score', 900)} XP)",
            t_title,
            f"Official open-source engineering specification registered in WORLD-OF-METARANG/task-hub targeting {t_repo} (Shared: {t.get('shared_repos', 'NONE')}, Depends on: {t.get('depends_on', 'NONE')}). Contributions earn verified international resume credit.",
            f"مشخصات رسمی تسک مهندسی {uid} در مخزن مرکزی task-hub با هدف توسعه در {t_repo} و امتیاز پایه {t.get('base_score', 900)} XP ثبت شده و آماده مشارکت تخصصی طبق گراف وابستگی است.",
            baseScore=t.get("base_score", 900),
            tier=t.get("tier", "L3-advanced"),
            sourceUrl=hub_url,
            hubIssueNumber=t.get("hub_issue_number"),
        )

    # 10. TECHNOLOGIES (Core Governance & Domain Repository Clusters covering all 39 repos)
    by_domain = {}
    for r in repos:
        dom = r.get("domain_category") or "Core Platform"
        by_domain.setdefault(dom, []).append(r)

    for idx, (dom, rlist) in enumerate(sorted(by_domain.items()), 1):
        slugs = [r.get("repo_slug") or r.get("name") for r in rlist]
        lead_repo = slugs[0]
        stacks = sorted({r.get("primary_stack", "") for r in rlist if r.get("primary_stack")})
        dom_code = f"TECH-CLUSTER-0{idx}"
        add(
            f"TECH:{dom_code}", "technologies", "TECH ARCHITECTURE", dom_code, lead_repo,
            f"{dom} — Architecture & Open-Source Repository Mesh ({len(slugs)} Repositories)",
            f"معماری و شبکه مخازن متن‌باز شاخه «{dom}» ({len(slugs)} مخزن فعال)",
            f"Covers official WORLD-OF-METARANG repositories ({', '.join(slugs)}) built on {', '.join(stacks)} under ci-actions@v2 Zero-Override governance.",
            f"معرفی ساختار فنی، پشته فناوری ({'، '.join(stacks)}) و استانداردهای گیت‌های چهارگانه در مخازن رسمی این شاخه: {', '.join(slugs)}.",
            sourceUrl=f"https://github.com/WORLD-OF-METARANG/{lead_repo}"
        )

    queue_doc = {
        "schema_version": "2.3.0",
        "generated_at": now_iso,
        "cadence_cron": "*/10 * * * *",
        "total_events": len(items),
        "items": items,
    }
    (ROOT / "ledger" / "discussions-publication-queue.json").write_text(
        json.dumps(queue_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return queue_doc


if __name__ == "__main__":
    q = build_queue()
    print(f"[EVENT-QUEUE-COMPILED] {q['total_events']} canonical historical & active events staged across all categories.")
