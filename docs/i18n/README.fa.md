<div dir="rtl" lang="fa-IR">

<!-- METARANG-7LANG-HEADER-START -->
<div itemscope itemtype="https://schema.org/SoftwareSourceCode">
  <meta itemprop="name" content="WORLD-OF-METARANG / task-hub" />
  <meta itemprop="codeRepository" content="https://github.com/WORLD-OF-METARANG/task-hub" />
  <meta itemprop="programmingLanguage" content="JavaScript (Cloudflare Workers), Python 3.12, Google Apps Script, JSON Schema, GitHub Actions YAML" />
  <meta itemprop="version" content="AUDIT-v2026.12.19-R3" />
  <meta itemprop="inLanguage" content="fa-IR" />
</div>

![Audit Version](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-audit-version.svg) ![Active-Repo Readiness](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-stability.svg) ![8 Operational Flows](https://raw.githubusercontent.com/WORLD-OF-METARANG/audit-engine/main/badges/org-operational-flows.svg)

**زبان‌های رسمی (۷/۷):** [English](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/README.md) · [فارسی](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.fa.md) · [العربية](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ar.md) · [Русский](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ru.md) · [简体中文](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.zh.md) · [Türkçe](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.tr.md) · [日本語](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/docs/i18n/README.ja.md)
> **نقش معماری (`architecture-topology` · `REPO-001`):** نقطه ورود واحد، ارکستراتور حکمرانی خودکار تمامی مخازن فعال (۴۱ مخزن در `schema/repo-registry.json`)، ورکر کلودفلر حکمرانی (v2.4.0) و دفترکل منصفانه امتیاز XP و رزومه بین‌المللی برای متاورس رنگ (متارنگ).
<!-- METARANG-7LANG-HEADER-END -->
<!-- METARANG-DOC-REV: 2027-01-02T05:59:11Z | MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION -->

# متاورس رنگ (متارنگ) / `task-hub` (`REPO-001`)

مخزن **`WORLD-OF-METARANG/task-hub`** (`REPO-001` با مجوز `AGPL-3.0-only`) مرکز فرماندهی سطح `Tier-0-Constitutional`، ارکستراتور خودکار چرخه حیات تسک‌ها و **دفترکل منصفانه امتیاز XP و رزومه بین‌المللی** برای تمامی **تمامی مخازن فعال (۴۱ مخزن در `schema/repo-registry.json`)** در **متاورس رنگ (متارنگ)** است. این سامانه با ترکیب ورکر ۵-ماژوله کلودفلر (`worker/src/index.js` نسخه `v2.4.0` با `۱٬۶۱۴` خط کد + `fanout-utils.js`، `media-discussions.js`، `projects-sync.js` و `staged-publication-queue.js`)، ۱۱ اسکریپت پایتونی ارکستراسیون و بازسازی رزومه (`task_lifecycle_orchestrator.py` با `۸۰۲` خط کد و `rebuild_ledgers.py` با `۲۹۴` خط کد)، پل دوطرفه گوگل شیت (`apps-script/Code.gs`)، ۶ قالب رسمی تسک و ۵ ورک‌فلو گیت‌هاب اکشنز، ساب‌ایشوهای چندمخزنی را توزیع می‌کند، هشدار ۲۴ ساعته SLA و تله‌متری امضاشده `audit-engine` را مدیریت می‌نماید و امتیاز شفاف ۵ شاخصه KPI را در پیوند با **احراز هویت یکپارچه تونل زمان (SSO)** و **دروازه‌های چهارگانه بدون استثنای `ci-actions@v2`** محاسبه و ثبت می‌کند.

---

## ۱. نقش معماری و طبقه‌بندی حاکمیتی چهاربعدی (4D Governance Taxonomy)

تمامی شاخص‌های جدول زیر مستقیماً از کامیت پایه `e2819ebdf3709605298d7ec0b67afea93d348135` (`origin/main`) و اسنپ‌شات `code-graph/snapshots/repos/task-hub.symbols.json` راستی‌آزمایی شده‌اند.

| بُعد حاکمیتی | مقدار تأییدشده از کد منبع (Ground-Truth) | منبع شواهد |
| :--- | :--- | :--- |
| **شناسه و اسلاگ مخزن** | `REPO-001` · `WORLD-OF-METARANG/task-hub` | `audit-engine/catalog/index-40-repos.json` |
| **بُعد ۱ — شاخه علمی** | `architecture-topology` | `catalog/index-40-repos.json` |
| **بُعد ۲ — صفحه اجرا (Execution Plane)** | `AI-Governance-Specs` (`cloudflare-workers-and-declarative-ledger`) | `catalog/index-40-repos.json` |
| **بُعد ۳ — سطح بحرانیت (Criticality Tier)** | `Tier-0-Constitutional` | `catalog/index-40-repos.json` |
| **بُعد ۴ — نسخه ممیزی و امتیاز آمادگی** | `AUDIT-v2026.12.19-R3` · **`95%`** | `audit-engine` |
| **هش کامیت پایه (`main`)** | `e2819ebdf3709605298d7ec0b67afea93d348135` | `git rev-parse origin/main` |
| **مجوز و مالکیت کد** | `AGPL-3.0-only` · `@hosseinqadiri` (`HM-2000001`) | `LICENSE`, `.github/CODEOWNERS` |
| **ابعاد کدبیس و فایل‌ها** | **210** files (`0` `.pyc`) · **6621** src/wf LOC (`6942` total code LOC) | AST scan (`origin/main`) |
| **مجموعه آزمون‌های خودکار** | **5** file(s) (`321` LOC, **13** tests) | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v && npm --prefix worker test` |
| **نمادهای استخراج‌شده AST و قراردادها** | **129** symbols / services / workflows / schemas | `code-graph/snapshots/repos/task-hub.symbols.json` |
| **همتایان قفل اتمی (Atomic-Lock Peers)** | `repo-topology`, `ci-actions`, `github-bale-router`, `metarang-media`, `audit-engine` | `repo-topology/topology/edges.json` |

---

## ۲. معماری میان‌مخزنی و نمودارهای جریان اجرا

نمودارهای `mermaid` زیر وابستگی‌های واقعی زمان اجرا، قراردادهای بین‌مخزنی و مسیرهای حاکمیتی مستخرج از شاخه `origin/main` و `repo-topology/topology/edges.json` را نمایش می‌دهند.

### ۲.۱ نمودار توپولوژی میان‌مخزنی و شعاع انفجار (Flowchart)

```mermaid
flowchart LR
    subgraph Intake["Dual-Channel Governance Intake"]
        GHF["GitHub Issue Templates (6 Domains)"]
        GS["Google Sheets Bridge (apps-script/Code.gs)"]
        AUD["audit-engine Signed Telemetry"]
    end

    subgraph Hub["task-hub (Tier-0 · REPO-001)"]
        WKR["Cloudflare Governance Worker\nworker/src/index.js (v2.4.0)"]
        FAN["fanout-utils.js & projects-sync.js"]
        ORCH["scripts/task_lifecycle_orchestrator.py\n+ scripts/rebuild_ledgers.py"]
        LED["ledger/*.json & schema/scoring-matrix.json\n(S_final = S_task * gamma/N * Q_exec)"]
    end

    subgraph Mesh["Dynamic 41-Repository Downstream Mesh"]
        REPOS["39 Target Repositories\n(Mirrored Sub-Issues & Draft PRs)"]
        BALE["github-bale-router (BaleRouterRPC)"]
        MEDIA["metarang-media (Staged Discussions)"]
        PORT["README.md Live Leaderboard\n+ contributors/profiles/HM-*.md"]
    end

    GHF --> WKR
    GS -->|"X-API-Key"| WKR
    AUD -->|"/api/audit/ingest"| WKR
    WKR --> FAN --> REPOS
    WKR -->|"RPC"| BALE
    WKR --> MEDIA
    WKR --> LED
    LED --> ORCH --> PORT
```

### ۲.۲ نمودار توالی اجرایی سرتاسری (Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    participant Dev as Contributor (@handle · HM-ID)
    participant Repo as Target Repo PR (ci-actions@v2)
    participant Worker as task-hub Cloudflare Worker
    participant Ledger as ledger/verified-completions.json
    participant CI as build-science-resume.yml

    Dev->>Repo: Open PR linked to Task-UID & Citizen-ID
    Repo->>Repo: Pass governance, auto-ci, security-gate, ai-spec-gate
    Repo->>Worker: POST /api/github-webhook (pull_request.closed merged)
    Worker->>Worker: verifyGithubSignature() & parse Gemini KPI telemetry
    Worker->>Worker: Compute baseScore=(S_task*gamma)/N, Q_exec in [0.70,1.25], S_final
    Worker->>Ledger: Optimistic 409-retry commit (completions + evaluations/HM-*.md)
    Ledger->>CI: Trigger build-science-resume.yml on main push
    CI->>CI: python scripts/rebuild_ledgers.py
    CI-->>Dev: Update README.md Leaderboard markers & contributors/profiles/HM-*.md
```

---

## ۳. کالبدشکافی کدبیس و جدول کامل نمادهای استخراج‌شده

تمامی ماژول‌های عملیاتی، ورک‌فلوهای YAML، سرویس‌های Protobuf و اسکیماهای JSON روی شاخه `origin/main` (`e2819ebdf370`) در جداول زیر و فایل `code-graph/snapshots/repos/task-hub.symbols.json` ثبت شده‌اند.

| مسیر فایل | خطوط کد (LOC) | نوع | نمادها / سرویس‌ها / اسکیماهای صادرشده |
| :--- | :---: | :--- | :--- |
| `.github/workflows/build-science-resume.yml` | 65 | `workflow` | `Rebuild Templates, Science Pages & Contributor Resumes` |
| `.github/workflows/capture-3d-preview.yml` | 67 | `workflow` | `Capture 3D Architecture Preview` |
| `.github/workflows/metarang-core.yml` | 48 | `workflow` | `MetaRang Unified Governance & CI` |
| `.github/workflows/sla-watchdog.yml` | 46 | `workflow` | `Automated SLA Deadline Warning & Stalled Task Unassign Watchdog` |
| `.github/workflows/validate-task-schema.yml` | 66 | `workflow` | `Task Schema Audit & Autonomous Lifecycle Orchestrator (v2.2.0)` |
| `apps-script/Code.gs` | 332 | `apps_script` | `onOpen`, `getConfig_`, `optCol_`, `setCellIfCol_`, `publishReadyTasks`, `syncTemplateSchema`, `dispatchDueTasks`, `doPost` |
| `scripts/clean_slate_transfer_prep.py` | 281 | `python` | `process_repo`, `main` |
| `scripts/compile_historical_events_up_to_date.py` | 335 | `python` | `build_queue` |
| `scripts/generalize_approved_templates.py` | 157 | `python` | `validate_yaml_document`, `verify_child_bug_only_template`, `generalize_from_records`, `run_pipeline` |
| `scripts/generate_org_gemini_context.py` | 143 | `python` | `load_repos`, `render_gemini_md`, `generate_all`, `main` |
| `scripts/google-sheets-oneway-discussions-sync.gs` | 107 | `apps_script` | `syncDiscussionsFromGitHubOneWay`, `syncRepoReadmesMasterFromAudit` |
| `scripts/org_repo_manager.py` | 264 | `python` | `clean_desc`, `apply_metadata`, `create_task_hub`, `wait_for_repo`, `transfer_and_configure`, `main` |
| `scripts/rebuild_ledgers.py` | 294 | `python` | `load_json`, `write_md`, `resolve_tier_badge`, `rank_medal`, `build_readme_developer_component`, `main` |
| `scripts/setup_labels.sh` | 34 | `shell` | `setup_labels.sh` |
| `scripts/setup_projects_v2.py` | 419 | `python` | `gql`, `get_org_and_projects`, `get_project_fields`, `ensure_project`, `ensure_fields`, `set_field`, `add_epic`, `main` |
| `scripts/sync_templates_from_schema.py` | 137 | `python` | `yq`, `dump_yaml`, `validate_schema`, `build_yaml_dict`, `main` |
| `scripts/synthesize_deep_engineering_discussions.py` | 371 | `python` | `count_pure_prose_words`, `inspect_local_repo_evidence`, `synthesize_item_longform`, `rebuild_all_queue_items` |
| `scripts/task_lifecycle_orchestrator.py` | 802 | `python` | `gh_api`, `gh_graphql`, `get_repo_file`, `put_repo_file`, `delete_repo_file`, `parse_sections`, `find_field`, `default_directory_for_layer`, `extract_task_context`, `load_repo_profile_and_dna`, … (+10) |
| `worker/src/fanout-utils.js` | 122 | `javascript` | `normalizeRepoSlug`, `resolveFanoutTargets`, `computeSubIssueScore`, `computeProgressRatio`, `buildMirroredSubIssueBody` |
| `worker/src/index.js` | 1614 | `javascript` | `toBase64Url`, `pemToArrayBuffer`, `createAppJwt`, `getInstallationToken`, `jsonResp`, `ghFetch`, `ghGraphQL`, `verifyApiKey`, `verifyGithubSignature`, `utf8ToBase64`, … (+16) |
| `worker/src/media-discussions.js` | 385 | `javascript` | `getIsoWeek`, `loadMediaConfig`, `createDiscussion`, `updateDiscussion`, `handleExternalMediaPublish`, `handleMediaWebhookEvent`, `runMediaCronTick` |
| `worker/src/projects-sync.js` | 141 | `javascript` | `classifyRepo`, `inferStatus`, `inferPriorityAndType`, `addItemAndSetFields`, `handleProjectWebhookEvent` |
| `worker/src/staged-publication-queue.js` | 391 | `javascript` | `countPureProseWords`, `computeSlaDeliveryBadge`, `enrichWithGeminiEvidenceEngine`, `renderBilingualDiscussionPayload`, `renderBacklinkMarkdownCard`, `processNextQueuedDiscussionTick`, `buildAutoLongformBilingualProse`, `enqueueStagedMediaDiscussionItem`, `MIN_PROSE_WORDS_PER_LANG`, `METARANG_LOCKED_GLOSSARY` |

### ۳.۱ مرجع کامل نمادهای ایندکس‌شده (`129` نماد)

| نام نماد | نوع | فایل منبع و خط | امضا / جزئیات |
| :--- | :--- | :--- | :--- |
| `.github/workflows/build-science-resume.yml` | `workflow` | `.github/workflows/build-science-resume.yml:1` | `Rebuild Templates, Science Pages & Contributor Resumes` |
| `.github/workflows/capture-3d-preview.yml` | `workflow` | `.github/workflows/capture-3d-preview.yml:1` | `Capture 3D Architecture Preview` |
| `.github/workflows/metarang-core.yml` | `workflow` | `.github/workflows/metarang-core.yml:1` | `MetaRang Unified Governance & CI` |
| `.github/workflows/sla-watchdog.yml` | `workflow` | `.github/workflows/sla-watchdog.yml:1` | `Automated SLA Deadline Warning & Stalled Task Unassign Watchdog` |
| `.github/workflows/validate-task-schema.yml` | `workflow` | `.github/workflows/validate-task-schema.yml:1` | `Task Schema Audit & Autonomous Lifecycle Orchestrator (v2.2.0)` |
| `onOpen` | `function` | `apps-script/Code.gs:9` | `()` |
| `getConfig_` | `function` | `apps-script/Code.gs:18` | `()` |
| `optCol_` | `function` | `apps-script/Code.gs:28` | `(row, headers, name, fallbackValue)` |
| `setCellIfCol_` | `function` | `apps-script/Code.gs:33` | `(sheet, rowIdx1, headers, colName, val)` |
| `publishReadyTasks` | `function` | `apps-script/Code.gs:40` | `()` |
| `syncTemplateSchema` | `function` | `apps-script/Code.gs:122` | `()` |
| `dispatchDueTasks` | `function` | `apps-script/Code.gs:186` | `()` |
| `doPost` | `function` | `apps-script/Code.gs:247` | `(e)` |
| `process_repo` | `function` | `scripts/clean_slate_transfer_prep.py:97` | `(repo_cfg, labels_cfg, apply)` |
| `main` | `function` | `scripts/clean_slate_transfer_prep.py:257` | `()` |
| `build_queue` | `function` | `scripts/compile_historical_events_up_to_date.py:13` | `()` |
| `validate_yaml_document` | `function` | `scripts/generalize_approved_templates.py:24` | `(yaml_text, file_label)` |
| `verify_child_bug_only_template` | `function` | `scripts/generalize_approved_templates.py:45` | `(org_github_dir)` |
| `generalize_from_records` | `function` | `scripts/generalize_approved_templates.py:69` | `(records, schema)` |
| `run_pipeline` | `function` | `scripts/generalize_approved_templates.py:110` | `(records, org_github_dir)` |
| `load_repos` | `function` | `scripts/generate_org_gemini_context.py:17` | `()` |
| `render_gemini_md` | `function` | `scripts/generate_org_gemini_context.py:47` | `(repo)` |
| `generate_all` | `function` | `scripts/generate_org_gemini_context.py:76` | `(write_local_siblings)` |
| `main` | `function` | `scripts/generate_org_gemini_context.py:131` | `()` |
| `syncDiscussionsFromGitHubOneWay` | `function` | `scripts/google-sheets-oneway-discussions-sync.gs:7` | `()` |
| `syncRepoReadmesMasterFromAudit` | `function` | `scripts/google-sheets-oneway-discussions-sync.gs:81` | `()` |
| `clean_desc` | `function` | `scripts/org_repo_manager.py:80` | `(text, max_len)` |
| `apply_metadata` | `function` | `scripts/org_repo_manager.py:87` | `(repo_name, description, homepage, topics, owning_teams, apply)` |
| `create_task_hub` | `function` | `scripts/org_repo_manager.py:131` | `()` |
| `wait_for_repo` | `function` | `scripts/org_repo_manager.py:167` | `(repo_name, timeout_s)` |
| `transfer_and_configure` | `function` | `scripts/org_repo_manager.py:178` | `(targets, do_transfer, apply)` |
| `main` | `function` | `scripts/org_repo_manager.py:230` | `()` |
| `load_json` | `function` | `scripts/rebuild_ledgers.py:17` | `(path)` |
| `write_md` | `function` | `scripts/rebuild_ledgers.py:22` | `(path, text)` |
| `resolve_tier_badge` | `function` | `scripts/rebuild_ledgers.py:30` | `(total_xp)` |
| `rank_medal` | `function` | `scripts/rebuild_ledgers.py:40` | `(rank)` |
| `build_readme_developer_component` | `function` | `scripts/rebuild_ledgers.py:50` | `(ranked, branch_titles)` |
| `main` | `function` | `scripts/rebuild_ledgers.py:131` | `()` |
| `setup_labels.sh` | `script` | `scripts/setup_labels.sh:1` | `—` |
| `gql` | `function` | `scripts/setup_projects_v2.py:18` | `(query, variables)` |
| `get_org_and_projects` | `function` | `scripts/setup_projects_v2.py:225` | `()` |
| `get_project_fields` | `function` | `scripts/setup_projects_v2.py:239` | `(project_id)` |
| `ensure_project` | `function` | `scripts/setup_projects_v2.py:271` | `(owner_id, existing, spec)` |
| `ensure_fields` | `function` | `scripts/setup_projects_v2.py:296` | `(project_id)` |
| `set_field` | `function` | `scripts/setup_projects_v2.py:339` | `(project_id, item_id, field_id, value_dict)` |
| `add_epic` | `function` | `scripts/setup_projects_v2.py:349` | `(project_id, fields, existing_titles, epic)` |
| `main` | `function` | `scripts/setup_projects_v2.py:388` | `()` |
| `yq` | `function` | `scripts/sync_templates_from_schema.py:14` | `(val)` |
| `dump_yaml` | `function` | `scripts/sync_templates_from_schema.py:19` | `(obj, indent)` |
| `validate_schema` | `function` | `scripts/sync_templates_from_schema.py:64` | `(schema)` |
| `build_yaml_dict` | `function` | `scripts/sync_templates_from_schema.py:71` | `(tpl, schema_ver)` |
| `main` | `function` | `scripts/sync_templates_from_schema.py:101` | `()` |
| `count_pure_prose_words` | `function` | `scripts/synthesize_deep_engineering_discussions.py:20` | `(md)` |
| `inspect_local_repo_evidence` | `function` | `scripts/synthesize_deep_engineering_discussions.py:29` | `(repo_slug, uid)` |
| `synthesize_item_longform` | `function` | `scripts/synthesize_deep_engineering_discussions.py:103` | `(item, tasks_by_uid, completions_by_uid, repos_by_slug, dna_edges)` |
| `rebuild_all_queue_items` | `function` | `scripts/synthesize_deep_engineering_discussions.py:285` | `()` |
| `gh_api` | `function` | `scripts/task_lifecycle_orchestrator.py:34` | `(method, path, payload)` |
| `gh_graphql` | `function` | `scripts/task_lifecycle_orchestrator.py:54` | `(query, variables)` |
| `get_repo_file` | `function` | `scripts/task_lifecycle_orchestrator.py:61` | `(repo, path, ref)` |
| `put_repo_file` | `function` | `scripts/task_lifecycle_orchestrator.py:68` | `(repo, path, text, message, branch, sha)` |
| `delete_repo_file` | `function` | `scripts/task_lifecycle_orchestrator.py:80` | `(repo, path, message, branch, sha)` |
| `parse_sections` | `function` | `scripts/task_lifecycle_orchestrator.py:85` | `(body)` |
| `find_field` | `function` | `scripts/task_lifecycle_orchestrator.py:107` | `(sections, pattern)` |
| `default_directory_for_layer` | `function` | `scripts/task_lifecycle_orchestrator.py:115` | `(layer, stack_list, task_uid)` |
| `extract_task_context` | `function` | `scripts/task_lifecycle_orchestrator.py:149` | `(issue)` |
| `load_repo_profile_and_dna` | `function` | `scripts/task_lifecycle_orchestrator.py:220` | `(repo_name)` |
| `upsert_comment` | `function` | `scripts/task_lifecycle_orchestrator.py:232` | `(repo, issue_number, marker, body_md)` |
| `attach_dual_milestone_and_labels` | `function` | `scripts/task_lifecycle_orchestrator.py:242` | `(ctx)` |
| `run_pre_flight_audit` | `function` | `scripts/task_lifecycle_orchestrator.py:270` | `(issue)` |
| `build_module_readme` | `function` | `scripts/task_lifecycle_orchestrator.py:330` | `(ctx, repo_name, target_dir, rationale, all_repos, existing_readme)` |
| `build_dependency_matrix_md` | `function` | `scripts/task_lifecycle_orchestrator.py:365` | `(ctx, mirrored_map)` |
| `publish_to_metarang_media` | `function` | `scripts/task_lifecycle_orchestrator.py:401` | `(ctx, all_repos, resolved_dir)` |
| `provision_approved_task` | `function` | `scripts/task_lifecycle_orchestrator.py:437` | `(issue)` |
| `reprovision_or_abort_task` | `function` | `scripts/task_lifecycle_orchestrator.py:610` | `(issue, mode)` |
| `run_sla_watchdog` | `function` | `scripts/task_lifecycle_orchestrator.py:700` | `()` |
| `main` | `function` | `scripts/task_lifecycle_orchestrator.py:768` | `()` |
| `normalizeRepoSlug` | `function` | `worker/src/fanout-utils.js:6` | `(rawSlug, orgName = "WORLD-OF-METARANG")` |
| `resolveFanoutTargets` | `function` | `worker/src/fanout-utils.js:23` | `({
  targetRepo = "",
  sharedRepos = "",
  fanoutMode = "SINGLE_REPO",
  hubRepo = "task-hub",
  orgName = "WORLD-OF-METARANG",
  repoRegistry = null,
})` |
| `computeSubIssueScore` | `function` | `worker/src/fanout-utils.js:68` | `(baseScore, totalRepoUnits)` |
| `computeProgressRatio` | `function` | `worker/src/fanout-utils.js:74` | `(completedCount, totalCount)` |
| `buildMirroredSubIssueBody` | `function` | `worker/src/fanout-utils.js:80` | `({
  hubRepo = "task-hub",
  orgName = "WORLD-OF-METARANG",
  hubIssue,
  parentMeta = {},
  repoSlug,
  peerList = [],
  fanoutMode = "SPLIT_PER_REPO",
  targetDirectory = "",
})` |
| `toBase64Url` | `function` | `worker/src/index.js:93` | `(bytes)` |
| `pemToArrayBuffer` | `function` | `worker/src/index.js:99` | `(pem)` |
| `createAppJwt` | `function` | `worker/src/index.js:110` | `(env)` |
| `getInstallationToken` | `function` | `worker/src/index.js:130` | `(env)` |
| `jsonResp` | `function` | `worker/src/index.js:152` | `(data, status = 200)` |
| `ghFetch` | `function` | `worker/src/index.js:159` | `(env, path, options = {})` |
| `ghGraphQL` | `function` | `worker/src/index.js:184` | `(env, query, variables = {})` |
| `verifyApiKey` | `function` | `worker/src/index.js:200` | `(request, env)` |
| `verifyGithubSignature` | `function` | `worker/src/index.js:205` | `(request, env, rawBody)` |
| `utf8ToBase64` | `function` | `worker/src/index.js:221` | `(text)` |
| `decodeBase64Utf8` | `function` | `worker/src/index.js:231` | `(b64String)` |
| `getRepoFile` | `function` | `worker/src/index.js:241` | `(env, repo, path, branch = "main")` |
| `putRepoFile` | `function` | `worker/src/index.js:252` | `(env, repo, path, textContent, message, branch = "main", sha = undefined)` |
| `notifyBale` | `function` | `worker/src/index.js:265` | `(env, text, repoName = "task-hub", meta = {})` |
| `syncPrTemplatesFromCiActions` | `function` | `worker/src/index.js:283` | `(env)` |
| `syncCoreCallerAcrossOrg` | `function` | `worker/src/index.js:327` | `(env)` |
| `parseIssueFormFields` | `function` | `worker/src/index.js:384` | `(body)` |
| `findFormField` | `function` | `worker/src/index.js:409` | `(sections, pattern)` |
| `resolveScienceAndPlatform` | `function` | `worker/src/index.js:416` | `(targetRepo, labels, repoRegistry)` |
| `handleHubIssueSync` | `function` | `worker/src/index.js:442` | `(env, issue, action, sender)` |
| `handlePublishHubIssue` | `function` | `worker/src/index.js:681` | `(request, env)` |
| `handleSyncTemplates` | `function` | `worker/src/index.js:746` | `(request, env)` |
| `handleDispatchTask` | `function` | `worker/src/index.js:860` | `(request, env)` |
| `provisionNewOrTransferredRepo` | `function` | `worker/src/index.js:1026` | `(env, repoObj)` |
| `handleGithubWebhook` | `function` | `worker/src/index.js:1090` | `(request, env)` |
| `handleAutoApproveGreenPr` | `function` | `worker/src/index.js:1520` | `(request, env)` |
| `getIsoWeek` | `function` | `worker/src/media-discussions.js:5` | `(date)` |
| `loadMediaConfig` | `function` | `worker/src/media-discussions.js:14` | `(env, helpers)` |
| `createDiscussion` | `function` | `worker/src/media-discussions.js:30` | `(env, helpers, repositoryId, categoryId, title, body)` |
| `updateDiscussion` | `function` | `worker/src/media-discussions.js:47` | `(env, helpers, discussionId, title, body)` |
| `handleExternalMediaPublish` | `function` | `worker/src/media-discussions.js:59` | `(request, env, helpers)` |
| `handleMediaWebhookEvent` | `function` | `worker/src/media-discussions.js:101` | `(event, payload, env, helpers)` |
| `runMediaCronTick` | `function` | `worker/src/media-discussions.js:195` | `(env, helpers)` |
| `classifyRepo` | `function` | `worker/src/projects-sync.js:3` | `(repoName)` |
| `inferStatus` | `function` | `worker/src/projects-sync.js:26` | `(event, payload)` |
| `inferPriorityAndType` | `function` | `worker/src/projects-sync.js:41` | `(labels)` |
| `addItemAndSetFields` | `function` | `worker/src/projects-sync.js:58` | `(env, helpers, projCfg, contentNodeId, fieldValues)` |
| `handleProjectWebhookEvent` | `function` | `worker/src/projects-sync.js:101` | `(event, payload, env, helpers)` |
| `countPureProseWords` | `function` | `worker/src/staged-publication-queue.js:19` | `(markdownText)` |
| `computeSlaDeliveryBadge` | `function` | `worker/src/staged-publication-queue.js:29` | `(createdAtIso, mergedAtIso, slaDueIso, estimatedDays = 3)` |
| `enrichWithGeminiEvidenceEngine` | `function` | `worker/src/staged-publication-queue.js:46` | `(item, env, helpers)` |
| `renderBilingualDiscussionPayload` | `function` | `worker/src/staged-publication-queue.js:118` | `(item)` |
| `renderBacklinkMarkdownCard` | `function` | `worker/src/staged-publication-queue.js:215` | `(discussionUrl, discussionNumber, uid, targetRepo)` |
| `processNextQueuedDiscussionTick` | `function` | `worker/src/staged-publication-queue.js:224` | `(env, helpers)` |
| `buildAutoLongformBilingualProse` | `function` | `worker/src/staged-publication-queue.js:299` | `(seed)` |
| `enqueueStagedMediaDiscussionItem` | `function` | `worker/src/staged-publication-queue.js:340` | `(env, helpers, itemSeed)` |
| `MIN_PROSE_WORDS_PER_LANG` | `const` | `worker/src/staged-publication-queue.js:3` | `—` |
| `METARANG_LOCKED_GLOSSARY` | `const` | `worker/src/staged-publication-queue.js:5` | `—` |

---

## ۴. ماتریس راستی‌آزمایی قراردادها، اسکیماها و ABIها

هم‌ترازی قراردادهای میان‌مخزنی تأییدشده در مرحله `stage2-arch` (`AUDIT-v2026.12.19-R3`) شامل هش‌های SHA-256، قفل‌های اسکیما و دستورالعمل اجرایی اعتبارسنجی.

| ویژگی قرارداد / قاعده حاکمیتی | مقدار واقعی راستی‌آزمایی‌شده |
| :--- | :--- |
| `system_version` | `2.1.0` |
| `worker_version` | `2.4.0` |
| `scoring_matrix_schema` | `2.2.0` |
| `xp_base_formula` | `S_task = B_level * (1 + W_tech + W_platform + W_cross)` |
| `xp_multi_repo_gamma` | `gamma = min(2.0, 1.0 + 0.25 * (N - 1)); baseScore = round(((S_task * gamma) / N) * 10) / 10` |
| `xp_final_formula` | `S_final = round(baseScore * Q_exec * 10) / 10 where Q_exec = round((0.70 + (weighted100/100)*0.55)*100)/100 in [0.70, 1.25]` |
| `kpi_weights_sum` | `0.25 + 0.25 + 0.20 + 0.15 + 0.15 = 1.00` |
| `registry_total_repositories` | `40` |
| `registry_defect` | `schema/repo-registry.json audit-engine (REPO-040) entry has url='https://github.com/WORLD-OF-METARANG/ci-actions' and ci_profile='github-actions'` |
| `dynamic_readme_markers` | `["<!-- METARANG-DEVELOPER-RANKING:START -->", "<!-- METARANG-DEVELOPER-RANKING:END -->"]` |
| `bale_rpc_binding` | `BALE_ROUTER -> metarang-github-bale-router (BaleRouterRPC)` |

<!-- METARANG-DEVELOPER-RANKING:START -->
<div align="center">

### 🏆 تالار افتخارات، کاتالوگ تسک‌های تاریخی (`HT-*`) و رتبه‌بندی جامع تمامی مشارکت‌کنندگان ۴۱ مخزن

در زیست‌بوم متن‌باز **`WORLD-OF-METARANG`**، تراز خالص کل هر مشارکت‌کننده برابر است با `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون کف صفر).

</div>

<table align="center">
  <tr>
    <td align="center" width="290">
      <a href="https://github.com/hosseinqadiri">
        <img src="https://github.com/hosseinqadiri.png?size=120" width="96" height="96" alt="@hosseinqadiri" style="border-radius:50%;" />
      </a><br/>
      <strong>🥇 #1 — @hosseinqadiri</strong><br/>
      🆔 <code>HM-2000001</code><br/>
      <img src="https://img.shields.io/badge/Tier-L7_Sovereign_Multiverse_Architect-B91C1C?style=flat-square" alt="🔱 Sovereign Multiverse Architect / معمار حاکم متاورس" /><br/>
      <sub><strong>308,591.1 Net XP</strong> · Sup+20%: <strong>+3,405.0</strong> · AI-KPI: <strong>98.1/100</strong></sub><br/>
      <sub>✅ 190 Tasks (435 PRs) · 📜 339 HT-* (42 repos) · 🏛 All-Time 529 Tasks / 774 Deliveries</sub><br/>
      <sub>🔬 Task Governance, XP Ledger & International Resumes</sub><br/>
      <a href="../../contributors/profiles/HM-2000001.md">📘 رزومه</a> · <a href="../../contributors/evaluations/HM-2000001/">🤖 کارنامه AI</a>
    </td>
    <td align="center" width="290">
      <a href="https://github.com/abbasajorlou1371">
        <img src="https://github.com/abbasajorlou1371.png?size=120" width="96" height="96" alt="@abbasajorlou1371" style="border-radius:50%;" />
      </a><br/>
      <strong>🥈 #2 — @abbasajorlou1371</strong><br/>
      <sub>🆔 Roster Verified · Pending Claim</sub><br/>
      <img src="https://img.shields.io/badge/Tier-L7_Sovereign_Multiverse_Architect-B91C1C?style=flat-square" alt="🔱 Sovereign Multiverse Architect / معمار حاکم متاورس" /><br/>
      <sub><strong>184,115.2 Net XP</strong> · Sup+20%: <strong>+0.0</strong> · Hist-KPI: <strong>75.3/100</strong></sub><br/>
      <sub>✅ 0 Tasks (0 PRs) · 📜 562 HT-* (23 repos) · 🏛 All-Time 562 Tasks / 562 Deliveries</sub><br/>
      <sub>🔬 Distributed Systems, Microservices & Backend Engineering</sub><br/>
      <a href="../../contributors/profiles/abbasajorlou1371.md">📘 رزومه</a>
    </td>
    <td align="center" width="290">
      <a href="https://github.com/theAwmin">
        <img src="https://github.com/theAwmin.png?size=120" width="96" height="96" alt="@theAwmin" style="border-radius:50%;" />
      </a><br/>
      <strong>🥉 #3 — @theAwmin</strong><br/>
      🆔 <code>HM-2000007</code><br/>
      <img src="https://img.shields.io/badge/Tier-L6_Principal_Fellow-9333EA?style=flat-square" alt="👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم" /><br/>
      <sub><strong>115,940.3 Net XP</strong> · Sup+20%: <strong>+18,390.0</strong> · AI-KPI: <strong>97.5/100</strong></sub><br/>
      <sub>✅ 3 Tasks (3 PRs) · 📜 287 HT-* (25 repos) · 🏛 All-Time 290 Tasks / 290 Deliveries</sub><br/>
      <sub>🔬 Modern Frontend Engineering & Web Rendering</sub><br/>
      <a href="../../contributors/profiles/HM-2000007.md">📘 رزومه</a> · <a href="../../contributors/evaluations/HM-2000007/">🤖 کارنامه AI</a>
    </td>
  </tr>
  <tr>
    <td align="center" width="290">
      <a href="https://github.com/m6hdix">
        <img src="https://github.com/m6hdix.png?size=120" width="96" height="96" alt="@m6hdix" style="border-radius:50%;" />
      </a><br/>
      <strong>🎖️ #4 — @m6hdix</strong><br/>
      <sub>🆔 Roster Verified · Pending Claim</sub><br/>
      <img src="https://img.shields.io/badge/Tier-L5_Distinguished_Architect-0284C7?style=flat-square" alt="🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها" /><br/>
      <sub><strong>49,030.0 Net XP</strong> · Sup+20%: <strong>+880.0</strong> · Hist-KPI: <strong>80.9/100</strong></sub><br/>
      <sub>✅ 0 Tasks (0 PRs) · 📜 167 HT-* (2 repos) · 🏛 All-Time 167 Tasks / 167 Deliveries</sub><br/>
      <sub>🔬 Modern Frontend Engineering & Web Rendering</sub><br/>
      <a href="../../contributors/profiles/m6hdix.md">📘 رزومه</a>
    </td>
    <td align="center" width="290">
      <a href="https://github.com/parsabr80">
        <img src="https://github.com/parsabr80.png?size=120" width="96" height="96" alt="@parsabr80" style="border-radius:50%;" />
      </a><br/>
      <strong>🎖️ #5 — @parsabr80</strong><br/>
      <sub>🆔 Roster Verified · Pending Claim</sub><br/>
      <img src="https://img.shields.io/badge/Tier-L5_Distinguished_Architect-0284C7?style=flat-square" alt="🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها" /><br/>
      <sub><strong>34,493.0 Net XP</strong> · Sup+20%: <strong>+0.0</strong> · Hist-KPI: <strong>71.4/100</strong></sub><br/>
      <sub>✅ 0 Tasks (0 PRs) · 📜 69 HT-* (6 repos) · 🏛 All-Time 69 Tasks / 69 Deliveries</sub><br/>
      <sub>🔬 Modern Frontend Engineering & Web Rendering</sub><br/>
      <a href="../../contributors/profiles/parsabr80.md">📘 رزومه</a>
    </td>
    <td align="center" width="290">
      <a href="https://github.com/ParsaAbolhasani">
        <img src="https://github.com/ParsaAbolhasani.png?size=120" width="96" height="96" alt="@ParsaAbolhasani" style="border-radius:50%;" />
      </a><br/>
      <strong>🎖️ #6 — @ParsaAbolhasani</strong><br/>
      <sub>🆔 Internal Team · Pending HM</sub><br/>
      <img src="https://img.shields.io/badge/Tier-L4_Grand_Architect-FFB300?style=flat-square" alt="🏛️ Grand Architect / معمار ارشد" /><br/>
      <sub><strong>27,925.0 Net XP</strong> · Sup+20%: <strong>+0.0</strong> · Hist-KPI: <strong>80.7/100</strong></sub><br/>
      <sub>✅ 0 Tasks (0 PRs) · 📜 75 HT-* (6 repos) · 🏛 All-Time 75 Tasks / 75 Deliveries</sub><br/>
      <sub>🔬 Blockchain, Smart Contracts, Tokenomics & DAO Governance</sub><br/>
      <a href="../../contributors/profiles/ParsaAbolhasani.md">📘 رزومه</a>
    </td>
  </tr>
</table>

| رتبه | توسعه‌دهنده | وضعیت شناسه | سطح تخصصی | زنده (Live) | تاریخی (Hist) | داوری سرپرست (۲۰٪) | جرائم پاسخگویی | تراز خالص (Net XP) | تسک‌های HT-* | رزومه بین‌الملل |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **🥇 #1** | <img src="https://github.com/hosseinqadiri.png?size=40" width="24" height="24" align="absmiddle" /> [**@hosseinqadiri**](https://github.com/hosseinqadiri) | `Claimed HM-2000001` | 🔱 Sovereign Multiverse Architect / معمار حاکم متاورس | $\color{#16a34a}{\textbf{+255,986.5\ XP}}$ | $\color{#16a34a}{\textbf{+49,863.6\ XP}}$ | $\color{#16a34a}{\textbf{+3,405.0\ XP}}$ | $\color{#dc2626}{\textbf{-664.0\ XP}}$ | $\color{#16a34a}{\textbf{+308,591.1\ XP}}$ | `339` · `All-Time 529` | [📘 رزومه](../../contributors/profiles/HM-2000001.md) · [🤖 کارنامه AI](../../contributors/evaluations/HM-2000001/) |
| **🥈 #2** | <img src="https://github.com/abbasajorlou1371.png?size=40" width="24" height="24" align="absmiddle" /> [**@abbasajorlou1371**](https://github.com/abbasajorlou1371) | 🆔 Roster Verified · Pending Claim | 🔱 Sovereign Multiverse Architect / معمار حاکم متاورس | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+191,315.2\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-7,200.0\ XP}}$ | $\color{#16a34a}{\textbf{+184,115.2\ XP}}$ | `562` · `All-Time 562` | [📘 رزومه](../../contributors/profiles/abbasajorlou1371.md) |
| **🥉 #3** | <img src="https://github.com/theAwmin.png?size=40" width="24" height="24" align="absmiddle" /> [**@theAwmin**](https://github.com/theAwmin) | `Claimed HM-2000007` | 👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم | $\color{#16a34a}{\textbf{+7,030.0\ XP}}$ | $\color{#16a34a}{\textbf{+93,151.8\ XP}}$ | $\color{#16a34a}{\textbf{+18,390.0\ XP}}$ | $\color{#dc2626}{\textbf{-2,631.5\ XP}}$ | $\color{#16a34a}{\textbf{+115,940.3\ XP}}$ | `287` · `All-Time 290` | [📘 رزومه](../../contributors/profiles/HM-2000007.md) · [🤖 کارنامه AI](../../contributors/evaluations/HM-2000007/) |
| **🎖️ #4** | <img src="https://github.com/m6hdix.png?size=40" width="24" height="24" align="absmiddle" /> [**@m6hdix**](https://github.com/m6hdix) | 🆔 Roster Verified · Pending Claim | 🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+48,150.0\ XP}}$ | $\color{#16a34a}{\textbf{+880.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+49,030.0\ XP}}$ | `167` · `All-Time 167` | [📘 رزومه](../../contributors/profiles/m6hdix.md) |
| **🎖️ #5** | <img src="https://github.com/parsabr80.png?size=40" width="24" height="24" align="absmiddle" /> [**@parsabr80**](https://github.com/parsabr80) | 🆔 Roster Verified · Pending Claim | 🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+38,293.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-3,800.0\ XP}}$ | $\color{#16a34a}{\textbf{+34,493.0\ XP}}$ | `69` · `All-Time 69` | [📘 رزومه](../../contributors/profiles/parsabr80.md) |
| **🎖️ #6** | <img src="https://github.com/ParsaAbolhasani.png?size=40" width="24" height="24" align="absmiddle" /> [**@ParsaAbolhasani**](https://github.com/ParsaAbolhasani) | 🆔 Internal Team · Pending HM | 🏛️ Grand Architect / معمار ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+28,875.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-950.0\ XP}}$ | $\color{#16a34a}{\textbf{+27,925.0\ XP}}$ | `75` · `All-Time 75` | [📘 رزومه](../../contributors/profiles/ParsaAbolhasani.md) |
| **🎖️ #7** | <img src="https://github.com/ehsanmarkazi.png?size=40" width="24" height="24" align="absmiddle" /> [**@ehsanmarkazi**](https://github.com/ehsanmarkazi) | 🆔 Internal Team · Pending HM | 🏛️ Grand Architect / معمار ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+20,150.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+20,150.0\ XP}}$ | `59` · `All-Time 59` | [📘 رزومه](../../contributors/profiles/ehsanmarkazi.md) |
| **🎖️ #8** | <img src="https://github.com/warchief98.png?size=40" width="24" height="24" align="absmiddle" /> [**@warchief98**](https://github.com/warchief98) | 🆔 Internal Team · Pending HM | 🏛️ Grand Architect / معمار ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+21,247.1\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-1,150.0\ XP}}$ | $\color{#16a34a}{\textbf{+20,097.1\ XP}}$ | `37` · `All-Time 37` | [📘 رزومه](../../contributors/profiles/warchief98.md) |
| **🎖️ #9** | <img src="https://github.com/mraura-dev.png?size=40" width="24" height="24" align="absmiddle" /> [**@mraura-dev**](https://github.com/mraura-dev) | 🆔 Internal Team · Pending HM | 🏛️ Grand Architect / معمار ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+13,308.5\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-800.0\ XP}}$ | $\color{#16a34a}{\textbf{+12,508.5\ XP}}$ | `25` · `All-Time 25` | [📘 رزومه](../../contributors/profiles/mraura-dev.md) |
| **🎖️ #10** | <img src="https://github.com/HoseinNasiriShahraki.png?size=40" width="24" height="24" align="absmiddle" /> [**@HoseinNasiriShahraki**](https://github.com/HoseinNasiriShahraki) | 🆔 Internal Team · Pending HM | ⚡ Principal Engineer / مهندس راهبر | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+6,325.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#dc2626}{\textbf{-1,200.0\ XP}}$ | $\color{#16a34a}{\textbf{+5,125.0\ XP}}$ | `12` · `All-Time 12` | [📘 رزومه](../../contributors/profiles/HoseinNasiriShahraki.md) |
| **🎖️ #11** | <img src="https://github.com/loveumom.png?size=40" width="24" height="24" align="absmiddle" /> [**@loveumom**](https://github.com/loveumom) | 🆔 Open-Source Contributor | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+3,000.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+3,000.0\ XP}}$ | `11` · `All-Time 11` | [📘 رزومه](../../contributors/profiles/loveumom.md) |
| **🎖️ #12** | `git-abbas-ajorloo` | 🆔 Open-Source Contributor | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,650.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,650.0\ XP}}$ | `11` · `All-Time 11` | [📘 رزومه](../../contributors/profiles/git-abbas-ajorloo.md) |
| **🎖️ #13** | <img src="https://github.com/alizadeh1999.png?size=40" width="24" height="24" align="absmiddle" /> [**@alizadeh1999**](https://github.com/alizadeh1999) | 🆔 Roster Verified · Pending Claim | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,400.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,400.0\ XP}}$ | `2` · `All-Time 2` | [📘 رزومه](../../contributors/profiles/alizadeh1999.md) |
| **🎖️ #14** | <img src="https://github.com/DreamFaver.png?size=40" width="24" height="24" align="absmiddle" /> [**@DreamFaver**](https://github.com/DreamFaver) | 🆔 Open-Source Contributor | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,296.4\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+2,296.4\ XP}}$ | `3` · `All-Time 3` | [📘 رزومه](../../contributors/profiles/DreamFaver.md) |
| **🎖️ #15** | <img src="https://github.com/AtoosaBeigi.png?size=40" width="24" height="24" align="absmiddle" /> [**@AtoosaBeigi**](https://github.com/AtoosaBeigi) | 🆔 Open-Source Contributor | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,825.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,825.0\ XP}}$ | `6` · `All-Time 6` | [📘 رزومه](../../contributors/profiles/AtoosaBeigi.md) |
| **🎖️ #16** | <img src="https://github.com/alinasirlou2020.png?size=40" width="24" height="24" align="absmiddle" /> [**@alinasirlou2020**](https://github.com/alinasirlou2020) | 🆔 Roster Verified · Pending Claim | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,525.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,525.0\ XP}}$ | `5` · `All-Time 5` | [📘 رزومه](../../contributors/profiles/alinasirlou2020.md) |
| **🎖️ #17** | <img src="https://github.com/AmirHosseinAminiDev.png?size=40" width="24" height="24" align="absmiddle" /> [**@AmirHosseinAminiDev**](https://github.com/AmirHosseinAminiDev) | 🆔 Roster Verified · Pending Claim | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,450.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,450.0\ XP}}$ | `3` · `All-Time 3` | [📘 رزومه](../../contributors/profiles/AmirHosseinAminiDev.md) |
| **🎖️ #18** | `git-abolfalzvedeaian` | 🆔 Roster Verified · Pending Claim | 🛡️ Senior Builder / توسعه‌دهنده ارشد | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,200.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,200.0\ XP}}$ | `1` · `All-Time 1` | [📘 رزومه](../../contributors/profiles/git-abolfalzvedeaian.md) |
| **🎖️ #19** | <img src="https://github.com/parhamaminloo.png?size=40" width="24" height="24" align="absmiddle" /> [**@parhamaminloo**](https://github.com/parhamaminloo) | 🆔 Roster Verified · Pending Claim | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,100.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+1,100.0\ XP}}$ | `4` · `All-Time 4` | [📘 رزومه](../../contributors/profiles/parhamaminloo.md) |
| **🎖️ #20** | <img src="https://github.com/itosoftco.png?size=40" width="24" height="24" align="absmiddle" /> [**@itosoftco**](https://github.com/itosoftco) | 🆔 Open-Source Contributor | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+675.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+675.0\ XP}}$ | `2` · `All-Time 2` | [📘 رزومه](../../contributors/profiles/itosoftco.md) |
| **🎖️ #21** | <img src="https://github.com/MrAmirR3zaie.png?size=40" width="24" height="24" align="absmiddle" /> [**@MrAmirR3zaie**](https://github.com/MrAmirR3zaie) | 🆔 Open-Source Contributor | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+600.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+600.0\ XP}}$ | `1` · `All-Time 1` | [📘 رزومه](../../contributors/profiles/MrAmirR3zaie.md) |
| **🎖️ #22** | `git-root` | 🆔 Open-Source Contributor | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+350.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+350.0\ XP}}$ | `1` · `All-Time 1` | [📘 رزومه](../../contributors/profiles/git-root.md) |
| **🎖️ #23** | <img src="https://github.com/warchief99.png?size=40" width="24" height="24" align="absmiddle" /> [**@warchief99**](https://github.com/warchief99) | 🆔 Open-Source Contributor | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+141.3\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+141.3\ XP}}$ | `3` · `All-Time 3` | [📘 رزومه](../../contributors/profiles/warchief99.md) |
| **🎖️ #24** | <img src="https://github.com/SiyamakSaadatpour.png?size=40" width="24" height="24" align="absmiddle" /> [**@SiyamakSaadatpour**](https://github.com/SiyamakSaadatpour) | 🆔 Roster Verified · Pending Claim | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+103.6\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+103.6\ XP}}$ | `1` · `All-Time 1` | [📘 رزومه](../../contributors/profiles/SiyamakSaadatpour.md) |
| **🎖️ #25** | <img src="https://github.com/Ali0011k.png?size=40" width="24" height="24" align="absmiddle" /> [**@Ali0011k**](https://github.com/Ali0011k) | 🆔 Roster Verified · Pending Claim | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+79.5\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+79.5\ XP}}$ | `2` · `All-Time 2` | [📘 رزومه](../../contributors/profiles/Ali0011k.md) |
| **🎖️ #26** | <img src="https://github.com/ablfzlw.png?size=40" width="24" height="24" align="absmiddle" /> [**@ablfzlw**](https://github.com/ablfzlw) | 🆔 Open-Source Contributor | 🚀 Open-Source Pioneer / پیشگام متن‌باز | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+35.0\ XP}}$ | $\color{#64748b}{\textbf{0.0\ XP}}$ | $\color{#16a34a}{\textbf{+35.0\ XP}}$ | `0` · `All-Time 0` | [📘 رزومه](../../contributors/profiles/ablfzlw.md) |

> 📌 **فرمول شفاف:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · جدول کامل: [**`contributors/LEADERBOARD.md`**](../../contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**](../../ledger/contributors-xp.json) · [**`ledger/historical-tasks-catalog.json`**](../../ledger/historical-tasks-catalog.json)
<!-- METARANG-DEVELOPER-RANKING:END -->

### فرمول محاسبه امتیاز نهایی مجری (`XP` — `scoring-matrix.json` و `worker/src/index.js`)

$$\text{Base Task Score } (S_{\text{task}}) = B_{\text{level}} \times (1 + W_{\text{tech}} + W_{\text{platform}} + W_{\text{cross}})$$
$$\text{Multi-Repo Equity Factor } (\gamma) = \min\left(2.0,\ 1.0 + 0.25 \times (N - 1)\right), \quad S_{\text{per-repo}} = \operatorname{round}_{0.1}\!\left(\frac{S_{\text{task}} \times \gamma}{N}\right)$$
$$\text{Final Developer XP } (S_{\text{final}}) = S_{\text{per-repo}} \times Q_{\text{exec}} \quad \text{where } Q_{\text{exec}} = 0.70 + 0.55 \times \frac{\text{weighted}_{100}}{100} \in [0.70, 1.25]$$

- **`B_level` (`scoring-matrix.json`):** `L1-starter = 100` · `L2-standard = 250` · `L3-advanced = 500` · `L4-architect = 1000`
- **`W_tech` / `W_platform` / `W_cross`:** `tech:aligned=0`, `tech:modern=0.20`, `tech:proposal=0.35` · `ui_content=0.10`, `backend_3d=0.25`, `security_blockchain=0.40` · `single_repo=0`, `dual_repo=0.15`, `multi_repo=0.30`
- **5 Weighted KPIs (`Q_exec`):** `KPI_SECURITY_LINT` (`25%`) + `KPI_TESTS_STABILITY` (`25%`) + `KPI_REVIEW_QUALITY` (`20%`) + `KPI_SLA_TIMELINESS` (`15%`) + `KPI_DOCS_MAINTAIN` (`15%`).

### ۴.۱ نمونه کد و دستور استاندارد اعتبارسنجی و یکپارچه‌سازی

```bash
# Run Python governance & template unit tests (zero .pyc output)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

# Run Cloudflare Worker multi-repo fanout & staged media queue unit tests (8 tests)
npm --prefix worker test

# Rebuild live science pages, leaderboard, portfolios & README markers
PYTHONDONTWRITEBYTECODE=1 python3 scripts/rebuild_ledgers.py
```

---

## ۵. دستورات دقیق نصب، همگام‌سازی، ساخت و اجرای تست‌ها

پیش از ثبت کامیت یا ارسال Pull Request، دستورات زیر را به‌صورت محلی اجرا کنید. تمامی فایل‌ها باید پایان خط `LF` داشته باشند و هیچ فایل باینری `.pyc` ردیابی‌نشده باقی نماند.

```bash
# 1. Clone & enter repository
git clone https://github.com/WORLD-OF-METARANG/task-hub.git
cd task-hub

# 2. Install Cloudflare Worker dev dependencies (wrangler ^3.109.0)
npm --prefix worker ci

# 3. Verify all 5 Python unit tests + 8 Node.js Worker tests (13/13 passing)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
npm --prefix worker test

# 4. Run Worker locally or deploy (requires wrangler secrets)
npm --prefix worker run dev
# npm --prefix worker run deploy
```

---

## ۶. ماتریس متغیرهای محیطی و پیکربندی زمان اجرا

هرگز فایل‌های `.env`، کلیدهای خصوصی یا رمزهای Webhook را کامیت نکنید. تمامی اسرار اجرایی منحصراً از طریق `wrangler secret put` یا Secrets گیت‌هاب تنظیم می‌شوند.

| متغیر / اتصال (Binding) | دامنه اجرا | الزامی | کاربرد و الزام امنیتی |
| :--- | :--- | :---: | :--- |
| `GITHUB_ORG` / `HUB_REPO` / `HUB_BRANCH` | `worker/wrangler.toml` `[vars]` | Yes | Public non-secret coordinates (`WORLD-OF-METARANG`, `task-hub`, `main`). |
| `GITHUB_APP_ID` & `GITHUB_INSTALLATION_ID` | Cloudflare Worker Secrets | Yes | GitHub App RS256 JWT credentials minting short-lived installation tokens. |
| `GITHUB_PRIVATE_KEY_PEM` | Cloudflare Worker Secret | Yes | PKCS#8 PEM key for RS256 JWT signing via Web Crypto API (never commit). |
| `WORKER_API_KEY` | Cloudflare Worker Secret | Yes | Shared API key authenticating Google Sheets Apps Script and `audit-engine` `/api/audit/*` calls. |
| `GITHUB_WEBHOOK_SECRET` | Cloudflare Worker Secret | Yes (CRITICAL) | HMAC-SHA256 secret for `X-Hub-Signature-256`; MUST be set (see finding `SEC-TH-01` fail-open defect). |
| `BALE_ROUTER` (Service Binding) | `worker/wrangler.toml` `[[services]]` | Yes | Private Cloudflare RPC binding to `metarang-github-bale-router` (`BaleRouterRPC`). |
| `GOVERNANCE_APP_ID` & `GOVERNANCE_APP_PRIVATE_KEY` | GitHub Actions Secrets | Yes | Used by `sla-watchdog.yml` and `validate-task-schema.yml` via `actions/create-github-app-token`. |

---

## ۷. حاکمیت چهاردروازه‌ای بدون استثنای `ci-actions@v2` و یافته‌های فعال ممیزی

هر Pull Request مشمول چهار دروازه اجباری `WORLD-OF-METARANG/ci-actions@v2` (`governance`، `auto-ci`، `security-gate`، `ai-spec-gate`) است که امضای DCO (`git commit -s`)، کامیت استاندارد، شناسه شهروندی (`Citizen-ID`)، پین ۴۰-کاراکتری SHA اکشن‌ها، پایان خط LF، هش SHA-256 و ممنوعیت کامل دور زدن اسکنرهای امنیتی را اعمال می‌کنند.

| لایه دروازه | ورک‌فلو فراخوانی‌شده | دامنه کنترل و اعتبارسنجی |
| :--- | :--- | :--- |
| **لایه ۱ — حاکمیت (Governance)** | `reusable-pr-governance.yml@v2` | اعتبارسنجی عنوان Conventional Commit، شناسه `Citizen-ID` (`HM-*`)، امضای DCO (`Signed-off-by`)، شناسه `Task-UID` و اتصال به ساب‌ایشو در `task-hub`. |
| **لایه ۲ — آزمون خودکار (Auto-CI)** | `reusable-auto-ci.yml@v2` | تشخیص خودکار پشته (Python / Node.js / Go / Solidity / JSON / YAML)، اجرای آزمون‌های واحد و بررسی صحت ساختار JSON/Schema. |
| **لایه ۳ — دروازه امنیت (Security Gate)** | `reusable-security-gate.yml@v2` | اسکن اسرار با Gitleaks، تحلیل ایستای Semgrep SAST (الزام SHA-256 و صفر استثنای درون‌خطی)، اسکن وابستگی Trivy و تیم قرمز هوشمند (AI Redteam). |
| **لایه ۴ — دروازه سخت مشخصات AI** | `reusable-ai-spec-gate.yml@v2` | ممیزی انطباق معماری توسط Gemini بر اساس معیارهای پذیرش ساب‌ایشو با صف‌بندی ترتیبی (`needs: [governance, security-gate]`). |

### ۷.۱ یافته‌های تأییدشده امنیت، انحراف قرارداد و CI (`AUDIT-v2026.12.19-R3`)

| شناسه یافته | شدت | موقعیت دقیق در کد | مشاهده کالبدشکافی |
| :--- | :---: | :--- | :--- |
| **SEC-TH-01** | **CRITICAL** | `worker/src/index.js:205-206` | `verifyGithubSignature()` fails open (`if (!env.GITHUB_WEBHOOK_SECRET) return true;`), allowing any unauthenticated HTTP caller to forge `pull_request.closed` webhooks, mint arbitrary XP in `ledger/verified-completions.json`, and trigger privileged GitHub App writes if the secret is ever unset. |
| **SEC-TH-02** | **HIGH** | `worker/src/index.js:200-219, 1520-1545` | `verifyApiKey()`, `verifyGithubSignature()`, and unwired `handleAutoApproveGreenPr()` compare secrets (`WORKER_API_KEY`, `X-Hub-Signature-256`) with non-constant-time `===`/`!==` operators instead of `crypto.subtle.timingSafeEqual`, introducing timing side-channels alongside dead privileged code (`handleAutoApproveGreenPr`). |
| **SEC-TH-03** | **HIGH** | `.github/workflows/metarang-core.yml:1-48` | Tier-0 `task-hub` completely omits the `security-gate` job (`reusable-security-gate.yml@v2`), disabling Gitleaks secret scanning, Semgrep SAST, Trivy, and AI Redteam on Pull Requests; `ai-spec-gate` also lacks `security-gate` in `needs:`. |
| **SEC-TH-04** | **MEDIUM** | `schema/repo-registry.json & worker/src/index.js:1259` | `schema/repo-registry.json` lists `audit-engine` (`REPO-040`) with stale `url: https://github.com/WORLD-OF-METARANG/ci-actions` and `ci_profile: github-actions`; `worker/src/index.js:1259` excludes `'all-39-repos'` but NOT `'all-40-repos'` from `repoSet`, skewing multi-repo XP division on 40-repo epics. |
| **SEC-TH-05** | **MEDIUM** | `metarang.dna.json, worker/wrangler.toml:10-12 & .github/workflows/{build-science-resume,sla-watchdog}.yml` | `metarang.dna.json` reports `has_agents_md: false`, `atomic_lock_peers: []`, and `mandatory_verification_commands: []`; `wrangler.toml` comments state 30-minute heartbeat while cron is `*/10 * * * *`; automated workflow commits omit `-s` DCO sign-off. |

---

## ۸. گردش‌کار ایشومحور `task-hub`، تخصیص XP و پنج خزانه حاکمیتی

کامیت مستقیم روی شاخه `main` ممنوع است. هر تغییر مهندسی از یک تسک مصوب در `WORLD-OF-METARANG/task-hub` آغاز می‌شود، پیش از Push شاخه به ساب‌ایشوی مخزن متصل می‌گردد و پس از مرج، امتیاز XP آن در **دفترکل منصفانه امتیاز XP و رزومه بین‌المللی** ثبت می‌شود.

۱. پیش از Push هر شاخه جدید، ساب‌ایشوی مخزن را ایجاد یا تأیید کرده، به مجری تخصیص دهید و از طریق GitHub Sub-Issues API به اپیک والد در `WORLD-OF-METARANG/task-hub` متصل کنید.
۲. تغییرات را روی شاخه استاندارد (`feat/...` یا `fix/...`) پیاده‌سازی کنید، تست‌های محلی را بدون تولید `.pyc` اجرا نمایید و پایان خط LF را بررسی کنید.
۳. تمامی کامیت‌ها را با `git commit -s` (امضای DCO) و قالب Conventional Commits شامل `(TASK-UID)` ثبت کرده و در متن PR فیلدهای `Task-UID`، `Citizen-ID` و `Closes WORLD-OF-METARANG/task-hub#<issue>` را درج نمایید.
۴. پس از پاس کامل هر ۴ دروازه `ci-actions@v2` (صفر خطا و صفر در انتظار)، امتیاز نهایی (`S_final = S_task × Q_exec`) به‌صورت خودکار در **دفترکل منصفانه امتیاز XP و رزومه بین‌المللی** تسویه می‌شود.

### ۸.۱ نقشه راه اولویت‌بندی‌شده تکامل مهندسی در `task-hub`

| اولویت | شناسه تسک پیشنهادی | اپیک والد | شرح تحویل‌دادنی و معیار پذیرش | اثر سازمانی |
| :---: | :--- | :--- | :--- | :--- |
| **P0** | `MR-TH-01-FAILCLOSED-WEBHOOK` | `MR-INFRA-04-WORKER` | Fail-closed `verifyGithubSignature()` when `GITHUB_WEBHOOK_SECRET` is empty, switch all secret/HMAC checks to constant-time `crypto.subtle.timingSafeEqual`, and remove or formally gate dead `handleAutoApproveGreenPr()`. | Eliminates critical XP-forgery and unauthenticated webhook takeover vector. |
| **P0** | `MR-TH-02-RESTORE-SEC-GATE` | `MR-INFRA-03-CI` | Add `security-gate` (`reusable-security-gate.yml@v2`) to `.github/workflows/metarang-core.yml` with `ai-spec-gate.needs: [governance, security-gate]` and add `-s` DCO sign-off to automated bot commits. | Restores full 4-gate Zero-Override DevSecOps protection on Tier-0 hub. |
| **P1** | `MR-TH-03-REGISTRY-40-SYNC` | `MR-AUDIT-05-RESUME-CI-FIX` | Correct `audit-engine` URL (`https://github.com/WORLD-OF-METARANG/audit-engine`) and `ci_profile: python` in `schema/repo-registry.json`, and exclude `'all-40-repos'` in `worker/src/index.js:1259`. | Ensures 40/40 repository metadata parity and accurate multi-repo XP math. |
| **P1** | `MR-TH-04-XP-GAMMA-TEST-SUITE` | `MR-INFRA-04-WORKER` | Add deterministic unit tests for `verifyGithubSignature`, `Q_exec` bounds `[0.70, 1.25]`, `multiRepoGamma` ceiling `2.0`, and `task_lifecycle_orchestrator.py` state transitions. | Raises confidence on XP accounting and autonomous issue orchestration. |
| **P2** | `MR-TH-05-DO-LEDGER-SERIALIZER` | `MR-INFRA-04-WORKER` | Introduce a Cloudflare Durable Object write queue for `ledger/*.json` commits and refresh `metarang.dna.json` (`has_agents_md: true`, peers, verify commands). | Eliminates GitHub 409 SHA conflicts under concurrent contributor merges. |

### ۸.۲ بایگانی همگام‌سازی‌شده پنج خزانه حاکمیتی

| خزانه حاکمیتی | مخزن و شاخه فعال | مسیر فایل بایگانی‌شده |
| :--- | :--- | :--- |
| **Vault 1 — `audit-engine`** | `feat/forensic-catalog-stages` (`PR #10`) | `catalog/architecture-topology/task-hub/FORENSIC_DOSSIER.md` & `technical-analysis.json` |
| **Vault 2 — `code-graph`** | `feat/mr-readme-00-intel-mesh` (`PR #8`) | `snapshots/repos/task-hub.symbols.json` |
| **Vault 3 — `repo-topology`** | `feat/mr-readme-00-intel-mesh` (`PR #7`) | `topology/agents-guides/task-hub.GEMINI.md` |
| **Vault 4 — `executive-specs`** | `feat/mr-readme-00-intel-mesh` (`PR #4`) | `architecture/dossiers/architecture-topology/task-hub-charter.md` |
| **Vault 5 — `metarang-media`** | `feat/mr-readme-00-intel-mesh` (`PR #109`) | `geo-dossiers/task-hub.md` |

---

<!-- METARANG-GOV-GRAPH:START -->
## گراف زندهٔ حاکمیت، توپولوژی میان‌مخزنی و گوگل‌شیت مرکزی

![GOV-STAGE-11](https://img.shields.io/badge/Governance-PR_%E2%86%92_main_(ci--actions%40v2)-10b981)

- **نقش رسمی و لایهٔ معماری:** `task-hub` · `core` / `governance-task-ledger` (`ci_profile: governance-hub`) — Single-point-of-entry governance ledger, meritocracy XP, RCA & master sheet hub | مرکز واحد مدیریت تسک، دفترکل شایسته‌سالاری، RCA و گوگل‌شیت متارنگ
- **مسیر تحویل GOV-STAGE-11:** مسیر استاندارد `PR -> main` با گیت‌های حاکمیتی (`dokploy_stage_enabled: false`)
- **مخزن‌های صفحهٔ کنترل حاکمیت:** [`.github`](https://github.com/WORLD-OF-METARANG/.github) · [`task-hub`](https://github.com/WORLD-OF-METARANG/task-hub) · [`ci-actions`](https://github.com/WORLD-OF-METARANG/ci-actions) · [`executive-specs`](https://github.com/WORLD-OF-METARANG/executive-specs) · [`repo-topology`](https://github.com/WORLD-OF-METARANG/repo-topology) · [`code-graph`](https://github.com/WORLD-OF-METARANG/code-graph) · [`audit-engine`](https://github.com/WORLD-OF-METARANG/audit-engine) · [`ai-mcp-server`](https://github.com/WORLD-OF-METARANG/ai-mcp-server) · [`github-bale-router`](https://github.com/WORLD-OF-METARANG/github-bale-router) · [`core-algorithms`](https://github.com/WORLD-OF-METARANG/core-algorithms) · [قانون اساسی زنده `v2.3.0`](https://github.com/WORLD-OF-METARANG/executive-specs/blob/main/constitution/governance-constitution.json)
- **تأمین‌کنندگان بالادستی:** [`ci-actions`](https://github.com/WORLD-OF-METARANG/ci-actions) · [`code-graph`](https://github.com/WORLD-OF-METARANG/code-graph) · [`repo-topology`](https://github.com/WORLD-OF-METARANG/repo-topology) · [`ui-ux`](https://github.com/WORLD-OF-METARANG/ui-ux)
- **مصرف‌کنندگان پایین‌دستی (همتایان `LOCKSTEP`):** [`.github`](https://github.com/WORLD-OF-METARANG/.github) · [`ai-mcp-server`](https://github.com/WORLD-OF-METARANG/ai-mcp-server) · [`ci-actions`](https://github.com/WORLD-OF-METARANG/ci-actions) · [`code-graph`](https://github.com/WORLD-OF-METARANG/code-graph) · [`core-algorithms`](https://github.com/WORLD-OF-METARANG/core-algorithms) · [`executive-specs`](https://github.com/WORLD-OF-METARANG/executive-specs) · [`multiverse-foundation`](https://github.com/WORLD-OF-METARANG/multiverse-foundation)
- **الگوریتم‌های ثبت‌شدهٔ هسته (`GOV-ALGO-10`):** [`ALG-DAO-04`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/worker/src/arbitration-council.js#L506-L604) (resolveTh04PriorityLease) · [`ALG-DAO-05`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/worker/src/cross-repo-consumer-arbiter.js#L1-L80) (evaluateConsumerContractArbiters) · [`ALG-XP-01`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/scripts/rebuild_ledgers.py#L79-L101) (filter_verified_appeals_for_owner) · [`ALG-XP-02`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/worker/src/self-remediation.js#L52-L75) (didCiCheckRunsPass) · [`ALG-XP-03`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/worker/src/accountability-appeals.js#L33-L48) (isAccountabilityAppealIssue) · [`ALG-XP-04`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/scripts/mfl_parallel_engine.py#L109-L116) (repeat_multiplier) · [`ALG-MFL-05`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/scripts/mfl_parallel_engine.py#L86-L106) (classify_tech_cluster) · [`ALG-MFL-06`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/scripts/mfl_bottleneck_slicer.py#L47-L92) (score_repo_bottleneck) · [`ALG-SEC-06`](https://github.com/WORLD-OF-METARANG/task-hub/blob/main/worker/src/index.js#L1-L80) (createSafeKv) · [رجیستری مرکزی](https://github.com/WORLD-OF-METARANG/core-algorithms/blob/main/catalog/algorithms-registry.json)
- **گوگل‌شیت مرکزی ۱۰ تبه (لینک‌های مستقیم عمومی با سطح Commenter):** [1. `Discussions_Queue`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1003#gid=1003) · [2. `Repo_Registry`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=0#gid=0) · [3. `Issues_Queue`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1002#gid=1002) · [4. `Dashboard_Summary`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1001#gid=1001) · [5. `Repo_Readmes_Master`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=656180027#gid=656180027) · [6. `Org_Audit_Snapshots`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1005#gid=1005) · [7. `Contributors_Master`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=483767247#gid=483767247) · [8. `Forensic_Bugs_Tracker`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=491700838#gid=491700838) · [9. `Historical_Tasks_Catalog`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=25717900#gid=25717900) · [10. `Core_Algorithms_Registry`](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1804485187#gid=1804485187)
<!-- METARANG-GOV-GRAPH:END -->

</div>
