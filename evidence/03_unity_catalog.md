# Unity Catalog: governance (row filters, masks, grants, tags, lineage)

_Collected 2026-11-27 16:25 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

### Policy functions

```sql
SHOW USER FUNCTIONS IN ops
```

| function |
|---|
| cedip_febar_catalog.ops.mask_email |
| cedip_febar_catalog.ops.mask_phone |
| cedip_febar_catalog.ops.region_filter |

### `ops.region_filter`

```
Function:      cedip_febar_catalog.ops.region_filter
Type:          SCALAR
Input:         row_region STRING
Returns:       BOOLEAN
Comment:       Row filter: leadership + data engineering see all regions; sellers see only their region(s) via ops.region_access.
Deterministic: true
Data Access:   READS SQL DATA
Configs:       runtime.databricks.sql.functions.counter_diff.enabled=true
               runtime.databricks.sql.functions.time_bucket.enabled=true
               spark.connect.cloudfetch.transparent.enabled=true
               spark.connect.cloudfetch.transparent.prefetchDepth=6
               spark.connect.inline.result.byteLimit.enabled=true
               spark.connect.qrc.transparent.enabled=false
               spark.connect.resultCachingShadowMode.billingMeter.enabled=true
               spark.connect.session.connectML.enabled=true
               spark.connect.session.connectML.mlCache.memoryControl.maxModelSize=268435456
               spark.connect.session.planCache.analyzedPlan.enabled=false
               spark.connect.session.planCompression.threshold=10485760
               spark.databricks.ai.adaptiveBatch.initialSize=4
               spark.databricks.ai.adaptiveBatch.maxRetries=30
               spark.databricks.ai.adaptiveBatch.partitionJitterEnabled=true
               spark.databricks.ai.adaptiveBatch.retriableInvokeStatusCodes=UNAVAILABLE,RESOURCE_EXHAUSTED,DEADLINE_EXCEEDED,ABORTED,CANCELLED
               spark.databricks.ai.adaptiveBatch.retryMaxDelayMs=120000
               spark.databricks.ai.grpc.sync.retriableStatusCodes=UNAVAILABLE,RESOURCE_EXHAUSTED,DEADLINE_EXCEEDED,ABORTED,CANCELLED
               spark.databricks.docingest.apdfl.sandbox.enabled=false
               spark.databricks.docingest.batchEval.size=8
               spark.databr
```

### `ops.mask_email`

```
Function:      cedip_febar_catalog.ops.mask_email
Type:          SCALAR
Input:         email STRING
Returns:       STRING
Comment:       Column mask: show brand contact email only to leadership and data engineering.
Deterministic: true
Data Access:   CONTAINS SQL
Configs:       runtime.databricks.sql.functions.counter_diff.enabled=true
               runtime.databricks.sql.functions.time_bucket.enabled=true
               spark.connect.cloudfetch.transparent.enabled=true
               spark.connect.cloudfetch.transparent.prefetchDepth=6
               spark.connect.inline.result.byteLimit.enabled=true
               spark.connect.qrc.transparent.enabled=false
               spark.connect.resultCachingShadowMode.billingMeter.enabled=true
               spark.connect.session.connectML.enabled=true
               spark.connect.session.connectML.mlCache.memoryControl.maxModelSize=268435456
               spark.connect.session.planCache.analyzedPlan.enabled=false
               spark.connect.session.planCompression.threshold=10485760
               spark.databricks.ai.adaptiveBatch.initialSize=4
               spark.databricks.ai.adaptiveBatch.maxRetries=30
               spark.databricks.ai.adaptiveBatch.partitionJitterEnabled=true
               spark.databricks.ai.adaptiveBatch.retriableInvokeStatusCodes=UNAVAILABLE,RESOURCE_EXHAUSTED,DEADLINE_EXCEEDED,ABORTED,CANCELLED
               spark.databricks.ai.adaptiveBatch.retryMaxDelayMs=120000
               spark.databricks.ai.grpc.sync.retriableStatusCodes=UNAVAILABLE,RESOURCE_EXHAUSTED,DEADLINE_EXCEEDED,ABORTED,CANCELLED
               spark.databricks.docingest.apdfl.sandbox.enabled=false
               spark.databricks.docingest.batchEval.size=8
               spark.databricks.docingest.contentElementTypes.excluded=
  
```

