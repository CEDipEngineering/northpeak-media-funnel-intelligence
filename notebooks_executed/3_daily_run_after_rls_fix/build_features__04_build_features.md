# Executed notebook: 04_build_features (task build_features, run 330961943551340)

# 04 · Point-in-time features for the campaign advance model

**Question the model answers.** For a campaign that is still pre-IO (C1–C4), will it reach **C5 IO Signed within 60 days**?

We rebuild what a seller could have known at each weekly snapshot, using only stage history, activities and AI note
insights timestamped **before** that snapshot. This stops future information leaking into training, which is the most common
flaw in funnel models. The last snapshot is "now" and is the scoring set.

```python
dbutils.widgets.text("catalog", "cedip_febar_catalog")
CATALOG = dbutils.widgets.get("catalog")
spark.sql(f"USE CATALOG {CATALOG}")
as_of = spark.sql("SELECT max(SystemModstamp) FROM silver.sfdc_media_campaign").first()[0]
print("data as of", as_of)
```

**Output:**
```
data as of 2026-11-27 23:59:59
```

```python
spark.sql(f"""
CREATE OR REPLACE TEMP VIEW snapshots AS
SELECT timestamp(d) AS snapshot_ts, false AS is_scoring
FROM (SELECT explode(sequence(DATE'2024-03-04', date(TIMESTAMP'{as_of}') - INTERVAL 1 DAY, INTERVAL 7 DAYS)) AS d)
UNION ALL SELECT TIMESTAMP'{as_of}', true
""")

spark.sql("""
CREATE OR REPLACE TEMP VIEW stage_iv AS
SELECT s.campaign_id, s.stage_order, s.entered_at, s.exited_at, s.next_stage, s.seller_id, s.advertiser_id
FROM gold.fct_campaign_stage s
""")

# outcome timestamps per campaign, used for labels and advertiser history
spark.sql("""
CREATE OR REPLACE TEMP VIEW campaign_outcome AS
SELECT campaign_id, advertiser_id,
       min(CASE WHEN stage_order = 5 THEN entered_at END) AS io_signed_at,
       min(CASE WHEN next_stage = 'Lost' THEN exited_at END) AS lost_at
FROM stage_iv GROUP BY 1, 2
""")

features = spark.sql(f"""
WITH open_pre_io AS (           -- campaign x snapshot rows: campaign sitting in C1..C4 at the snapshot
  SELECT n.snapshot_ts, n.is_scoring, i.campaign_id, i.stage_order, i.entered_at, i.seller_id, i.advertiser_id
  FROM snapshots n JOIN stage_iv i
    ON i.entered_at <= n.snapshot_ts AND (i.exited_at > n.snapshot_ts OR i.exited_at IS NULL)
  WHERE i.stage_order BETWEEN 1 AND 4
),
seller_load AS (                -- how many C1..C5 campaigns the seller is juggling at the snapshot
  SELECT n.snapshot_ts, i.seller_id, count(DISTINCT i.campaign_id) AS seller_open_campaigns
  FROM snapshots n JOIN stage_iv i
    ON i.entered_at <= n.snapshot_ts AND (i.exited_at > n.snapshot_ts OR i.exited_at IS NULL)
  WHERE i.stage_order BETWEEN 1 AND 5 GROUP BY 1, 2
),
acts AS (
  SELECT o.snapshot_ts, o.campaign_id,
         count_if(t.CreatedDate > o.snapshot_ts - INTERVAL 14 DAYS) AS activities_14d,
         count_if(t.CreatedDate > o.snapshot_ts - INTERVAL 30 DAYS) AS activities_30d,
         count_if(t.Type = 'Meeting' AND t.CreatedDate > o.snapshot_ts - INTERVAL 30 DAYS) AS meetings_30d,
         max(t.CreatedDate) AS last_activity_at
  FROM open_pre_io o JOIN silver.sfdc_task t ON t.WhatId = o.campaign_id AND t.CreatedDate <= o.snapshot_ts
  GROUP BY 1, 2
),
notes AS (
  SELECT o.snapshot_ts, o.campaign_id,
         max_by(CASE WHEN n.blocker_category <> 'None' THEN n.blocker_category END,
                CASE WHEN n.blocker_category <> 'None' THEN n.note_created_at END) AS ai_latest_blocker,
         count_if(n.blocker_category <> 'None') AS ai_blocker_notes,
         count_if(n.sentiment = 'Negative' AND n.note_created_at > o.snapshot_ts - INTERVAL 30 DAYS) AS ai_negative_notes_30d,
         max_by(n.sentiment, n.note_created_at) AS ai_last_sentiment,
         max(CASE WHEN n.competitor_mentioned IS NOT NULL THEN 1 ELSE 0 END) AS ai_competitor_mentioned
  FROM open_pre_io o JOIN gold.note_insights n ON n.campaign_id = o.campaign_id AND n.note_created_at <= o.snapshot_ts
  GROUP BY 1, 2
),
adv_hist AS (                   -- advertiser track record known at the snapshot (smoothed win rate)
  SELECT o.snapshot_ts, o.campaign_id,
         (count_if(h.io_signed_at <= o.snapshot_ts) + 4.0) /
         (count_if(h.io_signed_at <= o.snapshot_ts) + count_if(h.lost_at <= o.snapshot_ts) + 5.0) AS advertiser_win_rate_hist,
         count_if(h.lost_at <= o.snapshot_ts) AS advertiser_losses_hist
  FROM open_pre_io o JOIN campaign_outcome h ON h.advertiser_id = o.advertiser_id AND h.campaign_id <> o.campaign_id
  GROUP BY 1, 2
)
SELECT
  o.snapshot_ts, o.is_scoring, o.campaign_id, c.campaign_name, c.jbp_id, c.advertiser_name, c.seller_id, c.seller_name,
  c.sales_region, c.category, c.advertiser_tier, c.ad_product, c.measurement_path, c.primary_competitor,
  CAST(c.primary_competitor <> 'None' AS INT) AS competitor_present, CAST(c.event_anchored AS INT) AS event_anchored,
  CAST(c.is_replacement AS INT) AS is_replacement, CAST(c.planned_budget AS DOUBLE) AS planned_budget,
  o.stage_order,
  round((unix_timestamp(o.snapshot_ts) - unix_timestamp(o.entered_at)) / 86400, 2) AS days_in_stage,
  round((unix_timestamp(o.snapshot_ts) - unix_timestamp(c.created_at)) / 86400, 2) AS campaign_age_days,
  datediff(c.flight_start, o.snapshot_ts) AS days_to_flight_start,
  datediff(last_day(add_months(o.snapshot_ts, 2 - ((month(o.snapshot_ts) + 10) % 12) % 3)), o.snapshot_ts) AS days_to_quarter_end,
  coalesce(a.activities_14d, 0) AS activities_14d, coalesce(a.activities_30d, 0) AS activities_30d,
  coalesce(a.meetings_30d, 0) AS meetings_30d,
  round((unix_timestamp(o.snapshot_ts) - unix_timestamp(coalesce(a.last_activity_at, c.created_at))) / 86400, 2) AS days_since_last_activity,
  coalesce(n.ai_latest_blocker, 'None') AS ai_latest_blocker, coalesce(n.ai_blocker_notes, 0) AS ai_blocker_notes,
  coalesce(n.ai_negative_notes_30d, 0) AS ai_negative_notes_30d, coalesce(n.ai_last_sentiment, 'Unknown') AS ai_last_sentiment,
  coalesce(n.ai_competitor_mentioned, 0) AS ai_competitor_mentioned,
  coalesce(sl.seller_open_campaigns, 0) AS seller_open_campaigns, s.tenure_years AS seller_tenure_years,
  coalesce(h.advertiser_win_rate_hist, 0.8) AS advertiser_win_rate_hist, coalesce(h.advertiser_losses_hist, 0) AS advertiser_losses_hist,
  -- label: reached IO Signed within 60 days of the snapshot
  coalesce(CAST(co.io_signed_at > o.snapshot_ts AND co.io_signed_at <= o.snapshot_ts + INTERVAL 60 DAYS AS INT), 0) AS label_advance_60d,
  (o.snapshot_ts + INTERVAL 60 DAYS <= TIMESTAMP'{as_of}') AS label_available,
  co.lost_at, co.io_signed_at
FROM open_pre_io o
JOIN gold.fct_campaign c ON c.campaign_id = o.campaign_id
LEFT JOIN gold.dim_seller s ON s.seller_id = o.seller_id
LEFT JOIN acts a ON a.snapshot_ts = o.snapshot_ts AND a.campaign_id = o.campaign_id
LEFT JOIN notes n ON n.snapshot_ts = o.snapshot_ts AND n.campaign_id = o.campaign_id
LEFT JOIN seller_load sl ON sl.snapshot_ts = o.snapshot_ts AND sl.seller_id = o.seller_id
LEFT JOIN adv_hist h ON h.snapshot_ts = o.snapshot_ts AND h.campaign_id = o.campaign_id
LEFT JOIN campaign_outcome co ON co.campaign_id = o.campaign_id
""")
(features.write.mode("overwrite").option("overwriteSchema", "true")
 .saveAsTable("ml.campaign_snapshot_features"))
spark.sql("""COMMENT ON TABLE ml.campaign_snapshot_features IS
 'Weekly point-in-time snapshots of pre-IO media campaigns (C1-C4) with features known at the snapshot and the label: reached IO Signed within 60 days. is_scoring = latest snapshot (today).'""")
```

