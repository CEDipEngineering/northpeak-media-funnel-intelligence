# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · GenAI: turn seller call notes into structured funnel signals
# MAGIC
# MAGIC Sellers write free-text notes on their calls and meetings (`Task.Description`). Few of them fill the CRM `Blocker__c` picklist. The blocker usually only shows up in the note.
# MAGIC
# MAGIC This step runs `ai_query` (Databricks Foundation Model API, Claude Haiku 5.5) over **new notes only**. It extracts:
# MAGIC `blocker_category`, `sentiment`, `competitor_mentioned` and a one-line `summary`. The results feed the ML model (as features), the seller work queue and Genie.

# COMMAND ----------

dbutils.widgets.text("catalog", "cedip_febar_catalog")
dbutils.widgets.text("model", "databricks-claude-haiku-5-5")
dbutils.widgets.text("max_notes", "0")  # 0 = all new notes
CATALOG, MODEL, MAX_NOTES = dbutils.widgets.get("catalog"), dbutils.widgets.get("model"), int(dbutils.widgets.get("max_notes"))
spark.sql(f"USE CATALOG {CATALOG}")

BLOCKERS = ["Measurement / Clean Room", "Creative Delays", "Budget Freeze", "Legal / IO Terms", "Competing Network",
            "Audience Approval", "Inventory Availability", "None"]
PROMPT = f"""You are a revenue operations analyst at NorthPeak Media+, the retail media network of NorthPeak Retail.
Read the seller's note about a media campaign with a CPG advertiser and classify it.
Respond with ONLY a minified JSON object (no prose, no code fences) with exactly these keys:
- blocker_category: the main issue blocking the campaign from progressing. One of: {", ".join(BLOCKERS)}.
  Routine progress (briefs, plans, proposals sent, IO redlines or signature in progress, trafficking, pacing updates) is NOT a blocker.
  Only pick a category when the note describes a specific obstacle; otherwise use None.
- sentiment: the advertiser's engagement in this interaction. One of: Positive, Neutral, Negative.
- competitor_mentioned: the competing retail media network named in the note (e.g. Amazon Ads, Walmart Connect), or None.
- summary: at most 15 words, written for a sales manager.
Note:
"""

spark.sql("""
CREATE TABLE IF NOT EXISTS gold.note_insights (
  note_id STRING COMMENT 'Salesforce Task Id of the note',
  campaign_id STRING COMMENT 'Media campaign the note is logged against',
  seller_id STRING, note_created_at TIMESTAMP, note_text STRING,
  blocker_category STRING COMMENT 'AI-extracted main blocker (Measurement / Clean Room, Creative Delays, Budget Freeze, Legal / IO Terms, Competing Network, Audience Approval, Inventory Availability, None)',
  sentiment STRING COMMENT 'AI-assessed advertiser engagement: Positive / Neutral / Negative',
  competitor_mentioned STRING COMMENT 'Competing retail media network named in the note, if any',
  summary STRING COMMENT 'AI one-line summary for managers',
  model STRING, enriched_at TIMESTAMP,
  sales_region STRING COMMENT 'Sales region of the campaign (row filter column)')
WITH ROW FILTER ops.region_filter ON (sales_region)
COMMENT 'Seller call/meeting notes enriched by Claude via ai_query: blocker, sentiment, competitor, summary. Rows filtered by sales region.'
TBLPROPERTIES (delta.enableChangeDataFeed = true)
""")

# Governance for tables created before the region column existed: add it, backfill it, attach the row filter.
if "sales_region" not in [f.name for f in spark.table("gold.note_insights").schema]:
    spark.sql("ALTER TABLE gold.note_insights ADD COLUMN sales_region STRING COMMENT 'Sales region of the campaign (row filter column)'")
spark.sql("""
  MERGE INTO gold.note_insights t
  USING (SELECT c.Id AS campaign_id, a.Sales_Region__c AS sales_region
         FROM silver.sfdc_media_campaign c JOIN silver.sfdc_account a ON c.Account__c = a.Id) s
  ON t.campaign_id = s.campaign_id
  WHEN MATCHED AND t.sales_region IS DISTINCT FROM s.sales_region THEN UPDATE SET t.sales_region = s.sales_region""")
spark.sql("ALTER TABLE gold.note_insights SET ROW FILTER ops.region_filter ON (sales_region)")
# Sellers read governed gold objects table by table (no schema-wide SELECT, see 02_governance).
for g in [f"cedip_npm_sellers_{r}" for r in ("east", "central", "west", "canada")]:
    spark.sql(f"GRANT SELECT ON TABLE gold.note_insights TO `{g}`")

# COMMAND ----------