### Region access mapping (drives the row filter)

```sql
SELECT * FROM ops.region_access ORDER BY 2
```

| group_name | sales_region |
|---|---|
| cedip_npm_sellers_canada | Canada |
| cedip_npm_sellers_central | Central |
| cedip_npm_sellers_east | East |
| cedip_npm_sellers_west | West |

### Policies on `gold.fct_campaign` (DESCRIBE TABLE EXTENDED)

| col_name | data_type | comment |
|---|---|---|
| Owner | carlos.dip@databricks.com |  |
| Type | MATERIALIZED_VIEW |  |
| Comment | One row per media campaign: current stage, budget, flight, delivery to date, activity recency and outcome. |  |
| Owner | carlos.dip@databricks.com |  |
| Row Filter | `cedip_febar_catalog`.`ops`.`region_filter` ON (sales_region) |  |
| Last Refresh Type | RECOMPUTED |  |

### Policies on `gold.campaign_360` (DESCRIBE TABLE EXTENDED)

| col_name | data_type | comment |
|---|---|---|
| Type | MANAGED |  |
| Comment | One row per media campaign with everything a seller or leader needs: stage, budget, delivery, activity recency, AI note insight (blocker, sentiment, summary), model risk score with drivers, revenue at risk and the recommended next action. |  |
| Owner | carlos.dip@databricks.com |  |
| Row Filter | `cedip_febar_catalog`.`ops`.`region_filter` ON (sales_region) |  |

### Policies on `gold.jbp_commit_forecast` (DESCRIBE TABLE EXTENDED)

| col_name | data_type | comment |
|---|---|---|
| Type | MANAGED |  |
| Comment | One row per won JBP / incremental commitment: committed $, delivered to date, model-based forecast of delivered spend by commitment end, forecast realization %, leakage forecast and revenue at risk in open campaigns. |  |
| Owner | carlos.dip@databricks.com |  |
| Row Filter | `cedip_febar_catalog`.`ops`.`region_filter` ON (sales_region) |  |

### Policies on `gold.dim_contact` (DESCRIBE TABLE EXTENDED)

| col_name | data_type | comment |
|---|---|---|
| email | string | PII: brand contact email (masked) |
| phone | string | PII: brand contact phone (masked) |
| Owner | carlos.dip@databricks.com |  |
| Type | MATERIALIZED_VIEW |  |
| Comment | Brand-side contacts. Email and phone are PII and masked for non-privileged users. |  |
| Owner | carlos.dip@databricks.com |  |
| # Column Masks |  |  |
| Last Refresh Type | NO OPERATION |  |

### Grants on the gold schema

```sql
SHOW GRANTS ON SCHEMA gold
```

| Principal | ActionType | ObjectType | ObjectKey |
|---|---|---|---|
| guy.livni@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| rupesh.maharjan@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| cedip_npm_media_leadership | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_media_leadership | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_canada | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_east | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_west | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_central | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_data_engineering | ALL PRIVILEGES | CATALOG | cedip_febar_catalog |
| carlos.dip@databricks.com | ALL PRIVILEGES | CATALOG | cedip_febar_catalog |
| carlos.dip@databricks.com | MANAGE | CATALOG | cedip_febar_catalog |
| logan.rupert@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| evan.oneill@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| ali.karaouzene@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |

### Governed tags

```sql
SELECT schema_name, table_name, tag_name, tag_value FROM information_schema.table_tags
WHERE catalog_name = 'cedip_febar_catalog' ORDER BY 1, 2, 3
```

| schema_name | table_name | tag_name | tag_value |
|---|---|---|---|
| gold | dim_advertiser | domain | retail_media |
| gold | dim_contact | domain | retail_media |
| gold | dim_contact | pii | GENERAL |
| gold | dim_seller | domain | retail_media |
| gold | fct_campaign | domain | retail_media |
| gold | fct_campaign | row_filter | region |
| gold | fct_campaign | sensitivity | BUS.Proprietary |
| gold | fct_campaign_stage | domain | retail_media |
| gold | fct_campaign_stage | row_filter | region |
| gold | fct_campaign_stage | sensitivity | BUS.Proprietary |
| gold | fct_jbp_commitment | domain | retail_media |
| gold | fct_jbp_commitment | row_filter | region |
| gold | fct_jbp_commitment | sensitivity | BUS.Proprietary |
| gold | fct_jbp_pipeline | domain | retail_media |
| gold | fct_jbp_pipeline | row_filter | region |
| gold | fct_jbp_pipeline | sensitivity | BUS.Proprietary |
| silver | sfdc_contact | domain | retail_media |
| silver | sfdc_contact | pii | GENERAL |

