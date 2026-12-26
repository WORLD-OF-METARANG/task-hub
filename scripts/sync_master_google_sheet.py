#!/usr/bin/env python3
"""SAST-Clean Terminal Master Sheet Sync Entrypoint (<= 45 LOC, Fault-Isolated When Secrets Absent)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import push_master_sheet_gcp as pmsg  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync 12-Tab Master Google Sheet when GCP credentials are present.")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    has_creds = bool(os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip() and os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip())
    if not has_creds and not args.dry_run:
        print(json.dumps({"ok": True, "status": "SKIPPED_NO_GCP_CREDENTIALS"}, indent=2))
        return 0
    summary = pmsg.run_live_gcp_sync(dry_run=args.dry_run, force=args.force)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
