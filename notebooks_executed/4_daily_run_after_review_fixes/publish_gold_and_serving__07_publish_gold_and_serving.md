# Executed notebook: 07_publish_gold_and_serving (task publish_gold_and_serving, run 382134767060151)

# 07 · Publish business tables, metric views and Lakebase serving tables

| Table | For | Governance |
|---|---|---|
| `gold.campaign_360` | Genie, analysts | region row filter |
| `gold.jbp_commit_forecast` | Genie, exec cockpit | region row filter |
| `gold.mv_commit_realization`, `gold.mv_campaign_funnel` | Genie, app KPIs: one definition of each KPI | inherits row filters |
| `serving.seller_work_queue`, `serving.jbp_commit_forecast`, `serving.funnel_summary`, `serving.seller_directory` | Lakebase synced tables, then the app | no seller grants; the app enforces the caller's regions, resolved from the same UC row filter |

Row filters are declared inside each `CREATE OR REPLACE TABLE`, so a governed table is never published unfiltered.

```python
dbutils.widgets.text("catalog", "cedip_febar_catalog")
CATALOG = dbutils.widgets.get("catalog")
spark.sql(f"USE CATALOG {CATALOG}")


def run(sql):
    spark.sql(sql)
    print("ok:", sql.strip().splitlines()[0][:120])
```

```python
delivery_ratio = spark.sql("""SELECT sum(delivered_spend) / sum(planned_budget) FROM gold.fct_campaign
                              WHERE status = 'Completed'""").first()[0]
print(f"historical delivery ratio (delivered / planned on completed campaigns): {delivery_ratio:.3f}")

run(f"""
CREATE OR REPLACE TABLE gold.campaign_360
WITH ROW FILTER ops.region_filter ON (sales_region)
COMMENT 'One row per media campaign with everything a seller or leader needs: stage, budget, delivery, activity recency, AI note insight (blocker, sentiment, summary), model risk score with drivers, revenue at risk and the recommended next action.'
AS WITH latest_note AS (
  SELECT campaign_id,
         max_by(summary, note_created_at) AS latest_note_summary,
         max_by(sentiment, note_created_at) AS latest_note_sentiment,
         max(note_created_at) AS latest_note_at,
         max_by(CASE WHEN blocker_category <> 'None' THEN blocker_category END,
                CASE WHEN blocker_category <> 'None' THEN note_created_at END) AS ai_blocker,
         max_by(competitor_mentioned, CASE WHEN competitor_mentioned IS NOT NULL THEN note_created_at END) AS ai_competitor_mentioned
  FROM gold.note_insights GROUP BY 1
)
SELECT c.*,
  n.ai_blocker, n.ai_competitor_mentioned, n.latest_note_summary, n.latest_note_sentiment, n.latest_note_at,
  r.p_advance, r.risk_score, r.risk_tier, r.driver_1, r.driver_2, r.driver_3, r.protective_factor, r.model_version,
  CASE WHEN c.status = 'Open' THEN round(c.planned_budget * coalesce(r.risk_score, 0), 2) ELSE 0 END AS revenue_at_risk,
  CASE WHEN c.status <> 'Open' THEN NULL
       WHEN n.ai_blocker = 'Measurement / Clean Room' THEN 'Book a 30-min measurement design session with NorthPeak Insights; offer the clean-room starter template.'
       WHEN n.ai_blocker = 'Creative Delays' THEN 'Offer NorthPeak Creative Studio to build from existing assets; propose a flight start that protects the end date.'
       WHEN n.ai_blocker = 'Budget Freeze' THEN 'Re-scope to always-on Sponsored Products at a lower floor; tie spend to the brand''s trade calendar.'
       WHEN n.ai_blocker = 'Legal / IO Terms' THEN 'Escalate to Deal Desk for pre-approved fallback clauses (payment terms, cancellation).'
       WHEN n.ai_blocker = 'Competing Network' THEN 'Counter with closed-loop ROAS proof from the last flight; request Deal Desk value-add.'
       WHEN n.ai_blocker = 'Audience Approval' THEN 'Share the pre-approved audience library and privacy brief with brand compliance.'
       WHEN n.ai_blocker = 'Inventory Availability' THEN 'Propose alternate placements or dates with equivalent forecast reach.'
       WHEN c.days_since_last_activity > 10 THEN 'Brand has gone quiet: schedule a check-in with the decision maker this week.'
       ELSE 'Keep momentum: confirm the next milestone date with the brand.' END AS recommended_action
FROM gold.fct_campaign c
LEFT JOIN latest_note n ON n.campaign_id = c.campaign_id
LEFT JOIN gold.campaign_risk_score r ON r.campaign_id = c.campaign_id
""")
```

