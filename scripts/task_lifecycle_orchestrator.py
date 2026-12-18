#!/usr/bin/env python3
"""
WORLD-OF-METARANG Task Lifecycle Orchestrator (v2.2.0)
Handles:
  1) Deep Pre-Flight Architectural Audit (DNA + Stack + Non-Breaking vs DAO RFC/ADR + Target Directory Rationale + Dual Milestone)
  2) Two-Stage Provisioning on `status:approved`:
     - Creates `task/<TASK-UID>` branch in target + shared repositories
     - Creates or non-destructively updates target directory `README.md`
     - Writes `.metarang/tasks/<TASK-UID>.json` manifest for error-proof reconciliation
     - Opens Stage-Checkpointed Draft PRs
     - Mirrors transparent child issues into shared repos with live Dependency Matrix
     - Publishes bilingual announcement to `WORLD-OF-METARANG/metarang-media` Discussions
  3) Error-Proof Directory Relocation (`task:reprovision`) via Git Tree Move & Cleanup (`task:abort`)
  4) Automated 30-min / scheduled SLA Warning (`sla:warning`) & Auto-Unassign Watchdog
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ORG = os.environ.get("GITHUB_ORG", "WORLD-OF-METARANG")
HUB_REPO = os.environ.get("HUB_REPO", "task-hub")
MEDIA_REPO = "metarang-media"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()


def gh_api(method, path, payload=None):
    url = path if path.startswith("https://") else f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "WORLD-OF-METARANG-Task-Orchestrator/2.2.0")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {path} -> HTTP {e.code}: {err_body[:350]}")


def gh_graphql(query, variables=None):
    res = gh_api("POST", "/graphql", {"query": query, "variables": variables or {}})
    if "errors" in res:
        raise RuntimeError(f"GraphQL Error: {json.dumps(res['errors'])}")
    return res.get("data", {})


def get_repo_file(repo, path, ref="main"):
    enc_path = "/".join(urllib.parse.quote(p, safe="") for p in path.strip("/").split("/"))
    data = gh_api("GET", f"/repos/{ORG}/{repo}/contents/{enc_path}?ref={urllib.parse.quote(ref, safe='')}")
    raw = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    return {"sha": data["sha"], "text": raw}


def put_repo_file(repo, path, text, message, branch, sha=None):
    enc_path = "/".join(urllib.parse.quote(p, safe="") for p in path.strip("/").split("/"))
    body = {
        "message": message,
        "content": base64.b64encode(text.encode("utf-8")).decode("ascii"),
        "branch": branch,
    }
    if sha:
        body["sha"] = sha
    return gh_api("PUT", f"/repos/{ORG}/{repo}/contents/{enc_path}", body)


def delete_repo_file(repo, path, message, branch, sha):
    enc_path = "/".join(urllib.parse.quote(p, safe="") for p in path.strip("/").split("/"))
    return gh_api("DELETE", f"/repos/{ORG}/{repo}/contents/{enc_path}", {"message": message, "branch": branch, "sha": sha})


def parse_sections(body):
    sections = {}
    cur = None
    buf = []
    for ln in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.+)$", ln)
        if m:
            if cur is not None:
                val = "\n".join(buf).strip()
                if val and val != "_No response_":
                    sections[cur] = val
            cur = m.group(1).strip()
            buf = []
        elif cur is not None:
            buf.append(ln)
    if cur is not None:
        val = "\n".join(buf).strip()
        if val and val != "_No response_":
            sections[cur] = val
    return sections


def find_field(sections, pattern):
    rx = re.compile(pattern, re.IGNORECASE)
    for k, v in sections.items():
        if rx.search(k):
            return v.strip()
    return ""


def default_directory_for_layer(layer, stack_list, task_uid):
    slug = task_uid.lower().replace("_", "-")
    joined = " ".join(stack_list).lower()
    if "next.js" in joined or "react" in joined or layer == "frontend":
        return (
            f"src/features/{slug}",
            "ایزوله‌سازی ماژول رابط کاربری در معماری Feature-Sliced فرانت‌اند و اتصال تمیز به `@world-of-metarang/shared-sdk` بدون آلودگی کامپوننت‌های سراسری.",
        )
    if "go" in joined or "grpc" in joined:
        return (
            f"internal/{slug}",
            "رعایت استاندارد کپسوله‌سازی Go (`internal/`) جهت تفکیک منطق دامنه و اتصال تایپ‌شده به قراردادهای Protobuf مخزن `shared-contracts`.",
        )
    if "laravel" in joined or "php" in joined:
        return (
            f"app/Modules/{task_uid.replace('-', '')}",
            "ساختاربندی ماژولار سرویس در لاراول ۱۳ جهت جداسازی کنترلر، سرویس و تست‌های دامنه.",
        )
    if "solidity" in joined or "foundry" in joined or layer == "blockchain":
        return (
            f"contracts/extensions/{slug}",
            "تفکیک ماژول قرارداد هوشمند برای ممیزی Slither، تست‌های Foundry و انتشار ABI استاندارد به `shared-contracts`.",
        )
    if "unity" in joined or layer == "3d-unity":
        return (
            f"Assets/_MetaRang/Features/{task_uid}",
            "تفکیک اسمبلی و پریفب‌های Unity 6 جهت کنترل بودجه حافظه WebGL/Quest 3 و جلوگیری از وابستگی حلقوی.",
        )
    return (
        f".metarang/tasks/{task_uid}",
        "ثبت شناسنامه معماری و مستندات اجرایی تسک در فضای استاندارد متارنگ بدون تداخل با درخت کدهای موجود مخزن.",
    )


def extract_task_context(issue):
    title = issue.get("title") or ""
    body = issue.get("body") or ""
    labels = [lbl["name"] if isinstance(lbl, dict) else str(lbl) for lbl in issue.get("labels", [])]
    sections = parse_sections(body)

    meta = {}
    m_meta = re.search(r"<!--\s*METARANG-HUB-META\s*(\{[\s\S]*?\})\s*-->", body)
    if m_meta:
        try:
            meta = json.loads(m_meta.group(1))
        except Exception:
            meta = {}

    uid = (meta.get("task_uid") or "").strip().upper()
    if not uid:
        raw_uid = find_field(sections, r"task\s*uid|epic\s*uid|شناسه یکتای")
        m_u = re.search(r"[A-Z0-9][A-Z0-9-]{2,31}", raw_uid, re.I)
        if m_u:
            uid = m_u.group(0).upper()
    if not uid:
        m_t = re.search(r"\[([A-Z0-9][A-Z0-9-]{2,31})\]", title, re.I)
        if m_t:
            uid = m_t.group(1).upper()

    target_repo = (meta.get("target_repo") or "").strip()
    if not target_repo:
        raw_r = find_field(sections, r"target_repo|target repo|مخزن مقصد|مخزن هدف")
        if raw_r:
            target_repo = raw_r.split()[0].strip("`,")
    if not target_repo:
        for lb in labels:
            if lb.startswith("target:"):
                target_repo = lb.split(":", 1)[1]
                break
    if not target_repo:
        target_repo = HUB_REPO

    raw_shared = meta.get("shared_repos") or find_field(sections, r"shared_repos|مخازن مشترک")
    shared_repos = []
    for tok in re.split(r"[,;\s]+", str(raw_shared or "")):
        clean = tok.strip("` ")
        if clean and clean != target_repo and re.match(r"^[a-z0-9._-]+$", clean, re.I):
            if clean not in shared_repos:
                shared_repos.append(clean)

    raw_dir = (meta.get("target_directory") or find_field(sections, r"target_directory|آدرس دایرکتوری هدف")).strip("` ")
    raw_days = str(meta.get("estimated_days") or find_field(sections, r"estimated_days|بازه زمانی اجرای تسک") or "5")
    days_nums = [int(x) for x in re.findall(r"\d+", raw_days)]
    max_days = max(days_nums) if days_nums else 5

    mandatory_spec = find_field(sections, r"mandatory_spec|الزامات قطعی") or body[:800]
    depends_raw = meta.get("depends_on") or find_field(sections, r"depends_on|وابستگی")
    depends_on = [d.strip("` ") for d in re.split(r"[,;\s]+", str(depends_raw or "")) if d.strip("` ")]

    return {
        "task_uid": uid,
        "title": title,
        "body": body,
        "labels": labels,
        "target_repo": target_repo,
        "shared_repos": shared_repos,
        "requested_dir": raw_dir.strip("/"),
        "max_days": max_days,
        "mandatory_spec": mandatory_spec,
        "depends_on": depends_on,
        "issue_number": issue["number"],
        "issue_url": issue["html_url"],
    }


def load_repo_profile_and_dna(repo_name):
    reg = json.load(open("schema/repo-registry.json", encoding="utf-8"))
    repo_info = next((r for r in reg.get("repositories", []) if r["name"] == repo_name), None)
    dna = {}
    try:
        dna_file = get_repo_file("repo-topology", f"topology/dna/{repo_name}.dna.json", "main")
        dna = json.loads(dna_file["text"])
    except Exception:
        pass
    return repo_info or {}, dna


def upsert_comment(repo, issue_number, marker, body_md):
    comments = gh_api("GET", f"/repos/{ORG}/{repo}/issues/{issue_number}/comments?per_page=50")
    existing = next((c for c in comments if marker in (c.get("body") or "")), None)
    full_body = f"{marker}\n{body_md}"
    if existing:
        gh_api("PATCH", f"/repos/{ORG}/{repo}/issues/comments/{existing['id']}", {"body": full_body})
    else:
        gh_api("POST", f"/repos/{ORG}/{repo}/issues/{issue_number}/comments", {"body": full_body})


def attach_dual_milestone_and_labels(ctx):
    add_labels = []
    if len(ctx["shared_repos"]) == 1:
        add_labels.append("cross:dual-repo")
    elif len(ctx["shared_repos"]) >= 2:
        add_labels.append("cross:multi-repo")

    fundamental_kw = re.search(r"(breaking|major upgrade|migrate database|consensus|tokenomics|fork|schema v3)", ctx["body"], re.I)
    if fundamental_kw or "tech:proposal" in ctx["labels"]:
        add_labels.append("rfc:dao-governance")

    if add_labels:
        gh_api("POST", f"/repos/{ORG}/{HUB_REPO}/issues/{ctx['issue_number']}/labels", {"labels": add_labels})

    # Attach to matching Epic milestone if exists, else active Seasonal milestone
    milestones = gh_api("GET", f"/repos/{ORG}/{HUB_REPO}/milestones?state=open&per_page=30")
    epic_prefix = ctx["task_uid"].split("-")[0] + "-" + ctx["task_uid"].split("-")[1] if "-" in ctx["task_uid"] else ""
    chosen_ms = None
    for m in milestones:
        if epic_prefix and epic_prefix in (m.get("title") or ""):
            chosen_ms = m["number"]
            break
    if not chosen_ms and milestones:
        chosen_ms = milestones[0]["number"]
    if chosen_ms:
        gh_api("PATCH", f"/repos/{ORG}/{HUB_REPO}/issues/{ctx['issue_number']}", {"milestone": chosen_ms})


def run_pre_flight_audit(issue):
    ctx = extract_task_context(issue)
    if not ctx["task_uid"]:
        return

    attach_dual_milestone_and_labels(ctx)
    repo_info, dna = load_repo_profile_and_dna(ctx["target_repo"])
    stack_list = repo_info.get("detected_stack") or []
    layer = repo_info.get("layer") or "backend"

    auto_dir, auto_rationale = default_directory_for_layer(layer, stack_list, ctx["task_uid"])
    resolved_dir = ctx["requested_dir"] or auto_dir
    rationale = auto_rationale if not ctx["requested_dir"] else (
        f"مسیر سفارشی تعیین‌شده در فرم تسک منطبق با لایه `{layer}` مخزن `{ctx['target_repo']}` جهت استقرار ماژول و مستندات `README.md`."
    )

    peers = (dna.get("pre_merge_refactor_guards") or {}).get("atomic_lock_peers") or []
    all_repos = [ctx["target_repo"]] + ctx["shared_repos"]
    needs_split_warn = ""
    if ctx["max_days"] > 10:
        needs_split_warn = (
            "\n> ⚠️ **هشدار قانون خرد کردن تسک‌ها (`> 10 Days`):** بازه زمانی این تسک بیش از ۱۰ روز برآورد شده است. "
            "لطفاً پیش از الصاق برچسب `status:approved` آن را به زیرتسک‌های حداکثر ۱۰ روزه خرد کنید.\n"
        )

    is_fundamental = "rfc:dao-governance" in ctx["labels"] or "tech:proposal" in ctx["labels"]
    dao_block = (
        f"- 🏛️ **پیشنهاد ارتقای بنیادین (DAO / ADR Link):** این تسک حاوی تغییرات ساختاری/پیشنهاد فناوری جدید است؛ پیش‌نویس RFC باید در "
        f"[`WORLD-OF-METARANG/dao-governance`](https://github.com/{ORG}/dao-governance) و سند اجرایی در "
        f"[`WORLD-OF-METARANG/executive-specs`](https://github.com/{ORG}/executive-specs) ثبت و لینک شود (`rfc:dao-governance`)."
        if is_fundamental
        else "- ✅ **سازگاری فناوری (Non-Breaking Tech Upgrade):** پیشنهاد می‌شود در مرز همین تسک از قراردادهای تایپ‌شده `shared-contracts` و در لایه کلاینت از `@world-of-metarang/shared-sdk` (`viem + wagmi v2`) بدون تغییر شکننده استفاده شود."
    )

    report_md = f"""### 🧠 گزارش ممیزی عمیق معماری، زیرساخت و مسیر دایرکتوری — AI Task Architect (`v2.2.0`)
{needs_split_warn}
| شاخص ممیزی | مقدار استخراج‌شده و تصمیم معماری |
| :--- | :--- |
| **شناسه یکتای تسک (`Task-UID`)** | `{ctx['task_uid']}` |
| **مخازن درگیر (`Single / Shared`)** | {', '.join(f'`{r}`' for r in all_repos)} ({'مشترک چندمخزنی' if ctx['shared_repos'] else 'تک‌مخزنی'}) |
| **پشته فناوری فعلی مخزن هدف** | `{', '.join(stack_list[:6]) if stack_list else layer}` |
| **بازه اجرای استاندارد (`SLA`)** | حداکثر `{min(ctx['max_days'], 10)}` روز کاری (مشمول هشدار ۲۴ ساعته `sla:warning` و آزادسازی خودکار در صورت توقف) |
| **آدرس پیشنهادی دایرکتوری تسک** | `{resolved_dir}/` (همراه با ساخت/به‌روزرسانی خودکار `{resolved_dir}/README.md`) |
| **علت معماری ایجاد این دایرکتوری** | {rationale} |
| **مخازن هم‌بسته در گراف (`DNA Peers`)** | {', '.join(f'`{p}`' for p in peers) if peers else 'بدون قفل شکننده بیرونی'} |

