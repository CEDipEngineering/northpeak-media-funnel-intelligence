# Lakebase: operational serving (synced tables + transactional write-back)

_Collected 2026-11-27 16:25 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

## Lakebase Autoscaling project

```json
{
  "project": "projects/npm-funnel",
  "display_name": "NorthPeak Media+ Funnel Command Center",
  "pg_version": 17,
  "endpoint": "projects/npm-funnel/branches/production/endpoints/primary",
  "endpoint_type": "EndpointType.ENDPOINT_TYPE_READ_WRITE",
  "state": "EndpointStatusState.ACTIVE",
  "autoscaling_cu": [
    0.5,
    2.0
  ],
  "host": "ep-holy-water-d8re2dyy.database.us-east-2.cloud.databricks.com"
}
```

## Synced tables (Delta → Postgres)

| synced table (UC) | source Delta table | state |
|---|---|---|
| cedip_febar_catalog.lakebase.seller_work_queue | cedip_febar_catalog.serving.seller_work_queue | SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE |
| cedip_febar_catalog.lakebase.jbp_commit_forecast | cedip_febar_catalog.serving.jbp_commit_forecast | SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE |
| cedip_febar_catalog.lakebase.funnel_summary | cedip_febar_catalog.serving.funnel_summary | SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE |
| cedip_febar_catalog.lakebase.seller_directory | cedip_febar_catalog.serving.seller_directory | SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE |

### Row counts in Postgres

```sql
SELECT 'lakebase.seller_work_queue' t, count(*) FROM lakebase.seller_work_queue UNION ALL
SELECT 'lakebase.jbp_commit_forecast', count(*) FROM lakebase.jbp_commit_forecast UNION ALL
SELECT 'lakebase.funnel_summary', count(*) FROM lakebase.funnel_summary UNION ALL
SELECT 'lakebase.seller_directory', count(*) FROM lakebase.seller_directory UNION ALL
SELECT 'app.seller_actions (native OLTP)', count(*) FROM app.seller_actions
```

_307 ms round trip from the collector (includes network)_

| t | count |
|---|---|
| lakebase.seller_work_queue | 1364 |
| lakebase.jbp_commit_forecast | 1098 |
| lakebase.funnel_summary | 216 |
| lakebase.seller_directory | 128 |
| app.seller_actions (native OLTP) | 4 |

### App query: one seller's top-5 work queue (served from Postgres)

```sql
SELECT seller_name, advertiser_name, stage, round(planned_budget) budget, risk_tier, round(revenue_at_risk) at_risk, ai_blocker
FROM lakebase.seller_work_queue WHERE seller_id = (SELECT seller_id FROM lakebase.seller_work_queue ORDER BY revenue_at_risk DESC LIMIT 1)
ORDER BY revenue_at_risk DESC LIMIT 5
```

_309 ms round trip from the collector (includes network)_

| seller_name | advertiser_name | stage | budget | risk_tier | at_risk | ai_blocker |
|---|---|---|---|---|---|---|
| Julia King | Red Canyon Cellars | C2 - Planning | 1475200.0 | High | 830243.0 |  |
| Julia King | Red Canyon Cellars | C3 - Proposal & Measurement | 1156500.0 | Medium | 369502.0 |  |
| Julia King | Red Canyon Cellars | C3 - Proposal & Measurement | 485100.0 | High | 270007.0 |  |
| Julia King | Red Canyon Cellars | C3 - Proposal & Measurement | 513300.0 | High | 264657.0 | Measurement / Clean Room |
| Julia King | Red Canyon Cellars | C3 - Proposal & Measurement | 960700.0 | Low | 204341.0 |  |

### Write-back: latest seller actions in Lakebase (written by the app)

```sql
SELECT created_at, actor_email, action_type, advertiser_name, left(note, 80) note, ai_draft_used, round(revenue_at_risk_at_action) at_risk
FROM app.seller_actions ORDER BY created_at DESC LIMIT 8
```

_313 ms round trip from the collector (includes network)_

| created_at | actor_email | action_type | advertiser_name | note | ai_draft_used | at_risk |
|---|---|---|---|---|---|---|
| 2026-11-27 16:24:37.455377+00:00 | carlos.dip@databricks.com | acknowledged | Juniper Juice Co. |  | False | 506647.0 |
| 2026-11-27 16:24:36.746923+00:00 | carlos.dip@databricks.com | next_step_logged | Red Canyon Cellars | Booked measurement design session with brand insights team for Tuesday; sent cle | True | 830243.0 |
| 2026-11-27 13:15:20.361650+00:00 | carlos.dip@databricks.com | acknowledged | Juniper Juice Co. |  | False | 506647.0 |
| 2026-11-27 13:15:19.679818+00:00 | carlos.dip@databricks.com | next_step_logged | Red Canyon Cellars | Booked measurement design session with brand insights team for Tuesday; sent cle | True | 830243.0 |

### Closed loop: seller actions replicated back to Unity Catalog (Lakebase change data feed → Delta)

```sql
SELECT _pg_change_type, _pg_lsn, _timestamp AS replicated_at, created_at, actor_email, action_type, advertiser_name, ai_draft_used, round(revenue_at_risk_at_action) AS at_risk FROM app_writeback.lb_seller_actions_history ORDER BY created_at DESC LIMIT 8
```

| _pg_change_type | _pg_lsn | replicated_at | created_at | actor_email | action_type | advertiser_name | ai_draft_used | at_risk |
|---|---|---|---|---|---|---|---|---|
| insert | 45569632 | 2026-11-27T16:24:37.461 | 2026-11-27T16:24:37.455Z | carlos.dip@databricks.com | acknowledged | Juniper Juice Co. | false | 506647.0 |
| insert | 45568600 | 2026-11-27T16:24:37.314 | 2026-11-27T16:24:36.746Z | carlos.dip@databricks.com | next_step_logged | Red Canyon Cellars | true | 830243.0 |
| insert | 39701448 | 2026-11-27T13:23:50.040 | 2026-11-27T13:15:20.361Z | carlos.dip@databricks.com | acknowledged | Juniper Juice Co. | false | 506647.0 |
| insert | 39701448 | 2026-11-27T13:23:50.040 | 2026-11-27T13:15:19.679Z | carlos.dip@databricks.com | next_step_logged | Red Canyon Cellars | true | 830243.0 |
