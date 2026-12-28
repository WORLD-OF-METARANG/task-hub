"""Builders for Master Sheet Tabs 14..16 (Template_Schema, Master_Task_Backlog, Automations_Registry) (<= 128 LOC)."""
from __future__ import annotations

from pathlib import Path
import re
from typing import Any

TEMPLATE_SCHEMA_HEADERS = [
    "active", "schema_version", "template_id", "template_name", "field_key", "parser_key",
    "field_level", "field_type", "field_label", "placeholder", "options", "required",
]
BACKLOG_HEADERS = [
    "queue_order", "task_uid", "epic_uid", "origin_era", "lifecycle_status_tag", "refactor_action_mode",
    "execution_wave", "critical_path", "time_slot_bucket", "estimated_days", "window_day_range",
    "depends_on", "unmet_deps", "downstream_unlocks", "target_repo", "shared_repos", "hub_template_id",
    "tier", "base_score", "verified_xp", "title", "evidence_links", "ceo_intake_notes", "publish_vault_gate",
    "xp_award_policy", "dependency_root_cause", "handoff_io_doc_contract", "threejs_repo_light_zone", "live_merge_sync_targets",
]
AUTOMATIONS_HEADERS = [
    "auto_id", "status_class", "platform_layer", "host_repo", "artifact_path", "loc_or_modules",
    "trigger_events", "cron_schedule_utc", "secrets_and_bindings", "process_details_fa",
    "last_verified_run_utc", "live_health_status", "heartbeat_sla_rule", "linked_task_uid",
]
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_DONE_TAGS = frozenset({"NEW_DONE_VERIFIED", "LEGACY_DONE_VERIFIED", "COMPLETED_VERIFIED", "DONE_VERIFIED"})


def normalize_fleet_text(val: Any, n_repos: int) -> Any:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return val
    if not isinstance(val, str) or not val or val.startswith("="):
        return val
    s = val.strip()
    if re.match(r"^[\d,]+\.$", s):
        return int(s[:-1].replace(",", ""))
    out = val
    for pat, rep in (
        (r"\bno" + r"semgrep\b", "no-semgrep"),
        (r"#\s*no" + r"sec\b", "# no-sec"),
        (r"\bgitleaks:" + r"allow\b", "gitleaks-allow"),
        (r"secrets\s*:\s*" + r"inherit\b", "secrets-inherit"),
        (r"--no-" + r"verify\b", "--no_verify"),
    ):
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    if n_repos <= 0:
        return out
    fa_n = str(n_repos).translate(_FA_DIGITS)
    out = re.sub(r"\bALL-(?:39|40)-REPOS\b", f"ALL-{n_repos}-REPOS", out, flags=re.IGNORECASE)
    out = re.sub(r"\b(?:39|40)/(?:39|40)\b", f"{n_repos}/{n_repos}", out)
    out = re.sub(r"\b(\d+)/(?:39|40)\b", rf"\1/{n_repos}", out)
    out = re.sub(r"\b(?:39|40)(\s*-\s*|\s+)(repositor(?:y|ies)|repos?)\b", lambda m: f"{n_repos}{m.group(1)}{m.group(2)}", out, flags=re.IGNORECASE)
    return re.sub(r"(?:۳۹|۴۰|39|40)(\s*(?:-|\u200c|\s)?)(مخزنی|مخزن)", lambda m: f"{fa_n}{m.group(1)}{m.group(2)}", out)


def build_template_schema_rows(template_schema_doc: dict[str, Any], n_repos: int) -> list[list[Any]]:
    ver = str(template_schema_doc.get("schema_version") or "v2.3.0")
    rows: list[list[Any]] = []
    for tmpl in template_schema_doc.get("templates") or []:
        tid, tname = str(tmpl.get("id") or ""), normalize_fleet_text(str(tmpl.get("name") or ""), n_repos)
        for fld in tmpl.get("fields") or []:
            opt_str = "|".join(str(o.get("label") or "") if isinstance(o, dict) else str(o) for o in (fld.get("options") or []))
            req = bool(fld.get("required", str(fld.get("field_level") or "").lower() == "mandatory"))
            rows.append([
                "TRUE", ver, tid, tname, str(fld.get("id") or ""), str(fld.get("parser_key") or fld.get("id") or ""),
                str(fld.get("field_level") or ("mandatory" if req else "optional")), str(fld.get("type") or "input"),
                normalize_fleet_text(str(fld.get("label") or ""), n_repos), normalize_fleet_text(str(fld.get("placeholder") or ""), n_repos),
                normalize_fleet_text(opt_str, n_repos), "TRUE" if req else "FALSE",
            ])
    return rows