**Output:**
```
historical delivery ratio (delivered / planned on completed campaigns): 0.933
ok: CREATE OR REPLACE TABLE gold.campaign_360
```

```python
run(f"""
CREATE OR REPLACE TABLE gold.jbp_commit_forecast
WITH ROW FILTER ops.region_filter ON (sales_region)
COMMENT 'One row per won JBP / incremental commitment: committed $, delivered to date, model-based forecast of delivered spend by commitment end, forecast realization %, leakage forecast and revenue at risk in open campaigns.'
AS WITH camp AS (
  SELECT jbp_id,
    sum(CASE WHEN status = 'Live' THEN greatest(planned_budget * {delivery_ratio} - delivered_spend, 0) ELSE 0 END) AS live_remaining,
    sum(CASE WHEN status = 'Open' THEN planned_budget * coalesce(p_advance, 0.6) * {delivery_ratio} ELSE 0 END) AS expected_from_open,
    sum(revenue_at_risk) AS revenue_at_risk_open,
    count_if(status = 'Open' AND risk_tier = 'High') AS high_risk_campaigns
  FROM gold.campaign_360 GROUP BY 1
)
SELECT j.*,
  coalesce(c.live_remaining, 0) AS live_remaining, coalesce(c.expected_from_open, 0) AS expected_from_open,
  coalesce(c.revenue_at_risk_open, 0) AS revenue_at_risk_open, coalesce(c.high_risk_campaigns, 0) AS high_risk_campaigns,
  CASE WHEN j.commitment_end < date(j.as_of) THEN j.delivered_spend
       ELSE j.delivered_spend + coalesce(c.live_remaining, 0) + coalesce(c.expected_from_open, 0) END AS forecast_delivered,
  round(CASE WHEN j.commitment_end < date(j.as_of) THEN j.delivered_spend
       ELSE j.delivered_spend + coalesce(c.live_remaining, 0) + coalesce(c.expected_from_open, 0) END / j.committed_amount, 4) AS forecast_realization,
  greatest(j.committed_amount - CASE WHEN j.commitment_end < date(j.as_of) THEN j.delivered_spend
       ELSE j.delivered_spend + coalesce(c.live_remaining, 0) + coalesce(c.expected_from_open, 0) END, 0) AS leakage_forecast,
  j.commitment_end < date(j.as_of) AS commitment_closed
FROM gold.fct_jbp_commitment j LEFT JOIN camp c ON c.jbp_id = j.jbp_id
""")
```

**Output:**
```
ok: CREATE OR REPLACE TABLE gold.jbp_commit_forecast
```

 ## Metric views: one definition of every KPI

