# Lakeflow: Salesforce + ad platform extracts → bronze → silver → gold

_Collected 2026-11-27 16:25 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

## Raw extracts landed in the Unity Catalog volume `raw.landing`

| source object | files | MB | example files |
|---|---|---|---|
| Account | 1 | 0.1 | Account_backfill_20261125.csv |
| Contact | 1 | 0.3 | Contact_backfill_20261125.csv |
| Media_Campaign__History | 3 | 12.1 | Media_Campaign__History_backfill_20261125.csv, Media_Campaign__History_incr_20261126.csv, Media_Campaign__History_incr_20261127.csv |
| Media_Campaign__c | 3 | 6.2 | Media_Campaign__c_backfill_20261125.csv, Media_Campaign__c_incr_20261126.csv, Media_Campaign__c_incr_20261127.csv |
| Opportunity | 3 | 0.4 | Opportunity_backfill_20261125.csv, Opportunity_incr_20261126.csv, Opportunity_incr_20261127.csv |
| Task | 3 | 81.0 | Task_backfill_20261125.csv, Task_incr_20261126.csv, Task_incr_20261127.csv |
| User | 1 | 0.0 | User_backfill_20261125.csv |
| delivery | 36 | 87.4 | delivery_202402.csv, delivery_202403.csv, …, delivery_20261127.csv |

### Bronze row counts (Auto Loader, file lineage kept)

```sql
SELECT 'sfdc_user' AS bronze_table, count(*) AS rows, count(DISTINCT _source_file) AS files FROM bronze.sfdc_user UNION ALL
SELECT 'sfdc_account', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_account UNION ALL
SELECT 'sfdc_contact', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_contact UNION ALL
SELECT 'sfdc_opportunity', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_opportunity UNION ALL
SELECT 'sfdc_media_campaign', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_media_campaign UNION ALL
SELECT 'sfdc_media_campaign_history', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_media_campaign_history UNION ALL
SELECT 'sfdc_task', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_task UNION ALL
SELECT 'adplatform_delivery', count(*), count(DISTINCT _source_file) FROM bronze.adplatform_delivery
```

| bronze_table | rows | files |
|---|---|---|
| sfdc_user | 128 | 1 |
| sfdc_account | 420 | 1 |
| sfdc_contact | 1449 | 1 |
| sfdc_opportunity | 1690 | 3 |
| sfdc_media_campaign | 17793 | 3 |
| sfdc_media_campaign_history | 92052 | 3 |
| sfdc_task | 337004 | 3 |
| adplatform_delivery | 946428 | 36 |

### Incremental extracts processed (rows per landed file, latest files)

```sql
SELECT regexp_extract(_source_file, '/([^/]+)$', 1) AS file, count(*) AS rows, min(_ingested_at) AS ingested_at
FROM bronze.sfdc_media_campaign GROUP BY 1 ORDER BY 3
```

| file | rows | ingested_at |
|---|---|---|
| Media_Campaign__c_incr_20261126.csv | 127 | 2026-11-27T13:04:49.107Z |
| Media_Campaign__c_incr_20261127.csv | 110 | 2026-11-27T13:04:49.107Z |
| Media_Campaign__c_backfill_20261125.csv | 17556 | 2026-11-27T13:04:49.107Z |

### Silver: current-state tables after AUTO CDC (dedup by Id / SystemModstamp, deletes applied)

```sql
SELECT 'sfdc_media_campaign' AS silver_table, count(*) AS rows FROM silver.sfdc_media_campaign UNION ALL
SELECT 'sfdc_media_campaign_stage_event', count(*) FROM silver.sfdc_media_campaign_stage_event UNION ALL
SELECT 'sfdc_opportunity_history (SCD2 versions)', count(*) FROM silver.sfdc_opportunity_history UNION ALL
SELECT 'sfdc_opportunity_history (current)', count(*) FROM silver.sfdc_opportunity_history WHERE __END_AT IS NULL UNION ALL
SELECT 'sfdc_task', count(*) FROM silver.sfdc_task UNION ALL
SELECT 'ad_delivery_daily', count(*) FROM silver.ad_delivery_daily
```

