"""Call the deployed Funnel Command Center app API and log real responses as evidence.

    python scripts/app_smoke_test.py [--write-action]

Uses the builder's workspace OAuth token (Databricks Apps accept workspace bearer tokens).
--write-action performs a real seller write-back (POST /api/campaigns/{id}/actions) and an AI draft.
"""
import argparse
import json
import time
from pathlib import Path

import requests
from databricks.sdk import WorkspaceClient

ap = argparse.ArgumentParser()
ap.add_argument("--profile", default="febar-ws")
ap.add_argument("--app", default="npm-command-center")
ap.add_argument("--write-action", action="store_true")
a = ap.parse_args()

w = WorkspaceClient(profile=a.profile)
url = w.apps.get(a.app).url
hdr = w.config.authenticate()
out = [f"## Live API calls against `{url}`\n"]


def call(method, path, body=None, show=1500):
    t0 = time.perf_counter()
    r = requests.request(method, url + path, headers={**hdr, "Content-Type": "application/json"},
                         data=json.dumps(body) if body else None, timeout=180)
    ms = (time.perf_counter() - t0) * 1000
    try:
        data = r.json()
    except Exception:
        data = r.text
    txt = json.dumps(data, indent=2, default=str)
    out.append(f"### `{method} {path}` → HTTP {r.status_code} in {ms:.0f} ms\n\n"
               + (f"Request body: `{json.dumps(body)}`\n\n" if body else "")
               + "```json\n" + (txt[:show] + ("\n… (truncated)" if len(txt) > show else "")) + "\n```\n")
    print(method, path, r.status_code, f"{ms:.0f}ms")
    return data


call("GET", "/api/version")
call("GET", "/api/me")
call("GET", "/api/exec/kpis?fiscal_year=FY27")
call("GET", "/api/exec/realization-trend")
call("GET", "/api/exec/breakdown?by=category&fiscal_year=FY27", show=1200)
call("GET", "/api/exec/funnel?fiscal_year=FY27", show=1400)
call("GET", "/api/exec/top-jbps?fiscal_year=FY27&limit=5", show=1400)
q = call("GET", "/api/queue?limit=5", show=2500)
sellers = call("GET", "/api/sellers?region=East", show=600)
if isinstance(sellers, list) and sellers:
    call("GET", f"/api/queue?seller_id={sellers[0]['seller_id']}&limit=3", show=1800)
if a.write_action and isinstance(q, dict) and q.get("items"):
    top = q["items"][0]
    cid = top["campaign_id"]
    call("GET", f"/api/campaigns/{cid}", show=1800)
    d = call("POST", f"/api/campaigns/{cid}/draft", show=3000)
    Path(__file__).resolve().parents[1].joinpath("evidence/_genai_drafts.md").write_text(
        "### Interactive GenAI: Claude next-step draft from the app (live response)\n\n"
        f"Campaign: **{top['advertiser_name']} / {top['campaign_name']}**, risk {top['risk_score']}, blocker: {top['ai_blocker']}\n\n"
        "```json\n" + json.dumps(d, indent=2) + "\n```\n")
    call("POST", f"/api/campaigns/{cid}/actions",
         {"action_type": "next_step_logged", "ai_draft_used": True,
          "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template."})
    call("POST", f"/api/campaigns/{q['items'][1]['campaign_id']}/actions", {"action_type": "acknowledged", "ai_draft_used": False})
    call("GET", "/api/actions/recent?limit=5", show=2000)
g = call("POST", "/api/genie/ask", {"question": "What is our forecast commit realization for FY27 vs FY26?"}, show=2500)

Path(__file__).resolve().parents[1].joinpath("evidence/_app_api_calls.md").write_text("\n".join(out))
print("wrote evidence/_app_api_calls.md")
