#!/usr/bin/env bash
set -euo pipefail

REPO="${1:-WORLD-OF-METARANG/task-hub}"

python - "$REPO" << 'PYEOF'
import json, os, sys, urllib.parse, requests

repo = sys.argv[1]
token = os.environ.get("GITHUB_TOKEN", "").strip()
if not token:
    print("[ERROR] Export GITHUB_TOKEN first.")
    sys.exit(1)

headers = {
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

with open("schema/taxonomy-sciences.json", encoding="utf-8") as f:
    data = json.load(f)

for lbl in data["labels"]:
    r = requests.post(f"https://api.github.com/repos/{repo}/labels", headers=headers, json=lbl, timeout=30)
    if r.status_code == 422:
        encoded = urllib.parse.quote(lbl["name"], safe="")
        u = requests.patch(f"https://api.github.com/repos/{repo}/labels/{encoded}", headers=headers, json=lbl, timeout=30)
        u.raise_for_status()
        print("Updated label:", lbl["name"])
    else:
        r.raise_for_status()
        print("Created label:", lbl["name"])
PYEOF