| silver_table | rows |
|---|---|
| sfdc_media_campaign | 17508 |
| sfdc_media_campaign_stage_event | 92051 |
| sfdc_opportunity_history (SCD2 versions) | 1671 |
| sfdc_opportunity_history (current) | 1631 |
| sfdc_task | 337004 |
| ad_delivery_daily | 946428 |

### SCD Type 2 in action: FY28 JBP negotiations whose stage/amount changed in the daily increments

```sql
SELECT Id, Name, StageName, Amount, __START_AT, __END_AT
FROM silver.sfdc_opportunity_history
WHERE Id IN (SELECT Id FROM silver.sfdc_opportunity_history GROUP BY Id HAVING count(*) > 1)
ORDER BY Id, __START_AT LIMIT 12
```

| Id | Name | StageName | Amount | __START_AT | __END_AT |
|---|---|---|---|---|---|
| 0065Hn00000UnTytvb | Elmstead Paper Co. - FY28 JBP | Proposal | 17190000.00 | 2026-11-13T13:27:21.000Z | 2026-11-27T12:51:08.000Z |
| 0065Hn00000UnTytvb | Elmstead Paper Co. - FY28 JBP | Proposal | 17250000.00 | 2026-11-27T12:51:08.000Z |  |
| 0065Hn00000UnUKSzq | Nightingale Remedies - FY28 JBP | Proposal | 53443000.00 | 2026-11-17T21:39:18.000Z | 2026-11-26T12:03:15.000Z |
| 0065Hn00000UnUKSzq | Nightingale Remedies - FY28 JBP | Proposal | 53332000.00 | 2026-11-26T12:03:15.000Z |  |
| 0065Hn00000UnUZ0vt | Red Canyon Cellars - FY28 JBP | Prospecting | 44270000.00 | 2026-11-21T04:29:40.000Z | 2026-11-27T16:41:05.000Z |
| 0065Hn00000UnUZ0vt | Red Canyon Cellars - FY28 JBP | Negotiation | 46315000.00 | 2026-11-27T16:41:05.000Z |  |
| 0065Hn00000UnVWBgu | Orchard Row Juice Co. - FY28 JBP | Prospecting | 26937000.00 | 2026-11-22T23:51:58.000Z | 2026-11-27T15:22:35.000Z |
| 0065Hn00000UnVWBgu | Orchard Row Juice Co. - FY28 JBP | Negotiation | 26750000.00 | 2026-11-27T15:22:35.000Z |  |
| 0065Hn00000UnViA2E | Elmstead Creamery - FY28 JBP | Needs Analysis | 31925000.00 | 2026-11-22T01:43:23.000Z | 2026-11-27T10:17:03.000Z |
| 0065Hn00000UnViA2E | Elmstead Creamery - FY28 JBP | Proposal | 31217000.00 | 2026-11-27T10:17:03.000Z |  |
| 0065Hn00000UnW7PTY | Sweetwater Frozen Foods - FY28 JBP | Proposal | 36138000.00 | 2026-11-20T12:23:04.000Z | 2026-11-26T12:22:31.000Z |
| 0065Hn00000UnW7PTY | Sweetwater Frozen Foods - FY28 JBP | Negotiation | 37451000.00 | 2026-11-26T12:22:31.000Z |  |

## Lakeflow Declarative Pipeline `npm-sfdc-to-gold` (id `07de8288-a867-4d55-89bd-d5b5afe47f94`)