```python
run(f"""
CREATE OR REPLACE VIEW gold.mv_commit_realization
WITH METRICS LANGUAGE YAML
COMMENT 'Commit realization KPIs for NorthPeak Media+ JBP commitments (actuals + model forecast).'
AS $$
version: 1.1
source: {CATALOG}.gold.jbp_commit_forecast
dimensions:
  - name: fiscal_year
    expr: fiscal_year
    comment: NorthPeak fiscal year (Feb-Jan), e.g. FY27 = Feb 2026 - Jan 2027
  - name: advertiser_name
    expr: advertiser_name
  - name: category
    expr: category
  - name: advertiser_tier
    expr: advertiser_tier
  - name: sales_region
    expr: sales_region
  - name: seller_name
    expr: seller_name
  - name: deal_type
    expr: deal_type
measures:
  - name: committed_amount
    expr: SUM(committed_amount)
    comment: Committed JBP dollars (won commitments)
  - name: delivered_spend
    expr: SUM(delivered_spend)
    comment: Media spend delivered to date (revenue)
  - name: forecast_delivered
    expr: SUM(forecast_delivered)
    comment: Delivered to date + live remaining + probability-weighted open campaigns
  - name: commit_realization
    expr: SUM(delivered_spend) / NULLIF(SUM(committed_amount), 0)
    comment: Delivered spend divided by committed dollars (actual to date)
  - name: forecast_realization
    expr: SUM(forecast_delivered) / NULLIF(SUM(committed_amount), 0)
    comment: Forecast delivered spend at commitment end divided by committed dollars
  - name: leakage_forecast
    expr: SUM(leakage_forecast)
    comment: Committed dollars forecast NOT to be delivered by commitment end
  - name: revenue_at_risk_open
    expr: SUM(revenue_at_risk_open)
    comment: Budget in open campaigns times model risk score (the recoverable part of leakage)
  - name: lost_budget
    expr: SUM(lost_budget)
  - name: unplanned_commitment
    expr: SUM(unplanned_commitment)
    comment: Committed dollars not yet planned into any active campaign
  - name: jbp_count
    expr: COUNT(1)
$$""")

run(f"""
CREATE OR REPLACE VIEW gold.mv_campaign_funnel
WITH METRICS LANGUAGE YAML
COMMENT 'Funnel conversion and velocity KPIs per campaign stage (C1 Brief -> C6 Live).'
AS $$
version: 1.1
source: {CATALOG}.gold.fct_campaign_stage
dimensions:
  - name: stage
    expr: stage
  - name: fiscal_year
    expr: fiscal_year
  - name: fiscal_quarter_entered
    expr: fiscal_quarter_entered
  - name: category
    expr: category
  - name: advertiser_tier
    expr: advertiser_tier
  - name: sales_region
    expr: sales_region
  - name: measurement_path
    expr: measurement_path
  - name: ad_product
    expr: ad_product
  - name: primary_competitor
    expr: primary_competitor
  - name: seller_name
    expr: seller_name
measures:
  - name: stage_entries
    expr: COUNT(1)
  - name: advanced
    expr: COUNT_IF(stage_outcome = 'Advanced')
  - name: lost
    expr: COUNT_IF(stage_outcome = 'Lost')
  - name: stage_conversion_rate
    expr: COUNT_IF(stage_outcome = 'Advanced') / NULLIF(COUNT_IF(stage_outcome IN ('Advanced', 'Lost')), 0)
    comment: Share of campaigns exiting the stage that advanced (vs. lost)
  - name: median_days_in_stage
    expr: MEDIAN(CASE WHEN stage_outcome <> 'Open' THEN days_in_stage END)
  - name: budget_entering_stage
    expr: SUM(planned_budget)
  - name: budget_lost_in_stage
    expr: SUM(CASE WHEN stage_outcome = 'Lost' THEN planned_budget ELSE 0 END)
$$""")
```

**Output:**
```
ok: CREATE OR REPLACE VIEW gold.mv_commit_realization
ok: CREATE OR REPLACE VIEW gold.mv_campaign_funnel
```

```python
# Sellers read governed gold objects table by table (no schema-wide SELECT, see 02_governance).
for t in ("campaign_360", "jbp_commit_forecast", "mv_commit_realization", "mv_campaign_funnel"):
    for g in [f"cedip_npm_sellers_{r}" for r in ("east", "central", "west", "canada")]:
        run(f"GRANT SELECT ON TABLE gold.{t} TO `{g}`")
```

**Output:**
```
ok: GRANT SELECT ON TABLE gold.campaign_360 TO `cedip_npm_sellers_east`
ok: GRANT SELECT ON TABLE gold.campaign_360 TO `cedip_npm_sellers_central`
ok: GRANT SELECT ON TABLE gold.campaign_360 TO `cedip_npm_sellers_west`
ok: GRANT SELECT ON TABLE gold.campaign_360 TO `cedip_npm_sellers_canada`
ok: GRANT SELECT ON TABLE gold.jbp_commit_forecast TO `cedip_npm_sellers_east`
ok: GRANT SELECT ON TABLE gold.jbp_commit_forecast TO `cedip_npm_sellers_central`
ok: GRANT SELECT ON TABLE gold.jbp_commit_forecast TO `cedip_npm_sellers_west`
ok: GRANT SELECT ON TABLE gold.jbp_commit_forecast TO `cedip_npm_sellers_canada`
ok: GRANT SELECT ON TABLE gold.mv_commit_realization TO `cedip_npm_sellers_east`
ok: GRANT SELECT ON TABLE gold.mv_commit_realization TO `cedip_npm_sellers_central`
ok: GRANT SELECT ON TABLE gold.mv_commit_realization TO `cedip_npm_sellers_west`
ok: GRANT SELECT ON TABLE gold.mv_commit_realization TO `cedip_npm_sellers_canada`
ok: GRANT SELECT ON TABLE gold.mv_campaign_funnel TO `cedip_npm_sellers_east`
ok: GRANT SELECT ON TABLE gold.mv_campaign_funnel TO `cedip_npm_sellers_central`
ok: GRANT SELECT ON TABLE gold.mv_campaign_funnel TO `cedip_npm_sellers_west`
ok: GRANT SELECT ON TABLE gold.mv_campaign_funnel TO `cedip_npm_sellers_canada`
```

 ## Serving tables for Lakebase (app)

