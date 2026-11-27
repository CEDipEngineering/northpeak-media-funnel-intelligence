"""Prove Unity Catalog row filters + masks: run identical SQL as the builder (leadership/data eng) and as an
East-region seller service principal. Writes evidence/_row_filter_as_seller.md (included in 03_unity_catalog.md).

    python scripts/row_filter_proof.py --secret-file ~/.config/npm-febar/seller_east_sp_secret.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

from databricks.sdk import WorkspaceClient

sys.path.insert(0, str(Path(__file__).parent))
from dbsql import query, to_md  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--secret-file", default=os.path.expanduser("~/.config/npm-febar/seller_east_sp_secret.json"))
ap.add_argument("--app-id", default="59f59d21-c238-47c2-a6c3-b698c8361f45")  # cedip-npm-seller-east-sp
a = ap.parse_args()

admin = WorkspaceClient(profile="febar-ws")
secret = json.load(open(a.secret_file))["secret"]
seller = WorkspaceClient(host=admin.config.host, client_id=a.app_id, client_secret=secret, auth_type="oauth-m2m")

QUERIES = [
    ("Open campaigns by region (gold.campaign_360)",
     "SELECT sales_region, count(*) AS open_campaigns, round(sum(revenue_at_risk)/1e6, 1) AS revenue_at_risk_m "
     "FROM gold.campaign_360 WHERE status = 'Open' GROUP BY 1 ORDER BY 1"),
    ("FY27 commitments by region (gold.jbp_commit_forecast)",
     "SELECT sales_region, count(*) AS jbps, round(sum(committed_amount)/1e6, 1) AS committed_m "
     "FROM gold.jbp_commit_forecast WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1"),
    ("Metric view inherits the filter (gold.mv_commit_realization)",
     "SELECT sales_region, round(MEASURE(forecast_realization), 3) AS forecast_realization "
     "FROM gold.mv_commit_realization WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1"),
    ("AI-enriched seller notes by region (gold.note_insights, also in the Genie space)",
     "SELECT sales_region, count(*) AS notes, count_if(blocker_category <> 'None') AS notes_with_blocker "
     "FROM gold.note_insights GROUP BY 1 ORDER BY 1"),
    ("Open FY28 negotiations by region (gold.fct_jbp_pipeline)",
     "SELECT sales_region, count(*) AS open_deals, round(sum(amount)/1e6, 1) AS amount_m "
     "FROM gold.fct_jbp_pipeline GROUP BY 1 ORDER BY 1"),
    ("Brand contact PII (gold.dim_contact): column masks",
     "SELECT contact_id, first_name, email, phone FROM gold.dim_contact ORDER BY contact_id LIMIT 3"),
]
# Tables sellers must NOT be able to read at all (no region column, or serving copies read only by the app)
DENIED = ["gold.campaign_risk_score", "serving.seller_work_queue", "silver.sfdc_task"]
out = ["### Row filter + mask proof: same SQL, two identities\n",
       f"- **Builder:** `{admin.current_user.me().user_name}` (member of `cedip_npm_media_leadership` + `cedip_npm_data_engineering`)\n"
       f"- **Seller:** service principal `cedip-npm-seller-east-sp` (`{a.app_id}`), member of `cedip_npm_sellers_east` only\n"]
for title, sql in QUERIES:
    out.append(f"#### {title}\n\n```sql\n{sql}\n```\n")
    for label, w in (("as builder", admin), ("as East seller", seller)):
        cols, rows = query(sql, w=w)
        out.append(f"**{label}:**\n\n{to_md(cols, rows)}\n")
out.append("#### Ungoverned tables are not readable by sellers\n\n| table | as builder | as East seller |\n|---|---|---|")
for t in DENIED:
    res = []
    for w in (admin, seller):
        try:
            res.append(f"{int(query(f'SELECT count(*) FROM {t}', w=w)[1][0][0]):,} rows")
        except Exception as e:
            msg = str(e)
            res.append("denied (" + ("PERMISSION_DENIED" if "PERMISSION" in msg.upper() or "INSUFFICIENT" in msg.upper()
                                     else msg.splitlines()[0][:80]) + ")")
    out.append(f"| `{t}` | {res[0]} | {res[1]} |")
out.append("")
who = query("SELECT current_user() AS identity, is_account_group_member('cedip_npm_sellers_east') AS in_sellers_east, "
            "is_account_group_member('cedip_npm_media_leadership') AS in_leadership", w=seller)
out.append("#### Identity check (executed as the seller principal)\n\n" + to_md(*who) + "\n")
Path(__file__).resolve().parents[1].joinpath("evidence/_row_filter_as_seller.md").write_text("\n".join(out))
print("\n".join(out))