| update_id | state | cause | full refresh | created |
|---|---|---|---|---|
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | COMPLETED | JOB_TASK | False | 2026-11-27 16:13 |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | COMPLETED | JOB_TASK | False | 2026-11-27 13:59 |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | COMPLETED | JOB_TASK | False | 2026-11-27 13:07 |
| 63b43d64-18a9-4662-8473-7f055ec14386 | COMPLETED | API_CALL | True | 2026-11-27 13:03 |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | COMPLETED | JOB_TASK | False | 2026-11-27 12:55 |
| d6256272-620f-4f22-971f-a826b441d4a1 | COMPLETED | JOB_TASK | False | 2026-11-27 12:38 |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | COMPLETED | JOB_TASK | False | 2026-11-27 12:30 |
| 0ef30203-2f2f-4fe7-8f37-1df421e7f006 | COMPLETED | JOB_TASK | False | 2026-11-27 12:21 |
| 49bffa60-a49e-41aa-b4f2-a2816e293330 | COMPLETED | API_CALL | False | 2026-11-27 11:48 |
| bc16affb-d103-4597-893b-dcd0c1346357 | COMPLETED | JOB_TASK | False | 2026-11-27 11:33 |

### Rows written per flow per pipeline update (pipeline event log)

```sql
SELECT origin.update_id, origin.flow_name,
       sum(details:flow_progress.metrics.num_output_rows::bigint) AS output_rows,
       max(timestamp) AS finished_at
FROM event_log('07de8288-a867-4d55-89bd-d5b5afe47f94')
WHERE event_type = 'flow_progress' AND details:flow_progress.status = 'COMPLETED'
  AND details:flow_progress.metrics.num_output_rows IS NOT NULL
GROUP BY ALL ORDER BY finished_at DESC, output_rows DESC
```

| update_id | flow_name | output_rows | finished_at |
|---|---|---|---|
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T16:15:38.734Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T16:15:32.359Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T16:15:23.923Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T16:15:23.099Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T16:15:13.040Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T16:14:57.963Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T16:14:57.667Z |
| 5898c1b4-c0bb-4c62-bc44-2baac181303c | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T16:14:56.942Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T14:01:25.829Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T14:01:18.942Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T14:01:08.231Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T14:01:07.338Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T14:00:56.619Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T14:00:40.746Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T14:00:40.399Z |
| 9eed7e3b-5fbd-41ee-a412-833dfb00f431 | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T14:00:39.494Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T13:09:03.569Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T13:08:56.940Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T13:08:48.652Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T13:08:47.693Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T13:08:37.811Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T13:08:22.631Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T13:08:22.316Z |
| 7a5b56ea-b82f-4137-9132-cbb693de44e2 | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T13:08:21.551Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T13:05:32.199Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T13:05:29.008Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T13:05:24.675Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T13:05:24.636Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T13:05:20.796Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T13:05:18.178Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T13:05:17.157Z |
| 63b43d64-18a9-4662-8473-7f055ec14386 | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T13:05:17.130Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T12:57:49.886Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T12:57:43.396Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T12:57:34.894Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T12:57:33.902Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T12:57:24.049Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T12:57:08.478Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T12:57:08.185Z |
| 696c35fb-3d26-4d54-9cd0-daac1f276ecd | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T12:57:05.738Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T12:40:37.601Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T12:40:30.433Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T12:40:21.693Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T12:40:20.820Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T12:40:10.678Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T12:39:54.065Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T12:39:53.753Z |
| d6256272-620f-4f22-971f-a826b441d4a1 | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T12:39:52.964Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T12:32:37.371Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.fct_campaign | 17508 | 2026-11-27T12:32:30.339Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T12:32:21.544Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.fct_campaign_stage | 94380 | 2026-11-27T12:32:20.303Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.data_freshness | 1 | 2026-11-27T12:32:07.673Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.dim_advertiser | 420 | 2026-11-27T12:32:07.649Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.dim_seller | 128 | 2026-11-27T12:31:50.635Z |
| 2a0dcafc-2919-49de-b94c-8cc84935d5d6 | cedip_febar_catalog.gold.dim_contact | 1449 | 2026-11-27T12:31:45.348Z |
| 0ef30203-2f2f-4fe7-8f37-1df421e7f006 | cedip_febar_catalog.gold.fct_jbp_commitment | 1098 | 2026-11-27T12:23:09.924Z |
| 0ef30203-2f2f-4fe7-8f37-1df421e7f006 | cedip_febar_catalog.gold.fct_campaign | 17509 | 2026-11-27T12:23:02.937Z |
| 0ef30203-2f2f-4fe7-8f37-1df421e7f006 | cedip_febar_catalog.gold.fct_jbp_pipeline | 318 | 2026-11-27T12:22:53.681Z |
| 0ef30203-2f2f-4fe7-8f37-1df421e7f006 | cedip_febar_catalog.gold.fct_campaign_stage | 94311 | 2026-11-27T12:22:52.940Z |

