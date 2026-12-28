"""Companion module slice_05 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from collections import defaultdict
import re
from historical_auditor.slice_01 import TIERS_BASE_XP
from historical_auditor.slice_03 import CAPABILITY_RULES
from historical_auditor.slice_04 import is_ignored_path
def classify_tier(
    effective_loc: int,
    effective_files: int,
    mass_format_capped: bool = False,
    reverted_net_zero: bool = False,
) -> tuple[str, float]:
    if reverted_net_zero:
        return "REVERTED", 0.0
    if mass_format_capped:
        return "L1", TIERS_BASE_XP["L1"]
    if effective_loc >= 1500 or (effective_files >= 25 and effective_loc >= 600) or (effective_loc >= 800 and effective_files >= 12):
        return "L4", TIERS_BASE_XP["L4"]
    if effective_loc >= 400 or (effective_files >= 10 and effective_loc >= 200):
        return "L3", TIERS_BASE_XP["L3"]
    if effective_loc >= 80 or effective_files >= 4:
        return "L2", TIERS_BASE_XP["L2"]
    return "L1", TIERS_BASE_XP["L1"]

def infer_capability_and_titles(
    repo_slug: str,
    raw_title: str,
    files: list[str],
    science_branch: str,
    delivery_type: str,
    pr_number: int | None = None,
) -> tuple[str, str, str, str]:
    """Infers (capability_domain, feature_module, title_en, title_fa) deterministically."""
    clean_title = re.sub(r"\s+", " ", str(raw_title or "").strip())
    clean_title = re.sub(r"\s*\(#\d+\)\s*$", "", clean_title).strip()
    if not clean_title:
        clean_title = f"{repo_slug} main branch update"

    corpus = f"{repo_slug} {clean_title} {' '.join(files[:30])}"
    cap_domain = "platform-core-engineering"
    feat_module = re.sub(r"[^a-z0-9-]+", "-", repo_slug.lower()).strip("-") or "core"
    domain_fa = "توسعه هسته و زیرساخت مهندسی"

    for dom, mod, fa_lbl, pat in CAPABILITY_RULES:
        if pat.search(corpus):
            cap_domain = dom
            feat_module = mod
            domain_fa = fa_lbl
            break

    # Refine feature_module from most common top-level meaningful directory in non-ignored files
    dir_counts: dict[str, int] = defaultdict(int)
    for f in files:
        if is_ignored_path(f):
            continue
        parts = [p for p in f.replace("\\", "/").split("/") if p]
        if len(parts) >= 2:
            top = parts[0]
            sub = parts[1] if top in ("src", "app", "pages", "components", "packages", "services", "internal", "cmd", "contracts", "scripts", "docs") and len(parts) >= 3 else top
            slug_dir = re.sub(r"[^a-z0-9_-]+", "-", sub.lower()).strip("-_")
            if slug_dir and slug_dir not in ("src", "app", "index", "test", "tests", "public"):
                dir_counts[slug_dir] += 1
    if dir_counts:
        top_dir = max(dir_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
        feat_module = f"{feat_module}/{top_dir}"[:64]

    ref_tag = f"PR #{pr_number}" if pr_number else "Direct Push"
    title_en = f"{clean_title} ({repo_slug} · {ref_tag})"[:180]
    if delivery_type == "REVERTED_NET_ZERO":
        title_fa = f"[بازگردانی‌شده — ۰ XP] {domain_fa}: {clean_title} ({repo_slug})"[:180]
    elif delivery_type == "DIRECT_PUSH_MAIN":
        title_fa = f"[پوش مستقیم ۵۰٪] {domain_fa}: {clean_title} ({repo_slug})"[:180]
    else:
        title_fa = f"{domain_fa}: {clean_title} ({repo_slug} · PR #{pr_number})"[:180]
    return cap_domain, feat_module, title_en, title_fa
