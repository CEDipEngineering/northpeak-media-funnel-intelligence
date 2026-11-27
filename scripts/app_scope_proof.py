"""Prove the app enforces region scope server-side: same API calls as the builder (leadership) vs the East-seller SP.

    env -u DATABRICKS_WORKSPACE_ID python scripts/app_scope_proof.py

The seller principal is a member of `cedip_npm_sellers_east` only. It calls the deployed app with its own OAuth
token, exactly like a browser session would; the app resolves its regions from the Unity Catalog row filter.
Writes evidence/_app_scope_as_seller.md.
"""
import argparse
import json
import os
from pathlib import Path

import requests
from databricks.sdk import WorkspaceClient

ap = argparse.ArgumentParser()
ap.add_argument("--app", default="npm-command-center")
ap.add_argument("--app-id", default="59f59d21-c238-47c2-a6c3-b698c8361f45")  # cedip-npm-seller-east-sp
ap.add_argument("--secret-file", default=os.path.expanduser("~/.config/npm-febar/seller_east_sp_secret.json"))
a = ap.parse_args()

admin = WorkspaceClient(profile="febar-ws")
seller = WorkspaceClient(host=admin.config.host, client_id=a.app_id,
                         client_secret=json.load(open(a.secret_file))["secret"], auth_type="oauth-m2m")
url = admin.apps.get(a.app).url
who = {"builder (media leadership)": admin.config.authenticate(), "East seller SP": seller.config.authenticate()}


def call(hdr, path):
    r = requests.get(url + path, headers=hdr, timeout=120)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text[:200]


def summarize(path, code, d):
    if code != 200:
        return f"HTTP {code}: {d.get('detail') if isinstance(d, dict) else d}"
    if path.startswith("/api/me"):
        return f"persona={d['persona']}, regions={d['regions']}"
    if path.startswith("/api/queue"):
        regions = sorted({i["sales_region"] for i in d["items"]})
        return f"scope='{d['scope']}', open={d['total_open']:,}, at risk=${d['total_revenue_at_risk'] / 1e6:.1f}M, regions in rows={regions}"
    if path.startswith("/api/exec/kpis"):
        return f"committed=${float(d['committed']) / 1e9:.2f}B, revenue at risk=${float(d['revenue_at_risk_open']) / 1e6:.1f}M, JBPs={d['jbps']}"
    if path.startswith("/api/exec/breakdown"):
        return "regions: " + ", ".join(r["dimension"] for r in d)
    if path.startswith("/api/sellers"):
        return f"{len(d)} sellers, regions={sorted({s['sales_region'] for s in d})}"
    if path.startswith("/api/actions/recent"):
        return f"{len(d)} actions"
    return "HTTP 200"


# a campaign outside East, to show the seller cannot open it by id
west_campaign = call(who["builder (media leadership)"], "/api/queue?region=West&limit=1")[1]["items"][0]["campaign_id"]
paths = ["/api/me", "/api/exec/kpis?fiscal_year=FY27", "/api/exec/breakdown?by=sales_region&fiscal_year=FY27",
         "/api/queue?limit=500", "/api/queue?region=West", "/api/sellers", f"/api/campaigns/{west_campaign}",
         "/api/actions/recent"]
out = ["# App region scope: builder vs East seller (same API calls)\n",
       f"App `{url}`. The app reads Lakebase as its own service principal, so it resolves each caller's regions by "
       "querying a row-filtered Unity Catalog table **as that caller** and enforces them on every route "
       "(`app/src/npm_command_center/backend/scope.py`). The region picker in the UI can only narrow the scope.\n",
       "| API call | " + " | ".join(who) + " |", "|---|---|---|"]
for p in paths:
    cells = []
    for name, hdr in who.items():
        code, d = call(hdr, p)
        cells.append(summarize(p, code, d).replace("|", "\\|"))
        print(name, p, code)
    out.append(f"| `GET {p.replace(west_campaign, '<West campaign id>')}` | " + " | ".join(cells) + " |")
Path("evidence/_app_scope_as_seller.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