_20 more rows not shown_

### Data quality expectations (pipeline event log): passed / failed records per rule

```sql
SELECT flow_name, exp.name AS expectation, sum(exp.passed_records) AS passed, sum(exp.failed_records) AS failed
FROM (
  SELECT origin.flow_name AS flow_name,
         explode(from_json(details:flow_progress.data_quality.expectations,
                 'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS exp
  FROM event_log('07de8288-a867-4d55-89bd-d5b5afe47f94')
  WHERE event_type = 'flow_progress' AND details:flow_progress.data_quality.expectations IS NOT NULL)
GROUP BY ALL ORDER BY failed DESC, flow_name
```

| flow_name | expectation | passed | failed |
|---|---|---|---|
| cedip_febar_catalog.silver.sfdc_media_campaign | non_negative_budget | 35568 | 18 |
| cedip_febar_catalog.silver.sfdc_media_campaign | has_opportunity | 35576 | 10 |
| cedip_febar_catalog.silver.ad_delivery_daily | impressions_present | 1892856 | 0 |
| cedip_febar_catalog.silver.ad_delivery_daily | non_negative_spend | 1892856 | 0 |
| cedip_febar_catalog.silver.ad_delivery_daily | has_campaign | 1892856 | 0 |
| cedip_febar_catalog.silver.sfdc_account | valid_id | 840 | 0 |
| cedip_febar_catalog.silver.sfdc_account | known_tier | 840 | 0 |
| cedip_febar_catalog.silver.sfdc_contact | has_account | 2898 | 0 |
| cedip_febar_catalog.silver.sfdc_contact | valid_id | 2898 | 0 |
| cedip_febar_catalog.silver.sfdc_media_campaign | valid_stage | 35586 | 0 |
| cedip_febar_catalog.silver.sfdc_media_campaign | valid_id | 35586 | 0 |
| cedip_febar_catalog.silver.sfdc_media_campaign | flight_dates_ordered | 35586 | 0 |
| cedip_febar_catalog.silver.sfdc_media_campaign_stage_event | has_parent | 184104 | 0 |
| cedip_febar_catalog.silver.sfdc_media_campaign_stage_event | stage_field_only | 184104 | 0 |
| cedip_febar_catalog.silver.sfdc_opportunity_history | valid_id | 3380 | 0 |
| cedip_febar_catalog.silver.sfdc_opportunity_history | valid_stage | 3380 | 0 |
| cedip_febar_catalog.silver.sfdc_opportunity_history | positive_amount | 3380 | 0 |
| cedip_febar_catalog.silver.sfdc_task | has_related_record | 674008 | 0 |
| cedip_febar_catalog.silver.sfdc_task | valid_id | 674008 | 0 |
| cedip_febar_catalog.silver.sfdc_user | valid_id | 256 | 0 |

### Gold: headline commit realization by fiscal year (gold.fct_jbp_commitment)

```sql
SELECT fiscal_year, count(*) AS jbps, round(sum(committed_amount)/1e6,1) AS committed_m,
       round(sum(delivered_spend)/1e6,1) AS delivered_m, round(sum(delivered_spend)/sum(committed_amount),3) AS realization_to_date,
       round(sum(lost_budget)/1e6,1) AS lost_budget_m, round(sum(open_pipeline_budget)/1e6,1) AS open_pipeline_m
FROM gold.fct_jbp_commitment GROUP BY 1 ORDER BY 1
```

| fiscal_year | jbps | committed_m | delivered_m | realization_to_date | lost_budget_m | open_pipeline_m |
|---|---|---|---|---|---|---|
| FY25 | 312 | 1387.5 | 1130.9 | 0.815 | 194.5 | 0.0 |
| FY26 | 371 | 1669.2 | 1323.2 | 0.793 | 254.1 | 0.0 |
| FY27 | 415 | 2050.0 | 1166.6 | 0.569 | 288.1 | 385.4 |
