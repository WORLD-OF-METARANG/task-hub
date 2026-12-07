#!/usr/bin/env python3
"""
Zero-dependency generator: produces .github/ISSUE_TEMPLATE/*.yml from schema/template-schema.json
and enforces protected parser_key conflict guard.
"""
import json
import os
import sys

SCHEMA_PATH = os.path.join("schema", "template-schema.json")
OUT_DIR = os.path.join(".github", "ISSUE_TEMPLATE")


def yq(val):
    s = str(val).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"'


def dump_yaml(obj, indent=0):
    pad = " " * indent
    lines = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                if not v:
                    lines.append(f"{pad}{k}: {'{}' if isinstance(v, dict) else '[]'}")
                else:
                    lines.append(f"{pad}{k}:")
                    lines.append(dump_yaml(v, indent + 2))
            elif isinstance(v, bool):
                lines.append(f"{pad}{k}: {'true' if v else 'false'}")
            elif isinstance(v, (int, float)):
                lines.append(f"{pad}{k}: {v}")
            else:
                lines.append(f"{pad}{k}: {yq(v)}")
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict):
                first = True
                for k, v in item.items():
                    prefix = f"{pad}- " if first else f"{pad}  "
                    first = False
                    if isinstance(v, (dict, list)):
                        if not v:
                            lines.append(f"{prefix}{k}: {'{}' if isinstance(v, dict) else '[]'}")
                        else:
                            lines.append(f"{prefix}{k}:")
                            lines.append(dump_yaml(v, indent + 4))
                    elif isinstance(v, bool):
                        lines.append(f"{prefix}{k}: {'true' if v else 'false'}")
                    elif isinstance(v, (int, float)):
                        lines.append(f"{prefix}{k}: {v}")
                    else:
                        lines.append(f"{prefix}{k}: {yq(v)}")
            elif isinstance(item, bool):
                lines.append(f"{pad}- {'true' if item else 'false'}")
            elif isinstance(item, (int, float)):
                lines.append(f"{pad}- {item}")
            else:
                lines.append(f"{pad}- {yq(item)}")
    return "\n".join(lines)


def validate_schema(schema):
    for tpl in schema.get("templates", []):
        pkeys = {f.get("parser_key", f["id"]) for f in tpl.get("fields", [])}
        if "task_uid" not in pkeys or "mandatory_spec" not in pkeys:
            raise ValueError(f"Conflict Guard Failed on template `{tpl['id']}`: missing protected parser_key (task_uid / mandatory_spec).")


def build_yaml_dict(tpl, schema_ver):
    body = [
        {
            "type": "markdown",
            "attributes": {
                "value": f"### استاندارد رسمی ثبت تسک WORLD-OF-METARANG ({schema_ver}) — فیلدهای دارای برچسب Mandatory توسط Gemini AI Spec Hard Gate مسدودکننده مرج هستند و تسک‌های تأییدشده به‌صورت خودکار در رزومه بین‌المللی متن‌باز ثبت می‌شوند."
            },
        }
    ]
    for fld in tpl["fields"]:
        level_badge = " [Mandatory]" if fld.get("field_level") == "mandatory" else " [Optional]"
        lbl = fld["label"] if ("Mandatory" in fld["label"] or "Optional" in fld["label"]) else f"{fld['label']}{level_badge}"
        item = {"type": fld["type"], "id": fld["id"], "attributes": {"label": lbl}}
        if fld.get("placeholder"):
            item["attributes"]["placeholder"] = fld["placeholder"]
        if fld["type"] in ("dropdown", "checkboxes"):
            item["attributes"]["options"] = fld.get("options", [])
        if fld["type"] != "checkboxes":
            item["validations"] = {"required": bool(fld.get("required", False))}
        body.append(item)

    return {
        "name": tpl["name"],
        "description": tpl["description"],
        "title": f"{tpl.get('title_prefix', '')}عنوان تسک{tpl.get('title_suffix', '')}",
        "labels": tpl.get("labels", []),
        "body": body,
    }


def main():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    validate_schema(schema)
    os.makedirs(OUT_DIR, exist_ok=True)
    schema_ver = schema.get("schema_version", "v2.1.0")

    config_yml = {
        "blank_issues_enabled": False,
        "contact_links": [
            {
                "name": "📘 راهنمای استاندارد ایشونویسی و گیت‌های مرج (WORLD-OF-METARANG)",
                "url": "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/standards/ISSUE_WRITING_GUIDE.md",
                "about": "قوانین فیلدهای الزامی، Gemini AI Hard Gate و سیستم امتیازدهی KPI.",
            },
            {
                "name": "🏛️ نقشه طبقه‌بندی ۷ شاخه علمی و جدول رزومه‌ها",
                "url": "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/sciences/README.md",
                "about": "مشاهده مخازن هر شاخه علمی و رتبه‌بندی متخصصان تأییدشده.",
            },
        ],
    }
    with open(os.path.join(OUT_DIR, "config.yml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_yaml(config_yml) + "\n")

    for tpl in schema.get("templates", []):
        out_file = os.path.join(OUT_DIR, f"{tpl['id']}.yml")
        doc = build_yaml_dict(tpl, schema_ver)
        with open(out_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# AUTO-GENERATED FROM schema/template-schema.json ({schema_ver}) — DO NOT EDIT MANUALLY\n")
            f.write(dump_yaml(doc) + "\n")
        print(f"Generated {out_file}")


if __name__ == "__main__":
    main()