```python
run("""
CREATE OR REPLACE TABLE serving.seller_work_queue
TBLPROPERTIES (delta.enableChangeDataFeed = true)
COMMENT 'Open campaigns ranked by revenue at risk per seller: the seller work queue served from Lakebase.'
AS SELECT campaign_id, campaign_name, jbp_id, jbp_name, advertiser_name, category, advertiser_tier, sales_region,
          seller_id, seller_name, stage, days_in_current_stage, ad_product, measurement_path, primary_competitor,
          CAST(planned_budget AS DOUBLE) AS planned_budget, flight_start, flight_end, seller_health, seller_tagged_blocker,
          days_since_last_activity, activities_14d, ai_blocker, latest_note_summary, latest_note_sentiment,
          p_advance, risk_score, risk_tier, driver_1, driver_2, driver_3, protective_factor,
          CAST(revenue_at_risk AS DOUBLE) AS revenue_at_risk, recommended_action,
          row_number() OVER (PARTITION BY seller_id ORDER BY revenue_at_risk DESC) AS seller_priority_rank,
          row_number() OVER (ORDER BY revenue_at_risk DESC) AS global_priority_rank,
          as_of
   FROM gold.campaign_360 WHERE status = 'Open'
""")
run("ALTER TABLE serving.seller_work_queue ALTER COLUMN campaign_id SET NOT NULL")
run("ALTER TABLE serving.seller_work_queue ADD CONSTRAINT pk_swq PRIMARY KEY (campaign_id)")

run("""
CREATE OR REPLACE TABLE serving.jbp_commit_forecast
TBLPROPERTIES (delta.enableChangeDataFeed = true)
COMMENT 'JBP commitment forecast for the exec cockpit (served from Lakebase).'
AS SELECT jbp_id, jbp_name, deal_type, fiscal_year, commitment_start, commitment_end, advertiser_name, category,
          advertiser_tier, sales_region, seller_name, CAST(committed_amount AS DOUBLE) AS committed_amount,
          CAST(delivered_spend AS DOUBLE) AS delivered_spend, CAST(forecast_delivered AS DOUBLE) AS forecast_delivered,
          forecast_realization, CAST(leakage_forecast AS DOUBLE) AS leakage_forecast,
          CAST(revenue_at_risk_open AS DOUBLE) AS revenue_at_risk_open, CAST(lost_budget AS DOUBLE) AS lost_budget,
          CAST(unplanned_commitment AS DOUBLE) AS unplanned_commitment, open_campaigns, high_risk_campaigns,
          campaigns, commitment_elapsed_pct, commitment_closed, as_of
   FROM gold.jbp_commit_forecast
""")
run("ALTER TABLE serving.jbp_commit_forecast ALTER COLUMN jbp_id SET NOT NULL")
run("ALTER TABLE serving.jbp_commit_forecast ADD CONSTRAINT pk_jcf PRIMARY KEY (jbp_id)")

run("""
CREATE OR REPLACE TABLE serving.funnel_summary
TBLPROPERTIES (delta.enableChangeDataFeed = true)
COMMENT 'Stage conversion and velocity by fiscal year, region and measurement path (exec cockpit funnel chart).'
AS SELECT concat_ws('|', fiscal_year, sales_region, measurement_path, stage) AS funnel_key, fiscal_year, sales_region,
          measurement_path, stage, stage_order, count(*) AS stage_entries,
          count_if(stage_outcome = 'Advanced') AS advanced, count_if(stage_outcome = 'Lost') AS lost,
          CAST(sum(planned_budget) AS DOUBLE) AS budget_entering,
          CAST(sum(CASE WHEN stage_outcome = 'Lost' THEN planned_budget ELSE 0 END) AS DOUBLE) AS budget_lost,
          percentile_approx(CASE WHEN stage_outcome <> 'Open' THEN days_in_stage END, 0.5) AS median_days_in_stage
   FROM gold.fct_campaign_stage GROUP BY ALL
""")
run("ALTER TABLE serving.funnel_summary ALTER COLUMN funnel_key SET NOT NULL")
run("ALTER TABLE serving.funnel_summary ADD CONSTRAINT pk_fs PRIMARY KEY (funnel_key)")

run("""
CREATE OR REPLACE TABLE serving.seller_directory
TBLPROPERTIES (delta.enableChangeDataFeed = true)
COMMENT 'Seller email -> region / manager, so the app can scope Lakebase reads to the signed-in user.'
AS SELECT seller_id, seller_name, lower(seller_email) AS seller_email, seller_title, sales_region, manager_name
   FROM gold.dim_seller
""")
run("ALTER TABLE serving.seller_directory ALTER COLUMN seller_id SET NOT NULL")
run("ALTER TABLE serving.seller_directory ADD CONSTRAINT pk_sd PRIMARY KEY (seller_id)")
```

