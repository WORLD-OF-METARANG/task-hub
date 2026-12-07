#!/usr/bin/env bash
set -euo pipefail

# Syncs all 31 standard labels onto WORLD-OF-METARANG/task-hub (or any target repo)
REPO="${1:-WORLD-OF-METARANG/task-hub}"

python3 -c '
import json, os, sys, requests
repo = sys.argv[1]
token = os.environ.get("GITHUB_TOKEN", "").strip()
if not token:
    print("[ERROR] Export GITHUB_TOKEN first.")
    sys.exit(1)
headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
data = json.load(open("schema/taxonomy-sciences.json", encoding="utf-8"))
for lbl in data["labels"]:
    r = requests.post(f"https://api.github.com/repos/{repo}/labels", headers=headers, json=lbl, timeout=30)
    if r.status_code == 422:
        requests.patch(f"https://api.github.com/repos/{repo}/labels/{lbl[\"name\"]}", headers=headers, json=lbl, timeout=30)
        print("Updated label:", lbl["name"])
    else:
        r.raise_for_status()
        print("Created label:", lbl["name"])
' "$REPO"