```python
display(spark.sql("""
SELECT is_scoring, label_available, count(*) AS rows, count(DISTINCT campaign_id) AS campaigns,
       count(DISTINCT snapshot_ts) AS snapshots, round(avg(label_advance_60d), 3) AS advance_rate
FROM ml.campaign_snapshot_features GROUP BY 1, 2 ORDER BY 1, 2"""))
```

**Output:**

| is_scoring | label_available | rows | campaigns | snapshots | advance_rate |
|---|---|---|---|---|---|
| False | False | 10697 | 2372 | 8 | 0.478 |
| False | True | 105945 | 16061 | 135 | 0.766 |
| True | False | 865 | 865 | 1 | 0.0 |

```python
display(spark.sql("""
SELECT measurement_path, ai_latest_blocker <> 'None' AS ai_blocker_seen, count(*) AS rows,
       round(avg(label_advance_60d), 3) AS advance_rate_60d
FROM ml.campaign_snapshot_features WHERE label_available GROUP BY 1, 2 ORDER BY 1, 2"""))
```

**Output:**

| measurement_path | ai_blocker_seen | rows | advance_rate_60d |
|---|---|---|---|
| Clean Room Closed-Loop | False | 31144 | 0.645 |
| Clean Room Closed-Loop | True | 6444 | 0.608 |
| Incrementality Test | False | 13835 | 0.79 |
| Incrementality Test | True | 1132 | 0.801 |
| Standard Reporting | False | 49999 | 0.847 |
| Standard Reporting | True | 3391 | 0.858 |