**Output:**
```
ok: CREATE OR REPLACE TABLE serving.seller_work_queue
ok: ALTER TABLE serving.seller_work_queue ALTER COLUMN campaign_id SET NOT NULL
ok: ALTER TABLE serving.seller_work_queue ADD CONSTRAINT pk_swq PRIMARY KEY (campaign_id)
ok: CREATE OR REPLACE TABLE serving.jbp_commit_forecast
ok: ALTER TABLE serving.jbp_commit_forecast ALTER COLUMN jbp_id SET NOT NULL
ok: ALTER TABLE serving.jbp_commit_forecast ADD CONSTRAINT pk_jcf PRIMARY KEY (jbp_id)
ok: CREATE OR REPLACE TABLE serving.funnel_summary
ok: ALTER TABLE serving.funnel_summary ALTER COLUMN funnel_key SET NOT NULL
ok: ALTER TABLE serving.funnel_summary ADD CONSTRAINT pk_fs PRIMARY KEY (funnel_key)
ok: CREATE OR REPLACE TABLE serving.seller_directory
ok: ALTER TABLE serving.seller_directory ALTER COLUMN seller_id SET NOT NULL
ok: ALTER TABLE serving.seller_directory ADD CONSTRAINT pk_sd PRIMARY KEY (seller_id)
```

```python
display(spark.sql("""
SELECT fiscal_year, round(committed_amount / 1e6, 1) AS committed_m, round(delivered_spend / 1e6, 1) AS delivered_m,
       round(commit_realization, 3) AS realization_to_date, round(forecast_realization, 3) AS forecast_realization,
       round(leakage_forecast / 1e6, 1) AS leakage_forecast_m, round(revenue_at_risk_open / 1e6, 1) AS revenue_at_risk_m
FROM (SELECT fiscal_year, MEASURE(committed_amount) AS committed_amount, MEASURE(delivered_spend) AS delivered_spend,
             MEASURE(commit_realization) AS commit_realization, MEASURE(forecast_realization) AS forecast_realization,
             MEASURE(leakage_forecast) AS leakage_forecast, MEASURE(revenue_at_risk_open) AS revenue_at_risk_open
      FROM gold.mv_commit_realization GROUP BY fiscal_year) ORDER BY fiscal_year"""))
```

**Output:**

| fiscal_year | committed_m | delivered_m | realization_to_date | forecast_realization | leakage_forecast_m | revenue_at_risk_m |
|---|---|---|---|---|---|---|
| FY25 | 1387.5 | 1130.9 | 0.815 | 0.815 | 256.7 | 0.0 |
| FY26 | 1669.2 | 1323.2 | 0.793 | 0.793 | 346.0 | 0.0 |
| FY27 | 2050.0 | 1166.6 | 0.569 | 0.784 | 442.7 | 54.5 |

```python
display(spark.sql("""
SELECT stage, measurement_path, MEASURE(stage_entries) AS entries, round(MEASURE(stage_conversion_rate), 3) AS conversion,
       MEASURE(median_days_in_stage) AS median_days
FROM gold.mv_campaign_funnel WHERE stage LIKE 'C3%' GROUP BY ALL ORDER BY measurement_path"""))
```

**Output:**

| stage | measurement_path | entries | conversion | median_days |
|---|---|---|---|---|
| C3 - Proposal & Measurement | Clean Room Closed-Loop | 4923 | 0.845 | 31.0 |
| C3 - Proposal & Measurement | Incrementality Test | 2370 | 0.915 | 19.55 |
| C3 - Proposal & Measurement | Standard Reporting | 9713 | 0.943 | 13.7 |

```python
display(spark.sql("SELECT count(*) AS open_campaigns, round(sum(revenue_at_risk) / 1e6, 1) AS revenue_at_risk_m FROM serving.seller_work_queue"))
```

**Output:**

| open_campaigns | revenue_at_risk_m |
|---|---|
| 1364 | 54.5 |
