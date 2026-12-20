#!/usr/bin/env python3
"""
Deterministic Forensic Bug-Issue Dispatcher for WORLD-OF-METARANG (`MR-RESUME-PILOT-01`).

Reads a staged issue manifest (default: `ledger/pilot-web-nextjs-issues-manifest.json`),
validates bilingual v2.3 schema & Governance Hold invariants, and either:
  - `--dry-run` (DEFAULT): prints the complete manifest preview and exits without any GitHub writes.
  - `--execute`: creates Master Hub Issues in `WORLD-OF-METARANG/task-hub`, creates linked sub-issues
    in the target repository, and natively attaches them via the GitHub Sub-Issues API.
"""
import argparse
import json
import pathlib
import subprocess
import sys

DEFAULT_MANIFEST = pathlib.Path(__file__).resolve().parents[1] / "ledger" / "pilot-web-nextjs-issues-manifest.json"
REQUIRED_ISSUE_FIELDS = (
    "finding_id",
    "task_uid",
    "severity",
    "location",
    "hub_repo",
    "sub_repo",
    "hub_title",
    "hub_body",
    "hub_labels",
    "sub_title",
    "sub_body",
    "sub_labels",
    "acceptance_criteria",
    "verification_command",
)


def load_manifest(path):
    p = pathlib.Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    issues = data.get("issues", [])
    if not isinstance(issues, list) or not issues:
        raise ValueError(f"Manifest {p} contains no issues.")
    for idx, item in enumerate(issues):
        missing = [k for k in REQUIRED_ISSUE_FIELDS if k not in item]
        if missing:
            raise ValueError(f"Issue #{idx} missing required fields: {missing}")
        if "METARANG-HUB-META" not in item["hub_body"]:
            raise ValueError(f"Issue {item['task_uid']} hub_body missing METARANG-HUB-META header.")
    return data


def _gh_api_post(endpoint, fields):
    cmd = ["gh", "api", "-X", "POST", endpoint, "-H", "Accept: application/vnd.github+json"]
    for key, val in fields:
        if isinstance(val, int):
            cmd.extend(["-F", f"{key}={val}"])
        else:
            cmd.extend(["-f", f"{key}={val}"])
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"gh api POST {endpoint} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def dispatch_manifest(manifest, execute=False, api_post_fn=None):
    post = api_post_fn or _gh_api_post
    results = []
    for item in manifest["issues"]:
        entry = {
            "finding_id": item["finding_id"],
            "task_uid": item["task_uid"],
            "severity": item["severity"],
            "hub_repo": item["hub_repo"],
            "sub_repo": item["sub_repo"],
            "location": item["location"],
            "attributed_author": item.get("attributed_author", ""),
            "preview_miss_label": item.get("preview_miss_label", ""),
            "mode": "execute" if execute else "dry_run",
        }
        if not execute:
            entry["status"] = "DRY_RUN_STAGED"
            results.append(entry)
            continue

        hub_fields = [
            ("title", item["hub_title"]),
            ("body", item["hub_body"]),
        ]
        for lbl in item["hub_labels"]:
            hub_fields.append(("labels[]", lbl))
        hub_res = post(f"repos/{item['hub_repo']}/issues", hub_fields)

        sub_body = (
            f"### 🔗 Parent Hub Issue: {hub_res['html_url']}\n\n"
            + item["sub_body"]
        )
        sub_fields = [
            ("title", item["sub_title"]),
            ("body", sub_body),
        ]
        for lbl in item["sub_labels"]:
            sub_fields.append(("labels[]", lbl))
        sub_res = post(f"repos/{item['sub_repo']}/issues", sub_fields)

        post(
            f"repos/{item['hub_repo']}/issues/{hub_res['number']}/sub_issues",
            [("sub_issue_id", int(sub_res["id"]))],
        )

        entry["status"] = "CREATED_AND_ATTACHED"
        entry["hub_issue_number"] = hub_res["number"]
        entry["hub_issue_url"] = hub_res["html_url"]
        entry["sub_issue_number"] = sub_res["number"]
        entry["sub_issue_url"] = sub_res["html_url"]
        results.append(entry)

    return {
        "ok": True,
        "mode": "execute" if execute else "dry_run",
        "target_repo": manifest.get("target_repo"),
        "count": len(results),
        "results": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dispatch staged forensic bug issues (dry-run by default).")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to staged issue manifest JSON.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate and preview staged issues without GitHub writes (default).")
    mode.add_argument("--execute", action="store_true", help="Create Hub issues, sub-issues, and attach via Sub-Issues API.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    manifest = load_manifest(args.manifest)
    execute = bool(args.execute)
    summary = dispatch_manifest(manifest, execute=execute)

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(f"=== Forensic Bug-Issue Dispatcher [{summary['mode'].upper()}] — {summary['target_repo']} ({summary['count']} issues) ===")
        for r in summary["results"]:
            print(f"  - [{r['severity']:8s}] {r['finding_id']:10s} | {r['task_uid']:34s} | {r['status']} | {r['location']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