#### 🛠️ پیشنهادات دقیق زیرساخت و بروزرسانی تکنولوژی
- **زیرساخت و امنیت (`ci-actions@v2`):** استفاده از کش لبه کلودفلر / ارتباطات تایپ‌شده، پرهیز از هرگونه کلید هاردکدشده، پین کردن SHA چهل‌کاراکتری اکشن‌ها و پوشش کامل تست‌های واحد پیش از خروج از حالت Draft.
- **تحلیل شعاع اثر (`code-graph`):** پیش از مرج نهایی، شعاع اثر تغییرات از طریق ابزار `dev_get_blast_radius` در درگاه `/mcp/dev` بررسی گردد.
{dao_block}

---
> 🚦 **دروازه تأیید دو مرحله‌ای (`Two-Stage Approval Gate`):**
> - پس از بررسی آدرس دایرکتوری و پیشنهادات بالا توسط معمار/مدیر، با الصاق برچسب **`status:approved`** شاخه `task/{ctx['task_uid']}`، دایرکتوری `{resolved_dir}/`، فایل `README.md`، مانیفست `.metarang/tasks/{ctx['task_uid']}.json`، پیش‌نویس PR و ایشوهای شفاف مخازن مشترک به‌صورت خودکار ساخته می‌شوند.
> - در صورت نیاز به اصلاح مسیر پس از ساخت، کافی است فیلد آدرس دایرکتوری را ویرایش کرده و برچسب **`task:reprovision`** بزنید تا انتقال بدون ریزش انجام شود.
"""
    upsert_comment(HUB_REPO, ctx["issue_number"], "<!-- METARANG-AI-PREFLIGHT-AUDIT -->", report_md)
    print(f"[PREFLIGHT] Posted deep architectural audit on task-hub#{ctx['issue_number']} ({ctx['task_uid']}).")


def build_module_readme(ctx, repo_name, target_dir, rationale, all_repos, existing_readme=""):
    section_marker_start = f"<!-- METARANG-TASK:{ctx['task_uid']}:START -->"
    section_marker_end = f"<!-- METARANG-TASK:{ctx['task_uid']}:END -->"

    task_block = f"""{section_marker_start}
