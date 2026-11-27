# Account-level identity (Databricks account console via `febar-acnt`)

Created by `scripts/setup_identity.py` (idempotent, additive only). Output of the run:

| principal | type | id | purpose / groups |
|---|---|---|---|
| cedip_npm_media_leadership | account group | 79621079761997 | NorthPeak Media+ sales leadership. Sees all regions. |
| cedip_npm_sellers_east | account group | 81098630803632 | Account Directors, East region |
| cedip_npm_sellers_central | account group | 83047445325119 | Account Directors, Central region |
| cedip_npm_sellers_west | account group | 82533938160006 | Account Directors, West region |
| cedip_npm_sellers_canada | account group | 80915997354654 | Account Directors, Canada region |
| cedip_npm_data_engineering | account group | 85479301690106 | Owns the ad sales lakehouse (pipelines, models, serving). |
| cedip-npm-pipeline-sp | service principal | 5b765f0a-7ee1-4b35-ab7b-a24f42df0295 | member of cedip_npm_data_engineering |
| cedip-npm-seller-east-sp | service principal | 59f59d21-c238-47c2-a6c3-b698c8361f45 | member of cedip_npm_sellers_east |

Workspace assignments (USER): cedip_npm_media_leadership, cedip_npm_sellers_east, cedip_npm_sellers_central, cedip_npm_sellers_west, cedip_npm_sellers_canada, cedip_npm_data_engineering, cedip-npm-pipeline-sp, cedip-npm-seller-east-sp

The app's own service principal is created by Databricks Apps and granted Lakebase + Genie + warehouse + Claude endpoint access through bundle app resources (see `08_app.md`).