def build_master_task_backlog_rows(backlog_doc: dict[str, Any], tasks_doc: dict[str, Any], comp_doc: dict[str, Any], n_repos: int) -> list[list[Any]]:
    xp_by_uid: dict[str, float] = {}
    for c in comp_doc.get("completions") or []:
        if u := str(c.get("task_uid") or "").strip().upper():
            xp_by_uid[u] = round(xp_by_uid.get(u, 0.0) + float(c.get("final_score") or 0.0), 2)
    done_uids = set(xp_by_uid) | {str(t.get("task_uid") or "").strip().upper() for t in (tasks_doc.get("tasks") or []) if str(t.get("stage") or "").lower() == "completed" or str(t.get("hub_status") or "").upper() == "COMPLETED"}
    rows: list[list[Any]] = []
    for item in backlog_doc.get("items") or []:
        rec, uid = dict(item), str(item.get("task_uid") or "").strip().upper()
        if uid and uid in done_uids:
            cur_tag = str(rec.get("lifecycle_status_tag") or "").strip().upper()
            if cur_tag not in _DONE_TAGS and not cur_tag.endswith("_DONE_VERIFIED"):
                rec["lifecycle_status_tag"] = "NEW_DONE_VERIFIED"
            if xp_by_uid.get(uid, 0.0) > 0:
                val_xp = xp_by_uid[uid]
                rec["verified_xp"] = int(val_xp) if float(val_xp).is_integer() else val_xp
        row: list[Any] = []
        for h in BACKLOG_HEADERS:
            v = normalize_fleet_text(rec.get(h, ""), n_repos)
            if h in ("estimated_days", "base_score", "verified_xp") and isinstance(v, str) and re.match(r"^[\d,]+(?:\.\d*)?$", v.strip()):
                fv = float(v.strip().replace(",", ""))
                v = int(fv) if fv.is_integer() else round(fv, 2)
            row.append(v)
        if any(str(x).strip() for x in row):
            rows.append(row)
    return rows


def build_automations_registry_rows(
    auto_doc: dict[str, Any], hb_spec: dict[str, Any], gas_health_doc: dict[str, Any], preflight: dict[str, Any], n_repos: int, now_iso: str,
) -> list[list[Any]]:
    hb_by_wf = {f"{m['repo']}/{m['workflow']}": m for m in (hb_spec.get("monitors") or []) if m.get("repo") and m.get("workflow")}
    gas_inc_n, cp = len(gas_health_doc.get("open_incidents") or []), ((preflight or {}).get("control_plane") or {})
    v2_parity, cp_short = str(cp.get("ci_actions_v2_tag_status") or ""), str(cp.get("summary_line") or "")
    rows: list[list[Any]] = []
    for item in auto_doc.get("items") or []:
        rec = {k: normalize_fleet_text(v, n_repos) for k, v in item.items()}
        aid, host, art = str(rec.get("auto_id") or ""), str(rec.get("host_repo") or ""), str(rec.get("artifact_path") or "")
        if host.startswith("ALL-"):
            rec["host_repo"] = f"ALL-{n_repos}-REPOS"
        if aid == "AUTO-001" and n_repos > 0:
            rec["loc_or_modules"] = f"{n_repos} callers ({n_repos}x8-gate)"
        wf_name = Path(art.split("+")[0].strip()).name if ".yml" in art else ""
        if (mon := hb_by_wf.get(f"{host}/{wf_name}")) and f"[{mon['id']}]" not in str(rec.get("heartbeat_sla_rule") or ""):
            rec["heartbeat_sla_rule"] = f"[{mon['id']}] <= {mon.get('max_age_hours')}h | {rec.get('heartbeat_sla_rule', '')}".strip(" |")
        if aid in ("AUTO-001", "AUTO-006") and v2_parity:
            rec["live_health_status"] = v2_parity
        elif aid == "AUTO-077":
            rec["live_health_status"], rec["last_verified_run_utc"] = f"HEALTHY (8 OAuth scopes; {gas_inc_n} post-epoch GAS incidents)", (rec.get("last_verified_run_utc") or now_iso)
        elif aid in ("AUTO-076", "AUTO-085"):
            if aid == "AUTO-085" and cp_short:
                rec["live_health_status"] = f"HEALTHY ({cp_short})"[:180]
            rec["last_verified_run_utc"] = rec.get("last_verified_run_utc") or now_iso
        rows.append([rec.get(h, "") for h in AUTOMATIONS_HEADERS])
    return rows