## 📦 مشخصات معماری و اجرایی تسک `{ctx['task_uid']}` | Task Module Specification

- **عنوان تسک / Title:** {ctx['title']}
- **ایشوی مرجع در مرکز فرماندهی / Master Hub Issue:** [{ORG}/{HUB_REPO}#{ctx['issue_number']}]({ctx['issue_url']})
- **مخزن فعلی / Current Repository:** `{ORG}/{repo_name}`
- **مخازن همکار در این تسک / Participating Repositories:** {', '.join(f'`{r}`' for r in all_repos)}
- **مسیر ماژول / Target Directory:** `{target_dir}/`
- **علت معماری ایجاد این دایرکتوری / Architectural Rationale:**  
  {rationale}

### الزامات قطعی و معیارهای پذیرش (`Mandatory Spec`)
{ctx['mandatory_spec']}

### چک‌لیست مراحل اجرا و ارزیابی (`review:stage`)
- [ ] **Stage 1:** پیاده‌سازی اسکلت ماژول و اتصال به تایپ‌ها/قراردادهای استاندارد (`shared-contracts` / `shared-sdk`)
- [ ] **Stage 2:** تکمیل منطق اصلی، پوشش تست‌های خودکار و درخواست داوری میانی با برچسب `review:stage`
- [ ] **Stage 3:** پاس شدن ۱۰۰٪ گیت‌های امنیتی `ci-actions@v2` و تایید نهایی **Gemini 3.8 AI Spec Hard Gate**
{section_marker_end}"""

    if not existing_readme.strip():
        header = f"# `{target_dir}` — مستندات ماژول مهندسی متارنگ | MetaRang Module Documentation\n\n"
        return header + task_block + "\n"

    if section_marker_start in existing_readme and section_marker_end in existing_readme:
        pattern = re.compile(re.escape(section_marker_start) + r"[\s\S]*?" + re.escape(section_marker_end))
        return pattern.sub(lambda _: task_block, existing_readme)

    return existing_readme.rstrip() + "\n\n---\n\n" + task_block + "\n"


def build_dependency_matrix_md(ctx, mirrored_map):
    ledger_tasks = {}
    if os.path.exists("ledger/tasks-index.json"):
        for t in json.load(open("ledger/tasks-index.json", encoding="utf-8")).get("tasks", []):
            ledger_tasks[t.get("task_uid", "").upper()] = t

    rows = []
    for repo_slug, url in mirrored_map.items():
        role = "مخزن اصلی (Primary)" if repo_slug == ctx["target_repo"] else "مخزن مشترک همکار (Shared Peer)"
        rows.append(f"| `{ORG}/{repo_slug}` | {role} | `task/{ctx['task_uid']}` | [مشاهده ایشوی همگام]({url}) |")

    dep_rows = []
    for dep_uid in ctx["depends_on"]:
        dt = ledger_tasks.get(dep_uid.upper())
        st = (dt.get("status") or dt.get("stage") or "pending") if dt else "tracked"
        link = dt.get("issue_url", "-") if dt else "-"
        dep_rows.append(f"| `{dep_uid}` | `{dt.get('target_repo', '-') if dt else '-'}` | `{st}` | {link} |")

    md = [
        "### 🔗 جدول شفافیت و وضعیت مخازن مشترک | Cross-Repository Transparency Matrix",
        "",
        "| مخزن درگیر | نقش | شاخه اختصاصی | لینک ایشوی همگام |",
        "| :--- | :--- | :--- | :--- |",
        *rows,
    ]
    if dep_rows:
        md.extend([
            "",
            "#### ⛓️ وضعیت پیش‌نیازها و وابستگی‌های تسک (`depends_on`)",
            "| شناسه پیش‌نیاز | مخزن | آخرین وضعیت دفتر کل | لینک مرجع |",
            "| :--- | :--- | :---: | :--- |",
            *dep_rows,
        ])
    return "\n".join(md)


def publish_to_metarang_media(ctx, all_repos, resolved_dir):
    try:
        cat_file = get_repo_file(MEDIA_REPO, "config/discussion-categories.json", "main")
        cat_cfg = json.loads(cat_file["text"])
        repo_id = cat_cfg["repository_id"]
        cat_id = None  # Delegated to 10-minute canonical bilingual SEO/GEO publication queue
        if not repo_id or not cat_id:
            return None

        disc_title = f"[TASK APPROVED] {ctx['task_uid']}: {ctx['title']}"
        disc_body = "\n".join([
            f"## 🌐 Approved Open-Source Engineering Task — `{ctx['task_uid']}`",
            f"- **Master Hub Issue:** {ctx['issue_url']}",
            f"- **Target & Shared Repositories:** {', '.join(f'`{r}`' for r in all_repos)}",
            f"- **Auto-Scaffolded Module Directory:** `{resolved_dir}/`",
            f"- **Execution Window (SLA):** `<= {min(ctx['max_days'], 10)} Days`",
            "",
            "---",
            "## 🇮🇷 اعلان رسمی تصویب و شروع تسک جدید در زیست‌بوم متارنگ",
            f"تسک **`{ctx['task_uid']}`** پس از ممیزی معماری تصویب شد و شاخه، دایرکتوری مستندشده و پیش‌نویس PR آن در مخازن هدف آماده مشارکت توسعه‌دهندگان متن‌باز است.",
            f"👉 جهت ثبت درخواست اجرا در ایشوی مرجع کامنت `/apply @GitHubID HM-XXXXXXX` بگذارید: {ctx['issue_url']}",
        ])
        res = gh_graphql(
            """mutation($repoId: ID!, $catId: ID!, $title: String!, $body: String!) {
                 createDiscussion(input: {repositoryId: $repoId, categoryId: $catId, title: $title, body: $body}) {
                   discussion { url number }
                 }
               }""",
            {"repoId": repo_id, "catId": cat_id, "title": disc_title, "body": disc_body},
        )
        return (res.get("createDiscussion") or {}).get("discussion", {}).get("url")
    except Exception as e:
        print(f"[WARN] metarang-media discussion publish skipped: {e}")
        return None


def provision_approved_task(issue):
    ctx = extract_task_context(issue)
    if not ctx["task_uid"]:
        return

    all_repos = [ctx["target_repo"]] + ctx["shared_repos"]
    branch_name = f"task/{ctx['task_uid']}"
    mirrored_issues = {ctx["target_repo"]: ctx["issue_url"]}
    provision_summary = []

    # Step 1: Mirror transparent child issues in shared/target repos (excluding task-hub itself)
    for repo_slug in all_repos:
        if repo_slug == HUB_REPO:
            continue
        try:
            # Search open issues in target repo for existing mirror
            existing_iss = gh_api("GET", f"/repos/{ORG}/{repo_slug}/issues?state=all&per_page=30")
            found = next((i for i in existing_iss if not i.get("pull_request") and f"[{ctx['task_uid']}]" in (i.get("title") or "")), None)
            meta_tag = json.dumps({"task_uid": ctx["task_uid"], "parent_hub_issue": ctx["issue_number"], "target_repo": repo_slug})
            child_body = (
                f"<!-- METARANG-HUB-META {meta_tag} -->\n\n"
                f"### 🌐 ایشوی همگام تسک مشترک از مرکز فرماندهی (`{HUB_REPO}#{ctx['issue_number']}`)\n\n"
                f"- **ایشوی مادر (مرجع اصلی امتیاز و رزومه):** {ctx['issue_url']}\n"
                f"- **مخزن فعلی:** `{ORG}/{repo_slug}`\n"
                f"- **شاخه کاری خودکار:** `{branch_name}`\n\n"
                f"{ctx['mandatory_spec']}\n"
            )
            if found:
                mirrored_issues[repo_slug] = found["html_url"]
            else:
                created_child = gh_api(
                    "POST",
                    f"/repos/{ORG}/{repo_slug}/issues",
                    {
                        "title": f"[{ctx['task_uid']}] (Synced Peer Task) {ctx['title']}",
                        "body": child_body,
                    },
                )
                mirrored_issues[repo_slug] = created_child["html_url"]
        except Exception as e:
            print(f"[WARN] Mirror issue on {repo_slug}: {e}")

    dep_matrix_md = build_dependency_matrix_md(ctx, mirrored_issues)

    # Update child issues with complete cross-repo dependency matrix so each developer sees peer statuses locally
    for repo_slug, iss_url in mirrored_issues.items():
        if repo_slug == HUB_REPO:
            continue
        m_num = re.search(r"/issues/(\d+)$", iss_url)
        if m_num:
            try:
                upsert_comment(repo_slug, int(m_num.group(1)), "<!-- METARANG-PEER-MATRIX -->", dep_matrix_md)
            except Exception:
                pass

    # Step 2: Scaffold branch, directory README.md, manifest, and Draft PR in each target/shared repo
    first_resolved_dir = ""
    for repo_slug in all_repos:
        try:
            repo_meta = gh_api("GET", f"/repos/{ORG}/{repo_slug}")
            default_br = repo_meta.get("default_branch", "main")
            base_ref = gh_api("GET", f"/repos/{ORG}/{repo_slug}/git/ref/heads/{default_br}")
            base_sha = base_ref["object"]["sha"]

            try:
                gh_api("GET", f"/repos/{ORG}/{repo_slug}/git/ref/heads/{branch_name}")
            except Exception:
                gh_api("POST", f"/repos/{ORG}/{repo_slug}/git/refs", {"ref": f"refs/heads/{branch_name}", "sha": base_sha})

            repo_info, _ = load_repo_profile_and_dna(repo_slug)
            auto_dir, auto_rat = default_directory_for_layer(repo_info.get("layer", ""), repo_info.get("detected_stack", []), ctx["task_uid"])
            target_dir = ctx["requested_dir"] or auto_dir
            if not first_resolved_dir:
                first_resolved_dir = target_dir
            readme_rel = f"{target_dir}/README.md"

            existing_sha = None
            existing_txt = ""
            try:
                ex = get_repo_file(repo_slug, readme_rel, branch_name)
                existing_sha = ex["sha"]
                existing_txt = ex["text"]
            except Exception:
                pass

            existed_before = existing_sha is not None
            new_readme = build_module_readme(ctx, repo_slug, target_dir, auto_rat, all_repos, existing_txt)
            put_repo_file(
                repo_slug,
                readme_rel,
                new_readme,
                f"chore(scaffold): provision {ctx['task_uid']} directory README in {target_dir}",
                branch_name,
                existing_sha,
            )

            manifest_rel = f".metarang/tasks/{ctx['task_uid']}.json"
            manifest_obj = {
                "task_uid": ctx["task_uid"],
                "hub_issue_number": ctx["issue_number"],
                "hub_issue_url": ctx["issue_url"],
                "repo": repo_slug,
                "branch": branch_name,
                "target_directory": target_dir,
                "readme_path": readme_rel,
                "readme_existed_before": existed_before,
                "readme_sha256": hashlib.sha256(new_readme.encode("utf-8")).hexdigest(),
                "provisioned_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            m_sha = None
            try:
                m_sha = get_repo_file(repo_slug, manifest_rel, branch_name)["sha"]
            except Exception:
                pass
            put_repo_file(
                repo_slug,
                manifest_rel,
                json.dumps(manifest_obj, indent=2, ensure_ascii=False) + "\n",
                f"chore(scaffold): record manifest for {ctx['task_uid']}",
                branch_name,
                m_sha,
            )

            # Open Draft PR if not already open
            open_prs = gh_api("GET", f"/repos/{ORG}/{repo_slug}/pulls?state=open&head={ORG}:{branch_name}")
            if open_prs:
                pr_url = open_prs[0]["html_url"]
            else:
                pr_body = (
                    f"## شناسه و اتصال تسک | Task Metadata\n\n"
                    f"- Task-UID: `{ctx['task_uid']}`\n"
                    f"- Citizen-ID: `HM-0000000` *(توسعه‌دهنده گرامی: پیش از خروج از حالت Draft شناسه شهروندی خود را جایگزین کنید)*\n"
                    f"- Linked Issue: References {ORG}/{HUB_REPO}#{ctx['issue_number']}\n\n---\n\n"
                    f"{dep_matrix_md}\n\n---\n\n"
                    f"### 🧪 ارزیابی مرحله‌ای (`review:stage`)\n"
                    f"در هر مرحله از توسعه روی این Draft PR، با الصاق برچسب **`review:stage`** گزارش بازخورد میانی Gemini 3.8 را دریافت کنید.\n"
                )
                created_pr = gh_api(
                    "POST",
                    f"/repos/{ORG}/{repo_slug}/pulls",
                    {
                        "title": f"feat({ctx['task_uid'].lower()}): scaffold {target_dir} for {ctx['task_uid']}",
                        "head": branch_name,
                        "base": default_br,
                        "body": pr_body,
                        "draft": True,
                    },
                )
                pr_url = created_pr["html_url"]

            provision_summary.append((repo_slug, target_dir, branch_name, pr_url, mirrored_issues.get(repo_slug, ctx["issue_url"])))
        except Exception as e:
            provision_summary.append((repo_slug, "ERROR", branch_name, str(e)[:120], "-"))

    disc_url = publish_to_metarang_media(ctx, all_repos, first_resolved_dir or ".metarang/tasks")

    rows_md = "\n".join(
        f"| `{r}` | `{d}/` | `{b}` | [Draft PR]({p}) | [ایشو]({i}) |"
        for r, d, b, p, i in provision_summary
    )
    summary_comment = f"""### 🚀 استقرار خودکار زیرساخت تسک انجام شد (`status:approved`)

| مخزن | دایرکتوری و `README.md` ساخته‌شده | شاخه کاری | پیش‌نویس PR | ایشوی همگام |
| :--- | :--- | :--- | :---: | :---: |
{rows_md}

{dep_matrix_md}

{f'📡 **انتشار خودکار در دیسکاشن رسانه متارنگ (`metarang-media`):** {disc_url}' if disc_url else ''}
"""
    upsert_comment(HUB_REPO, ctx["issue_number"], "<!-- METARANG-PROVISIONING-REPORT -->", summary_comment)


def reprovision_or_abort_task(issue, mode="reprovision"):
    ctx = extract_task_context(issue)
    if not ctx["task_uid"]:
        return
    all_repos = [ctx["target_repo"]] + ctx["shared_repos"]
    branch_name = f"task/{ctx['task_uid']}"
    manifest_rel = f".metarang/tasks/{ctx['task_uid']}.json"
    actions_taken = []

    for repo_slug in all_repos:
        try:
            if mode == "abort":
                prs = gh_api("GET", f"/repos/{ORG}/{repo_slug}/pulls?state=open&head={ORG}:{branch_name}")
                for pr in prs:
                    gh_api("PATCH", f"/repos/{ORG}/{repo_slug}/pulls/{pr['number']}", {"state": "closed"})
                gh_api("DELETE", f"/repos/{ORG}/{repo_slug}/git/refs/heads/{branch_name}")
                actions_taken.append(f"- `{repo_slug}`: شاخه `{branch_name}` و Draft PR بسته و پاک‌سازی شد (صفر تغییر روی `main`).")
                continue

            # mode == reprovision: read manifest & relocate untouched or developer-modified files losslessly
            mf_raw = get_repo_file(repo_slug, manifest_rel, branch_name)
            mf = json.loads(mf_raw["text"])
            old_dir = mf["target_directory"].strip("/")
            repo_info, _ = load_repo_profile_and_dna(repo_slug)
            auto_dir, auto_rat = default_directory_for_layer(repo_info.get("layer", ""), repo_info.get("detected_stack", []), ctx["task_uid"])
            new_dir = (ctx["requested_dir"] or auto_dir).strip("/")

            if old_dir == new_dir:
                actions_taken.append(f"- `{repo_slug}`: مسیر `{new_dir}/` تغییری نکرده؛ محتوای `README.md` با آخرین متن تسک به‌روزرسانی شد.")
            else:
                # Inspect entire Git tree on task branch to move ALL files under old_dir/ -> new_dir/ (lossless git mv)
                br_ref = gh_api("GET", f"/repos/{ORG}/{repo_slug}/git/ref/heads/{branch_name}")
                commit_sha = br_ref["object"]["sha"]
                commit_obj = gh_api("GET", f"/repos/{ORG}/{repo_slug}/git/commits/{commit_sha}")
                tree_sha = commit_obj["tree"]["sha"]
                full_tree = gh_api("GET", f"/repos/{ORG}/{repo_slug}/git/trees/{tree_sha}?recursive=1")

                new_tree_entries = []
                moved_count = 0
                for item in full_tree.get("tree", []):
                    if item.get("type") != "blob":
                        continue
                    p = item["path"]
                    if p.startswith(old_dir + "/"):
                        if p == f"{old_dir}/README.md" and mf.get("readme_existed_before"):
                            continue
                        rel_sub = p[len(old_dir) + 1 :]
                        new_tree_entries.append({"path": f"{new_dir}/{rel_sub}", "mode": item["mode"], "type": "blob", "sha": item["sha"]})
                        new_tree_entries.append({"path": p, "mode": item["mode"], "type": "blob", "sha": None})
                        moved_count += 1

                if new_tree_entries:
                    created_tree = gh_api("POST", f"/repos/{ORG}/{repo_slug}/git/trees", {"base_tree": tree_sha, "tree": new_tree_entries})
                    new_commit = gh_api(
                        "POST",
                        f"/repos/{ORG}/{repo_slug}/git/commits",
                        {
                            "message": f"refactor(scaffold): lossless relocate {ctx['task_uid']} from {old_dir} to {new_dir}",
                            "tree": created_tree["sha"],
                            "parents": [commit_sha],
                        },
                    )
                    gh_api("PATCH", f"/repos/{ORG}/{repo_slug}/git/refs/heads/{branch_name}", {"sha": new_commit["sha"]})
                actions_taken.append(f"- `{repo_slug}`: انتقال درختی بدون ریزش (`git mv`) برای `{moved_count}` فایل از `{old_dir}/` به `{new_dir}/` انجام شد.")

            # Refresh README & manifest at new_dir
            ex_sha, ex_txt = None, ""
            try:
                ex = get_repo_file(repo_slug, f"{new_dir}/README.md", branch_name)
                ex_sha, ex_txt = ex["sha"], ex["text"]
            except Exception:
                pass
            upd_readme = build_module_readme(ctx, repo_slug, new_dir, auto_rat, all_repos, ex_txt)
            put_repo_file(repo_slug, f"{new_dir}/README.md", upd_readme, f"docs(scaffold): refresh {ctx['task_uid']} README at {new_dir}", branch_name, ex_sha)

            mf["target_directory"] = new_dir
            mf["readme_path"] = f"{new_dir}/README.md"
            mf_latest_sha = get_repo_file(repo_slug, manifest_rel, branch_name)["sha"]
            put_repo_file(repo_slug, manifest_rel, json.dumps(mf, indent=2, ensure_ascii=False) + "\n", f"chore(scaffold): update manifest path to {new_dir}", branch_name, mf_latest_sha)
        except Exception as e:
            actions_taken.append(f"- `{repo_slug}`: خطا در بازآرایی (`{e}`)")

    upsert_comment(
        HUB_REPO,
        ctx["issue_number"],
        "<!-- METARANG-REPROVISION-REPORT -->",
        f"### 🔄 گزارش بازآرایی ایمن دایرکتوری تسک (`task:{mode}`)\n\n" + "\n".join(actions_taken),
    )


def run_sla_watchdog():
    now = datetime.now(timezone.utc)
    if not os.path.exists("ledger/applicants-log.json"):
        return
    app_log = json.load(open("ledger/applicants-log.json", encoding="utf-8"))
    active = app_log.get("active_assignments", [])
    kept = []
    changed = False

    for entry in active:
        due_str = entry.get("sla_due") or ""
        issue_num = entry.get("issue_number")
        gh_user = entry.get("github")
        if not due_str or due_str == "TBD":
            kept.append(entry)
            continue
        try:
            due_dt = datetime.fromisoformat(due_str.replace("Z", "+00:00"))
        except Exception:
            kept.append(entry)
            continue

        remaining_hours = (due_dt - now).total_seconds() / 3600.0
        if remaining_hours <= 0:
            changed = True
            if issue_num and gh_user:
                try:
                    gh_api("DELETE", f"/repos/{ORG}/{HUB_REPO}/issues/{issue_num}/assignees", {"assignees": [gh_user]})
                    gh_api(
                        "POST",
                        f"/repos/{ORG}/{HUB_REPO}/issues/{issue_num}/comments",
                        {
                            "body": f"⏰ **آزادسازی خودکار تسک به دلیل انقضای مهلت SLA (`Auto-Unassign`):**\n"
                                    f"مهلت اجرای تسک برای @{gh_user} به پایان رسید و تسک مجدداً برای سایر توسعه‌دهندگان آزاد شد."
                        },
                    )
                except Exception as e:
                    print(f"[WARN] SLA unassign failed on #{issue_num}: {e}")
        elif remaining_hours <= 24 and not entry.get("warned_24h"):
            entry["warned_24h"] = True
            changed = True
            kept.append(entry)
            if issue_num and gh_user:
                try:
                    gh_api("POST", f"/repos/{ORG}/{HUB_REPO}/issues/{issue_num}/labels", {"labels": ["sla:warning"]})
                    gh_api(
                        "POST",
                        f"/repos/{ORG}/{HUB_REPO}/issues/{issue_num}/comments",
                        {
                            "body": f"⚠️ **هشدار ۲۴ ساعت پایانی مهلت SLA (`sla:warning`):**\n"
                                    f"توسعه‌دهنده گرامی @{gh_user}، کمتر از ۲۴ ساعت تا پایان مهلت این تسک باقی مانده است. "
                                    f"لطفاً آخرین کامیت‌های خود را روی Draft PR پوش کرده یا برچسب `review:stage` بزنید."
                        },
                    )
                except Exception as e:
                    print(f"[WARN] SLA warning failed on #{issue_num}: {e}")
        else:
            kept.append(entry)

    if changed:
        app_log["active_assignments"] = kept
        app_log["updated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        with open("ledger/applicants-log.json", "w", encoding="utf-8", newline="\n") as wf:
            json.dump(app_log, wf, indent=2, ensure_ascii=False)
            wf.write("\n")
        print("[SLA] Updated ledger/applicants-log.json after SLA sweep.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["event", "sla-sweep"], default="event")
    args = parser.parse_args()

    if args.mode == "sla-sweep":
        run_sla_watchdog()
        return

    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path or not os.path.exists(event_path):
        print("[INFO] No GITHUB_EVENT_PATH provided; skipping.")
        return

    payload = json.load(open(event_path, encoding="utf-8"))
    action = payload.get("action", "")
    issue = payload.get("issue")
    if not issue:
        return

    label_added = ((payload.get("label") or {}).get("name") or "").lower()

    if action in ("opened", "edited"):
        run_pre_flight_audit(issue)
    elif action == "labeled":
        if label_added == "status:approved":
            provision_approved_task(issue)
        elif label_added == "task:reprovision":
            reprovision_or_abort_task(issue, mode="reprovision")
        elif label_added == "task:abort":
            reprovision_or_abort_task(issue, mode="abort")


if __name__ == "__main__":
    main()
