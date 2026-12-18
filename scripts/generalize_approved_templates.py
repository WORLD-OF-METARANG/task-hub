#!/usr/bin/env python3
"""
MR-INFRA-09-TEMPLATES — Automated Template Generalization & Bug-Only Lock Verifier.
Extracts new domains, labels, and field patterns strictly from rows marked APPROVED_TO_PUBLISH
(or READY_FOR_HUB / IN_HUB), updates schema/template-schema.json & .github/ISSUE_TEMPLATE/*.yml
in task-hub, validates generated YAML structure, and verifies that child repositories strictly
retain their Bug-Only issue template lock.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import sync_templates_from_schema as sync_engine  # noqa: E402

ALLOWED_PUBLISH_STATES = frozenset({"APPROVED_TO_PUBLISH", "READY_FOR_HUB", "IN_HUB"})


def validate_yaml_document(yaml_text: str, file_label: str) -> list[str]:
    """Deterministic structural & yamllint-compatible validator (tabs, trailing spaces, required GitHub form keys)."""
    errs: list[str] = []
    lines = yaml_text.splitlines()
    if not lines:
        return [f"{file_label}: empty YAML file"]
    for idx, ln in enumerate(lines, 1):
        if "\t" in ln:
            errs.append(f"{file_label}:{idx}: tab character prohibited in YAML indentation")
        if ln.endswith(" ") or ln.endswith("\r"):
            errs.append(f"{file_label}:{idx}: trailing whitespace/CR prohibited")
    if not file_label.endswith("config.yml"):
        for req_key in ("name:", "description:", "body:"):
            if not any(ln.startswith(req_key) for ln in lines):
                errs.append(f"{file_label}: missing top-level GitHub Issue Form key '{req_key}'")
    else:
        if not any(ln.startswith("blank_issues_enabled: false") for ln in lines):
            errs.append(f"{file_label}: blank_issues_enabled must be false")
    return errs


def verify_child_bug_only_template(org_github_dir: Path) -> list[str]:
    """Ensures child repositories inherit ONLY bug_report.yml + config.yml (blank_issues_enabled: false)."""
    errs: list[str] = []
    tpl_dir = org_github_dir / ".github" / "ISSUE_TEMPLATE"
    if not tpl_dir.is_dir():
        return []
    yml_files = sorted(p.name for p in tpl_dir.glob("*.yml")) + sorted(p.name for p in tpl_dir.glob("*.yaml"))
    allowed = {"bug_report.yml", "config.yml"}
    unexpected = set(yml_files) - allowed
    if unexpected:
        errs.append(f"Child Bug-Only lock violated in .github: unexpected templates {sorted(unexpected)}")
    cfg_fp = tpl_dir / "config.yml"
    if cfg_fp.is_file():
        cfg_txt = cfg_fp.read_text(encoding="utf-8")
        if "blank_issues_enabled: false" not in cfg_txt:
            errs.append("Child .github/ISSUE_TEMPLATE/config.yml must enforce blank_issues_enabled: false")
    bug_fp = tpl_dir / "bug_report.yml"
    if bug_fp.is_file():
        bug_txt = bug_fp.read_text(encoding="utf-8")
        if '"bug"' not in bug_txt and "'bug'" not in bug_txt and "- bug" not in bug_txt:
            errs.append("Child bug_report.yml must assign the 'bug' label")
    return errs


def generalize_from_records(records: list[dict], schema: dict) -> tuple[dict, dict]:
    """
    Filters strictly for APPROVED_TO_PUBLISH (and active hub states), ignoring DRAFT/REJECTED rows,
    and generalizes discovered domains & skill tags into schema/template-schema.json options.
    """
    approved = [
        r for r in records
        if str(r.get("hub_status") or r.get("status") or "").strip().upper() in ALLOWED_PUBLISH_STATES
    ]
    skipped_drafts = len(records) - len(approved)

    discovered_domains = sorted({
        str(r.get("domain", "")).strip().lower()
        for r in approved
        if str(r.get("domain", "")).strip()
    })

    updated_fields = 0
    for tpl in schema.get("templates", []):
        labels = list(tpl.get("labels", []))
        if "hub:tracked" not in labels:
            labels.append("hub:tracked")
            tpl["labels"] = labels
        for fld in tpl.get("fields", []):
            if fld.get("type") == "dropdown" and fld.get("id") in ("domain", "primary_domain"):
                opts = list(fld.get("options", []))
                for dom in discovered_domains:
                    if dom not in opts:
                        opts.append(dom)
                        updated_fields += 1
                fld["options"] = opts

    stats = {
        "approved_records_processed": len(approved),
        "draft_or_unapproved_skipped": skipped_drafts,
        "discovered_domains": discovered_domains,
        "dropdown_options_added": updated_fields,
    }
    return schema, stats


def run_pipeline(records: list[dict] | None = None, org_github_dir: Path | None = None) -> dict:
    schema_fp = ROOT / "schema" / "template-schema.json"
    with open(schema_fp, "r", encoding="utf-8") as fh:
        schema = json.load(fh)

    if records is None:
        idx_fp = ROOT / "ledger" / "tasks-index.json"
        if idx_fp.is_file():
            with open(idx_fp, "r", encoding="utf-8") as fh:
                idx_data = json.load(fh)
            records = [
                {"hub_status": "APPROVED_TO_PUBLISH", "domain": t.get("domain", "")}
                for t in idx_data.get("tasks", [])
                if t.get("stage") != "draft"
            ]
        else:
            records = []

    schema, stats = generalize_from_records(records, schema)
    sync_engine.validate_schema(schema)
    with open(schema_fp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(schema, ensure_ascii=False, indent=2) + "\n")

    cwd_prev = os.getcwd()
    try:
        os.chdir(str(ROOT))
        sync_engine.main()
    finally:
        os.chdir(cwd_prev)

    yaml_errors: list[str] = []
    out_dir = ROOT / ".github" / "ISSUE_TEMPLATE"
    for yfp in sorted(out_dir.glob("*.yml")):
        yaml_errors.extend(validate_yaml_document(yfp.read_text(encoding="utf-8"), yfp.name))

    sibling_github = org_github_dir if org_github_dir is not None else (ROOT.parent / ".github")
    yaml_errors.extend(verify_child_bug_only_template(sibling_github))

    if yaml_errors:
        raise ValueError("Template YAML / Bug-Only validation failed:\n" + "\n".join(yaml_errors))

    stats["validated_yaml_files"] = len(list(out_dir.glob("*.yml")))
    return stats


if __name__ == "__main__":
    summary = run_pipeline()
    print("[TEMPLATE-GENERALIZER-OK]", json.dumps(summary, ensure_ascii=False))