new_notes = spark.sql("""
  SELECT t.Id AS note_id, t.WhatId AS campaign_id, t.OwnerId AS seller_id, t.CreatedDate AS note_created_at,
         t.Description AS note_text, a.Sales_Region__c AS sales_region
  FROM silver.sfdc_task t
  LEFT JOIN silver.sfdc_media_campaign c ON c.Id = t.WhatId
  LEFT JOIN silver.sfdc_account a ON a.Id = c.Account__c
  LEFT ANTI JOIN gold.note_insights n ON n.note_id = t.Id
  WHERE t.Description IS NOT NULL
""")
if MAX_NOTES > 0:
    new_notes = new_notes.orderBy("note_created_at", ascending=False).limit(MAX_NOTES)
new_notes.createOrReplaceTempView("new_notes")
n_new = new_notes.count()
print(f"new notes to enrich: {n_new:,}")

# COMMAND ----------

import time
from pyspark.sql import functions as F

if n_new:
    t0 = time.time()
    # Claude returns a compact JSON object (structured `responseFormat` is not available for this model),
    # parsed with from_json. Partitioned so the Foundation Model API calls run in parallel.
    spark.table("new_notes").repartition(96).createOrReplaceTempView("new_notes_p")
    enriched = spark.sql(f"""
      SELECT *, ai_query('{MODEL}', concat(:prompt, note_text),
                         modelParameters => named_struct('max_tokens', 1000), failOnError => false) AS resp
      FROM new_notes_p""", args={"prompt": PROMPT})
    schema = "blocker_category STRING, sentiment STRING, competitor_mentioned STRING, summary STRING"
    parsed = (enriched
              .withColumn("j", F.from_json(F.regexp_extract("resp.result", r"\{.*\}", 0), schema))
              .withColumn("error", F.coalesce(F.col("resp.errorMessage"),
                                              F.when(F.col("j.blocker_category").isNull(), F.lit("unparseable response"))))
              .select("note_id", "campaign_id", "seller_id", "note_created_at", "note_text",
                      F.when(F.col("j.blocker_category").isin(BLOCKERS), F.col("j.blocker_category")).otherwise(F.lit("None")).alias("blocker_category"),
                      F.initcap("j.sentiment").alias("sentiment"),
                      F.when(F.lower("j.competitor_mentioned").isin("none", "null", "", "n/a"), F.lit(None)).otherwise(F.col("j.competitor_mentioned")).alias("competitor_mentioned"),
                      F.col("j.summary").alias("summary"), F.lit(MODEL).alias("model"), F.current_timestamp().alias("enriched_at"),
                      "sales_region", "error"))
    parsed.write.mode("overwrite").saveAsTable("ops.note_insights_batch")
    errs = spark.table("ops.note_insights_batch").filter("error IS NOT NULL").count()
    spark.sql("""
      MERGE INTO gold.note_insights t
      USING (SELECT * EXCEPT (error) FROM ops.note_insights_batch WHERE error IS NULL) s ON t.note_id = s.note_id
      WHEN NOT MATCHED THEN INSERT *""")
    print(f"enriched {n_new - errs:,} notes in {time.time() - t0:,.0f}s ({errs} errors, retried next run)")

# COMMAND ----------

# MAGIC %md ## What the model extracted

# COMMAND ----------

display(spark.sql("""
  SELECT blocker_category, count(*) AS notes, round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct
  FROM gold.note_insights GROUP BY 1 ORDER BY notes DESC"""))

# COMMAND ----------

display(spark.sql("""
  SELECT note_text, blocker_category, sentiment, competitor_mentioned, summary
  FROM gold.note_insights ORDER BY enriched_at DESC, note_id LIMIT 8"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Quality check against seller-tagged blockers
# MAGIC Where a seller did fill `Blocker__c`, does the AI's blocker read from the notes agree with it? Coverage gain: open campaigns where the AI found a blocker that the CRM field doesn't show.

# COMMAND ----------

quality = spark.sql("""
WITH ai AS (
  SELECT campaign_id, blocker_category, count(*) AS n,
         row_number() OVER (PARTITION BY campaign_id ORDER BY count(*) DESC, max(note_created_at) DESC) AS rk
  FROM gold.note_insights WHERE blocker_category <> 'None' GROUP BY 1, 2
), top AS (SELECT campaign_id, blocker_category AS ai_blocker FROM ai WHERE rk = 1)
SELECT
  count_if(c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL) AS tagged_campaigns_with_ai_read,
  round(100 * avg(CASE WHEN c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL
                       THEN CAST(c.Blocker__c = t.ai_blocker AS INT) END), 1) AS agreement_pct,
  count_if(c.Stage__c LIKE 'C%' AND c.Stage__c NOT LIKE 'C6%' AND c.Blocker__c IS NULL AND t.ai_blocker IS NOT NULL) AS open_campaigns_blocker_only_in_notes,
  count_if(c.Stage__c LIKE 'C%' AND c.Stage__c NOT LIKE 'C6%' AND c.Blocker__c IS NOT NULL) AS open_campaigns_blocker_tagged_in_crm
FROM silver.sfdc_media_campaign c LEFT JOIN top t ON t.campaign_id = c.Id
""")
display(quality)
