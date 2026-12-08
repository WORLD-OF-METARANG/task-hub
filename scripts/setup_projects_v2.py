import json
import os
import sys
from pathlib import Path
import requests

ORG = "WORLD-OF-METARANG"
TOKEN = os.environ.get("GITHUB_TOKEN")
if not TOKEN:
    sys.exit("ERROR: GITHUB_TOKEN is not set.")

SESSION = requests.Session()
SESSION.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
})

def gql(query, variables=None):
    r = SESSION.post(
        "https://api.github.com/graphql",
        json={"query": query, "variables": variables or {}},
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise RuntimeError(f"GraphQL Error: {json.dumps(data['errors'], ensure_ascii=False)}")
    return data["data"]

PROJECTS_SPEC = [
    {
        "key": "master",
        "title": "WORLD OF METARANG — Live Roadmap & Operations (Master)",
        "desc": "Master public roadmap & live operations across all 29+ repositories | نقشه راه کلان و عملیات زنده متارنگ",
    },
    {
        "key": "web3",
        "title": "Web3, Blockchain & Tokenomics",
        "desc": "Smart contracts, PSC/PSD tokenomics, Citizen Levels & DAO | قراردادهای هوشمند، توکنومیکس و سطوح شهروندی",
    },
    {
        "key": "3d_ariana",
        "title": "3D World, Ariana & Digital Twins",
        "desc": "Unity 6 3D world, Ariana Island, VOD Entry & urban digital twins | جهان سه‌بعدی، جزیره آریانا و دوقلوی دیجیتال",
    },
    {
        "key": "ai_algo",
        "title": "AI, Agents & Algorithms",
        "desc": "MCP server, hybrid NPCs & central algorithms repository | هوش مصنوعی، سرور MCP و مخزن مرکزی الگوریتم‌ها",
    },
    {
        "key": "core_gis",
        "title": "Core Platform, GIS & Infrastructure",
        "desc": "Go microservices, Next.js/React, Meli-MAP 3D GIS & DevOps | هسته مرکزی، نقشه آفلاین سه‌بعدی و زیرساخت",
    },
    {
        "key": "gov_media",
        "title": "Governance, Media & Phase 2 Operations",
        "desc": "Open-source governance, automated media & Phase 2 execution | حاکمیت، رسانه خودکار و ورود به فاز ۲ اجرایی",
    },
]

STATUS_OPTIONS = [
    {"name": "Backlog", "color": "GRAY", "description": "ایده و صف انتظار"},
    {"name": "Planned", "color": "BLUE", "description": "برنامه‌ریزی‌شده"},
    {"name": "In Progress", "color": "YELLOW", "description": "در حال اجرا"},
    {"name": "In Review / QA", "color": "PURPLE", "description": "در حال بازبینی و تست"},
    {"name": "Ready for Release", "color": "ORANGE", "description": "آماده انتشار"},
    {"name": "Done / Deployed", "color": "GREEN", "description": "تکمیل و مستقرشده"},
]

SINGLE_SELECT_FIELDS = {
    "Domain": [
        {"name": "Web3 & Blockchain", "color": "PURPLE", "description": "Smart contracts & tokenomics"},
        {"name": "3D & Unity", "color": "BLUE", "description": "3D world, Ariana & VOD"},
        {"name": "AI & Agents", "color": "PINK", "description": "MCP, NPCs & Algorithms"},
        {"name": "Backend & Infra", "color": "ORANGE", "description": "Go microservices & DevOps"},
        {"name": "Frontend & UX", "color": "GREEN", "description": "Next.js, React & UI Studio"},
        {"name": "GIS & Maps", "color": "YELLOW", "description": "Meli-MAP & spatial data"},
        {"name": "Governance & Media", "color": "GRAY", "description": "Governance, docs & media"},
    ],
    "Priority": [
        {"name": "Critical", "color": "RED", "description": "فوری و حیاتی"},
        {"name": "High", "color": "ORANGE", "description": "اولویت بالا"},
        {"name": "Medium", "color": "YELLOW", "description": "اولویت متوسط"},
        {"name": "Low", "color": "GRAY", "description": "اولویت عادی"},
    ],
    "Deliverable Type": [
        {"name": "Feature", "color": "BLUE", "description": "قابلیت جدید"},
        {"name": "Bugfix", "color": "RED", "description": "رفع خطا"},
        {"name": "Algorithm", "color": "PURPLE", "description": "الگوریتم و منطق هسته"},
        {"name": "Research", "color": "PINK", "description": "پژوهش و معماری"},
        {"name": "Security Audit", "color": "ORANGE", "description": "ممیزی امنیتی"},
        {"name": "Infrastructure", "color": "GREEN", "description": "زیرساخت و DevOps"},
    ],
    "Digital Twin Readiness": [
        {"name": "L1: Spatial Data & GIS", "color": "GRAY", "description": "داده مکانی و نقشه"},
        {"name": "L2: 3D Architectural Twin", "color": "BLUE", "description": "مدل‌سازی دوقلوی سه‌بعدی"},
        {"name": "L3: Real-Time Simulation", "color": "YELLOW", "description": "شبیه‌سازی لحظه‌ای"},
        {"name": "L4: Predictive Urban AI", "color": "ORANGE", "description": "هوش مصنوعی پیش‌بینی شهری"},
        {"name": "L5: Smart City & Gov API", "color": "GREEN", "description": "آماده اتصال به سامانه‌های دولتی"},
        {"name": "N/A", "color": "GRAY", "description": "غیرمرتبط با دوقلوی دیجیتال"},
    ],
    "Urban Predictive Indicator": [
        {"name": "Disaster & Damage Prediction", "color": "RED", "description": "پیش‌بینی بلاهای طبیعی و خسارت"},
        {"name": "Traffic & Mobility Forecast", "color": "ORANGE", "description": "پیش‌بینی ترافیک و حمل‌ونقل"},
        {"name": "Population & Urban Growth", "color": "BLUE", "description": "پیش‌بینی رشد جمعیت و تراکم"},
        {"name": "Public Services Gap", "color": "PURPLE", "description": "کمبود بیمارستان، آتش‌نشانی و خدمات"},
        {"name": "Utilities & Energy Load", "color": "YELLOW", "description": "بار شبکه‌های آب، برق و انرژی"},
        {"name": "Environmental & Climate Risk", "color": "GREEN", "description": "ریسک زیست‌محیطی و اقلیمی"},
    ],
}

EPICS = [
    {
        "title": "[EPIC] Migration of 29 Repositories & Phase A Security Audit | مهاجرت ۲۹ مخزن و ممیزی فاز A",
        "body": "Completed migration into WORLD-OF-METARANG organization and Phase A smart contract security audit & code freeze.",
        "sub_key": "gov_media",
        "status": "Done / Deployed",
        "domain": "Governance & Media",
        "priority": "Critical",
        "type": "Security Audit",
        "twin": "N/A",
        "start": "2026-11-01",
        "end": "2026-12-08",
        "xp": 500,
    },
    {
        "title": "[EPIC] Smart Contracts Phase B (Arbitrum Sepolia -> Mainnet) | فاز B قراردادهای هوشمند",
        "body": "Soulbound PSDToken.sol, on-chain citizenship levels, Arbitrum Sepolia integration & Mainnet launch.",
        "sub_key": "web3",
        "status": "In Progress",
        "domain": "Web3 & Blockchain",
        "priority": "Critical",
        "type": "Feature",
        "twin": "N/A",
        "start": "2026-12-10",
        "end": "2027-02-28",
        "xp": 400,
    },
    {
        "title": "[EPIC] Central Algorithms Repository Launch | راه‌اندازی مخزن مرکزی الگوریتم‌ها",
        "body": "Classification, mathematical modeling, benchmarking, and open-source governance of all MetaRang algorithms.",
        "sub_key": "ai_algo",
        "status": "Planned",
        "domain": "AI & Agents",
        "priority": "High",
        "type": "Algorithm",
        "twin": "L4: Predictive Urban AI",
        "indicator": "Population & Urban Growth",
        "start": "2026-12-15",
        "end": "2027-02-15",
        "xp": 350,
    },
    {
        "title": "[EPIC] Ariana Island 3D Architecture & Urban Twin | توسعه معماری و زیرساخت جزیره آریانا",
        "body": "Photorealistic 3D architectural zones, Matrix Park, civic hubs, and urban simulation infrastructure on Ariana Island.",
        "sub_key": "3d_ariana",
        "status": "In Progress",
        "domain": "3D & Unity",
        "priority": "High",
        "type": "Feature",
        "twin": "L2: 3D Architectural Twin",
        "indicator": "Public Services Gap",
        "start": "2026-12-10",
        "end": "2027-04-30",
        "xp": 450,
    },
    {
        "title": "[EPIC] VOD Property Entry Architecture (VOD Entry) | ساختار ورود به ملک",
        "body": "Unified technical standard and spatial entry mechanics for residential, commercial, and educational VOD properties.",
        "sub_key": "3d_ariana",
        "status": "Planned",
        "domain": "3D & Unity",
        "priority": "Critical",
        "type": "Feature",
        "twin": "L3: Real-Time Simulation",
        "indicator": "Traffic & Mobility Forecast",
        "start": "2026-12-15",
        "end": "2027-03-15",
        "xp": 350,
    },
    {
        "title": "[EPIC] AI MCP Server Deployment (mcp.metarang.com) | توسعه و استقرار زیرساخت ai-mcp-server",
        "body": "Model Context Protocol server connecting AI assistants to MetaRang tools, tokenomics, and SSO authentication.",
        "sub_key": "ai_algo",
        "status": "In Progress",
        "domain": "AI & Agents",
        "priority": "High",
        "type": "Infrastructure",
        "twin": "L5: Smart City & Gov API",
        "start": "2026-12-10",
        "end": "2027-02-20",
        "xp": 300,
    },
    {
        "title": "[EPIC] Meli-MAP Offline 3D Globe & GIS Platform | پلتفرم نقشه آفلاین سه‌بعدی",
        "body": "Self-hosted zoom-20 vector tiles, 7-language GIS engine, and predictive disaster/urban analytics layer.",
        "sub_key": "core_gis",
        "status": "In Progress",
        "domain": "GIS & Maps",
        "priority": "High",
        "type": "Infrastructure",
        "twin": "L1: Spatial Data & GIS",
        "indicator": "Disaster & Damage Prediction",
        "start": "2026-12-15",
        "end": "2027-04-15",
        "xp": 400,
    },
    {
        "title": "[EPIC] Phase 2 Operational Rollout | ورود به فاز ۲ اجرایی متارنگ",
        "body": "Full-scale international ecosystem launch, multi-domain governance, and public enterprise/gov readiness.",
        "sub_key": "gov_media",
        "status": "Planned",
        "domain": "Governance & Media",
        "priority": "Critical",
        "type": "Infrastructure",
        "twin": "L5: Smart City & Gov API",
        "start": "2027-01-01",
        "end": "2027-06-30",
        "xp": 500,
    },
]

def get_org_and_projects():
    q = """
    query($org: String!) {
      organization(login: $org) {
        id
        projectsV2(first: 30) {
          nodes { id number title url }
        }
      }
    }
    """
    d = gql(q, {"org": ORG})["organization"]
    return d["id"], {p["title"]: p for p in d["projectsV2"]["nodes"]}

def get_project_fields(project_id):
    q = """
    query($id: ID!) {
      node(id: $id) {
        ... on ProjectV2 {
          fields(first: 30) {
            nodes {
              ... on ProjectV2Field { id name dataType }
              ... on ProjectV2SingleSelectField { id name dataType options { id name } }
            }
          }
          items(first: 50) {
            nodes {
              id
              content {
                ... on DraftIssue { title }
                ... on Issue { title }
              }
            }
          }
        }
      }
    }
    """
    node = gql(q, {"id": project_id})["node"]
    fields = {f["name"]: f for f in node["fields"]["nodes"] if "name" in f}
    titles = set()
    for it in node["items"]["nodes"]:
        if it.get("content") and it["content"].get("title"):
            titles.add(it["content"]["title"])
    return fields, titles

def ensure_project(owner_id, existing, spec):
    if spec["title"] in existing:
        proj = existing[spec["title"]]
        print(f"[EXISTS] #{proj['number']} {proj['title']}")
    else:
        m = """
        mutation($ownerId: ID!, $title: String!) {
          createProjectV2(input: { ownerId: $ownerId, title: $title }) {
            projectV2 { id number title url }
          }
        }
        """
        proj = gql(m, {"ownerId": owner_id, "title": spec["title"]})["createProjectV2"]["projectV2"]
        print(f"[CREATED] #{proj['number']} {proj['title']} -> {proj['url']}")

    upd = """
    mutation($projectId: ID!, $desc: String!) {
      updateProjectV2(input: { projectId: $projectId, public: true, shortDescription: $desc }) {
        projectV2 { id }
      }
    }
    """
    gql(upd, {"projectId": proj["id"], "desc": spec["desc"]})
    return proj

def ensure_fields(project_id):
    fields, existing_titles = get_project_fields(project_id)

    # 1. Update built-in Status field
    if "Status" in fields:
        m_upd = """
        mutation($fieldId: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]!) {
          updateProjectV2Field(input: { fieldId: $fieldId, name: "Status", singleSelectOptions: $options }) {
            projectV2Field { ... on ProjectV2SingleSelectField { id name options { id name } } }
          }
        }
        """
        res = gql(m_upd, {"fieldId": fields["Status"]["id"], "options": STATUS_OPTIONS})
        fields["Status"] = res["updateProjectV2Field"]["projectV2Field"]

    # 2. Single-select fields
    m_ss = """
    mutation($projectId: ID!, $name: String!, $options: [ProjectV2SingleSelectFieldOptionInput!]!) {
      createProjectV2Field(input: { projectId: $projectId, dataType: SINGLE_SELECT, name: $name, singleSelectOptions: $options }) {
        projectV2Field { ... on ProjectV2SingleSelectField { id name options { id name } } }
      }
    }
    """
    for fname, opts in SINGLE_SELECT_FIELDS.items():
        if fname not in fields:
            res = gql(m_ss, {"projectId": project_id, "name": fname, "options": opts})
            fields[fname] = res["createProjectV2Field"]["projectV2Field"]

    # 3. Number & Date fields
    m_simple = """
    mutation($projectId: ID!, $name: String!, $dtype: ProjectV2CustomFieldType!) {
      createProjectV2Field(input: { projectId: $projectId, dataType: $dtype, name: $name }) {
        projectV2Field { ... on ProjectV2Field { id name dataType } }
      }
    }
    """
    for fname, dtype in [("Credit Weight (XP)", "NUMBER"), ("Start Date", "DATE"), ("Target Date", "DATE")]:
        if fname not in fields:
            res = gql(m_simple, {"projectId": project_id, "name": fname, "dtype": dtype})
            fields[fname] = res["createProjectV2Field"]["projectV2Field"]

    return fields, existing_titles

def set_field(project_id, item_id, field_id, value_dict):
    m = """
    mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $value: ProjectV2FieldValue!) {
      updateProjectV2ItemFieldValue(input: { projectId: $projectId, itemId: $itemId, fieldId: $fieldId, value: $value }) {
        projectV2Item { id }
      }
    }
    """
    gql(m, {"projectId": project_id, "itemId": item_id, "fieldId": field_id, "value": value_dict})

def add_epic(project_id, fields, existing_titles, epic):
    if epic["title"] in existing_titles:
        return
    m = """
    mutation($projectId: ID!, $title: String!, $body: String!) {
      addProjectV2DraftIssue(input: { projectId: $projectId, title: $title, body: $body }) {
        projectItem { id }
      }
    }
    """
    item_id = gql(m, {"projectId": project_id, "title": epic["title"], "body": epic["body"]})["addProjectV2DraftIssue"]["projectItem"]["id"]

    def opt_id(fname, oname):
        for o in fields[fname].get("options", []):
            if o["name"] == oname:
                return o["id"]
        return None

    for fname, key in [
        ("Status", "status"),
        ("Domain", "domain"),
        ("Priority", "priority"),
        ("Deliverable Type", "type"),
        ("Digital Twin Readiness", "twin"),
        ("Urban Predictive Indicator", "indicator"),
    ]:
        val = epic.get(key)
        if val and fname in fields:
            oid = opt_id(fname, val)
            if oid:
                set_field(project_id, item_id, fields[fname]["id"], {"singleSelectOptionId": oid})

    if "Start Date" in fields:
        set_field(project_id, item_id, fields["Start Date"]["id"], {"date": epic["start"]})
    if "Target Date" in fields:
        set_field(project_id, item_id, fields["Target Date"]["id"], {"date": epic["end"]})
    if "Credit Weight (XP)" in fields:
        set_field(project_id, item_id, fields["Credit Weight (XP)"]["id"], {"number": epic["xp"]})

def main():
    owner_id, existing = get_org_and_projects()
    config_out = {"org": ORG, "projects": {}}

    for spec in PROJECTS_SPEC:
        proj = ensure_project(owner_id, existing, spec)
        fields, existing_titles = ensure_fields(proj["id"])
        config_out["projects"][spec["key"]] = {
            "id": proj["id"],
            "number": proj["number"],
            "title": proj["title"],
            "url": proj["url"],
            "fields": {
                k: {
                    "id": v["id"],
                    "options": {o["name"]: o["id"] for o in v.get("options", [])}
                } if "options" in v else {"id": v["id"]}
                for k, v in fields.items()
            },
        }
        # Seed Epics
        for ep in EPICS:
            if spec["key"] == "master" or spec["key"] == ep["sub_key"]:
                add_epic(proj["id"], fields, existing_titles, ep)

    Path("config/projects-v2.json").write_text(json.dumps(config_out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nSUCCESS! Saved config/projects-v2.json with all 6 projects and seeded 8 Epics.")
    for k, p in config_out["projects"].items():
        print(f"  - {k:10} -> #{p['number']} {p['url']}")

if __name__ == "__main__":
    main()