### Column tags

```sql
SELECT schema_name, table_name, column_name, tag_name, tag_value FROM information_schema.column_tags
WHERE catalog_name = 'cedip_febar_catalog' ORDER BY 1, 2, 3
```

| schema_name | table_name | column_name | tag_name | tag_value |
|---|---|---|---|---|
| silver | sfdc_contact | Email | pii | EMAIL |
| silver | sfdc_contact | Phone | pii | PHONE |

### Masking check, as the builder (member of data engineering: sees clear values)

```sql
SELECT contact_id, email, phone FROM gold.dim_contact ORDER BY contact_id LIMIT 3
```

| contact_id | email | phone |
|---|---|---|
| 0035Hn00000UnTe2AR | tharris@juniperjuiceco.com | +1-772-474-7494 |
| 0035Hn00000UnTfj4r | lramirez@juniperjuiceco.com | +1-455-233-7406 |
| 0035Hn00000UnTgWc4 | psmith@elmsteadcosmetics.com | +1-622-997-6005 |

### Lineage (Unity Catalog lineage API): Salesforce extract → app serving table

**`cedip_febar_catalog.serving.seller_work_queue`**

- upstream tables: cedip_febar_catalog.gold.campaign_360
- downstream tables: cedip_febar_catalog.lakebase.seller_work_queue
- produced by notebooks: 3162428517476358

**`cedip_febar_catalog.gold.campaign_360`**

- upstream tables: cedip_febar_catalog.gold.campaign_risk_score, cedip_febar_catalog.gold.fct_campaign, cedip_febar_catalog.gold.note_insights
- downstream tables: cedip_febar_catalog.gold.jbp_commit_forecast, cedip_febar_catalog.serving.seller_work_queue
- produced by notebooks: 3162428517476358

**`cedip_febar_catalog.gold.fct_campaign`**

- upstream tables: cedip_febar_catalog.gold.dim_advertiser, cedip_febar_catalog.gold.dim_seller, cedip_febar_catalog.gold.fct_campaign_stage, cedip_febar_catalog.silver.ad_delivery_daily, cedip_febar_catalog.silver.sfdc_media_campaign, cedip_febar_catalog.silver.sfdc_opportunity_history, cedip_febar_catalog.silver.sfdc_task
- downstream tables: cedip_febar_catalog.gold.campaign_360, cedip_febar_catalog.gold.fct_jbp_commitment, cedip_febar_catalog.ml.campaign_snapshot_features
- produced by pipelines: 07de8288-a867-4d55-89bd-d5b5afe47f94

**`cedip_febar_catalog.silver.sfdc_media_campaign`**

- upstream tables: cedip_febar_catalog.bronze.sfdc_media_campaign
- downstream tables: cedip_febar_catalog.gold.data_freshness, cedip_febar_catalog.gold.fct_campaign, cedip_febar_catalog.gold.fct_campaign_stage, cedip_febar_catalog.gold.fct_jbp_commitment, cedip_febar_catalog.gold.note_insights
- produced by pipelines: 07de8288-a867-4d55-89bd-d5b5afe47f94

**`cedip_febar_catalog.bronze.sfdc_media_campaign`**

- upstream tables: -
- downstream tables: cedip_febar_catalog.silver.sfdc_media_campaign
- produced by pipelines: 07de8288-a867-4d55-89bd-d5b5afe47f94

### Row filter + mask proof: same SQL, two identities

- **Builder:** `carlos.dip@databricks.com` (member of `cedip_npm_media_leadership` + `cedip_npm_data_engineering`)
- **Seller:** service principal `cedip-npm-seller-east-sp` (`59f59d21-c238-47c2-a6c3-b698c8361f45`), member of `cedip_npm_sellers_east` only

#### Open campaigns by region (gold.campaign_360)

```sql
SELECT sales_region, count(*) AS open_campaigns, round(sum(revenue_at_risk)/1e6, 1) AS revenue_at_risk_m FROM gold.campaign_360 WHERE status = 'Open' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | open_campaigns | revenue_at_risk_m |
|---|---|---|
| Canada | 173 | 6.9 |
| Central | 344 | 14.8 |
| East | 491 | 18.9 |
| West | 356 | 13.9 |

**as East seller:**

| sales_region | open_campaigns | revenue_at_risk_m |
|---|---|---|
| East | 491 | 18.9 |

#### FY27 commitments by region (gold.jbp_commit_forecast)

```sql
SELECT sales_region, count(*) AS jbps, round(sum(committed_amount)/1e6, 1) AS committed_m FROM gold.jbp_commit_forecast WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | jbps | committed_m |
|---|---|---|
| Canada | 48 | 288.2 |
| Central | 111 | 551.4 |
| East | 144 | 703.5 |
| West | 112 | 506.8 |

**as East seller:**

| sales_region | jbps | committed_m |
|---|---|---|
| East | 144 | 703.5 |

#### Metric view inherits the filter (gold.mv_commit_realization)

```sql
SELECT sales_region, round(MEASURE(forecast_realization), 3) AS forecast_realization FROM gold.mv_commit_realization WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | forecast_realization |
|---|---|
| Canada | 0.769 |
| Central | 0.787 |
| East | 0.794 |
| West | 0.776 |

**as East seller:**

| sales_region | forecast_realization |
|---|---|
| East | 0.794 |

#### AI-enriched seller notes by region (gold.note_insights, also in the Genie space)

```sql
SELECT sales_region, count(*) AS notes, count_if(blocker_category <> 'None') AS notes_with_blocker FROM gold.note_insights GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | notes | notes_with_blocker |
|---|---|---|
|  | 8 | 0 |
| Canada | 5308 | 1176 |
| Central | 11179 | 2556 |
| East | 13861 | 3132 |
| West | 10198 | 2371 |

**as East seller:**

| sales_region | notes | notes_with_blocker |
|---|---|---|
| East | 13861 | 3132 |

#### Open FY28 negotiations by region (gold.fct_jbp_pipeline)

```sql
SELECT sales_region, count(*) AS open_deals, round(sum(amount)/1e6, 1) AS amount_m FROM gold.fct_jbp_pipeline GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | open_deals | amount_m |
|---|---|---|
| Canada | 48 | 329.1 |
| Central | 82 | 543.9 |
| East | 104 | 640.1 |
| West | 84 | 482.2 |

**as East seller:**

| sales_region | open_deals | amount_m |
|---|---|---|
| East | 104 | 640.1 |

#### Brand contact PII (gold.dim_contact): column masks

```sql
SELECT contact_id, first_name, email, phone FROM gold.dim_contact ORDER BY contact_id LIMIT 3
```

**as builder:**

| contact_id | first_name | email | phone |
|---|---|---|---|
| 0035Hn00000UnTe2AR | Tara | tharris@juniperjuiceco.com | +1-772-474-7494 |
| 0035Hn00000UnTfj4r | Leah | lramirez@juniperjuiceco.com | +1-455-233-7406 |
| 0035Hn00000UnTgWc4 | Patrick | psmith@elmsteadcosmetics.com | +1-622-997-6005 |

**as East seller:**

| contact_id | first_name | email | phone |
|---|---|---|---|
| 0035Hn00000UnTe2AR | Tara | t*****@juniperjuiceco.com | ***-***-7494 |
| 0035Hn00000UnTfj4r | Leah | l*****@juniperjuiceco.com | ***-***-7406 |
| 0035Hn00000UnTgWc4 | Patrick | p*****@elmsteadcosmetics.com | ***-***-6005 |

#### Ungoverned tables are not readable by sellers

| table | as builder | as East seller |
|---|---|---|
| `gold.campaign_risk_score` | 1,364 rows | denied (PERMISSION_DENIED) |
| `serving.seller_work_queue` | 1,364 rows | denied (PERMISSION_DENIED) |
| `silver.sfdc_task` | 337,004 rows | denied (PERMISSION_DENIED) |

#### Identity check (executed as the seller principal)

| identity | in_sellers_east | in_leadership |
|---|---|---|
| 59f59d21-c238-47c2-a6c3-b698c8361f45 | true | false |
