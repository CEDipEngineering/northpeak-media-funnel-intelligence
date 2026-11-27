# Executed notebook: 03_genai_enrich_notes (task genai, run 589117510085102)

# 03 · GenAI: turn seller call notes into structured funnel signals

Sellers write free-text notes on their calls and meetings (`Task.Description`). Few of them fill the CRM `Blocker__c` picklist. The blocker usually only shows up in the note.

This step runs `ai_query` (Databricks Foundation Model API, Claude Haiku 5.5) over **new notes only**. It extracts:
`blocker_category`, `sentiment`, `competitor_mentioned` and a one-line `summary`. The results feed the ML model (as features), the seller work queue and Genie.

```python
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
  model STRING, enriched_at TIMESTAMP)
COMMENT 'Seller call/meeting notes enriched by Claude via ai_query: blocker, sentiment, competitor, summary.'
TBLPROPERTIES (delta.enableChangeDataFeed = true)
""")
```

```python
new_notes = spark.sql("""
  SELECT t.Id AS note_id, t.WhatId AS campaign_id, t.OwnerId AS seller_id, t.CreatedDate AS note_created_at,
         t.Description AS note_text
  FROM silver.sfdc_task t
  LEFT ANTI JOIN gold.note_insights n ON n.note_id = t.Id
  WHERE t.Description IS NOT NULL
""")
if MAX_NOTES > 0:
    new_notes = new_notes.orderBy("note_created_at", ascending=False).limit(MAX_NOTES)
new_notes.createOrReplaceTempView("new_notes")
n_new = new_notes.count()
print(f"new notes to enrich: {n_new:,}")
```

**Output:**
```
new notes to enrich: 40,448
```

```python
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
                      "error"))
    parsed.write.mode("overwrite").saveAsTable("ops.note_insights_batch")
    errs = spark.table("ops.note_insights_batch").filter("error IS NOT NULL").count()
    spark.sql("""
      MERGE INTO gold.note_insights t
      USING (SELECT * EXCEPT (error) FROM ops.note_insights_batch WHERE error IS NULL) s ON t.note_id = s.note_id
      WHEN NOT MATCHED THEN INSERT *""")
    print(f"enriched {n_new - errs:,} notes in {time.time() - t0:,.0f}s ({errs} errors, retried next run)")
```

**Output:**
```
enriched 40,444 notes in 1,818s (4 errors, retried next run)
```

 ## What the model extracted

```python
display(spark.sql("""
  SELECT blocker_category, count(*) AS notes, round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct
  FROM gold.note_insights GROUP BY 1 ORDER BY notes DESC"""))
```

**Output:**

| blocker_category | notes | pct |
|---|---|---|
| None | 31249 | 77.3 |
| Measurement / Clean Room | 4078 | 10.1 |
| Competing Network | 2005 | 5.0 |
| Audience Approval | 837 | 2.1 |
| Budget Freeze | 721 | 1.8 |
| Creative Delays | 607 | 1.5 |
| Legal / IO Terms | 576 | 1.4 |
| Inventory Availability | 371 | 0.9 |

```python
display(spark.sql("""
  SELECT note_text, blocker_category, sentiment, competitor_mentioned, summary
  FROM gold.note_insights ORDER BY enriched_at DESC, note_id LIMIT 8"""))
```

**Output:**

| note_text | blocker_category | sentiment | competitor_mentioned | summary |
|---|---|---|---|---|
| In-person meeting with Leah (Shopper Marketing Manager). IO redlines in progress. Measurement is the sticking point: they want third-party verification of in-store lift. Slow to respond lately. Will loop in our measur... | Measurement / Clean Room | Neutral |  | Leah wants third-party verification of in-store lift; IO redlines in progress, measurement team looping in. |
| Emailed Tara the latest plan. IO countersigned; trafficking in progress. Tone was lukewarm. Next step: send revised plan by Friday. | None | Neutral |  | Plan emailed to Tara; IO countersigned and trafficking underway; tone lukewarm; revised plan due Friday. |
| Met with the Juniper Juice Co. brand team. Reviewed the proposal deck and forecasted reach. Follow-ups unanswered for a week. Scheduled a recap for next week. | None | Neutral |  | Juniper Juice Co. reviewed proposal and reach forecast; follow-ups unanswered, recap set next week. |
| Quick call with Leah. Presented the proposal at $674k across Sponsored Products. Slow to respond lately. Will loop in our measurement team. | None | Neutral |  | Proposed $674k Sponsored Products plan; advertiser slow to respond; measurement team to be looped in. |
| Call with Tara (Brand Manager). Campaign set up, waiting on go-live. Tone was lukewarm. Will loop in our measurement team. | None | Neutral |  | Campaign set up and awaiting go-live; Tara's tone lukewarm. Measurement team to be looped in. |
| Phone sync with Leah re: Juniper Always-On Search Sponsored Products FY25. IO countersigned; trafficking in progress. Spend approvals paused by their CFO office. Good energy on the call. Next step: confirm budget split. | Budget Freeze | Positive |  | Juniper search campaign IO countersigned and trafficking; CFO paused spend approvals; confirm budget split next. |
| Emailed Tara the latest plan. Reviewed plan options and audience segments. Slow to respond lately. Next step: send revised plan by Friday. | None | Neutral |  | Tara reviewed plan options and segments; responsiveness has slipped. Revised plan due Friday. |
| Follow-up email from Tara: Presented the proposal at $307k across In-Store Digital Screens. Following up Thursday. | None | Neutral |  | Tara received the $307k In-Store Digital Screens proposal; follow-up scheduled for Thursday. |

## Quality check against seller-tagged blockers
Where a seller did fill `Blocker__c`, does the AI's blocker read from the notes agree with it? Coverage gain: open campaigns where the AI found a blocker that the CRM field doesn't show.

```python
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
```

**Output:**

| tagged_campaigns_with_ai_read | agreement_pct | open_campaigns_blocker_only_in_notes | open_campaigns_blocker_tagged_in_crm |
|---|---|---|---|
| 1521 | 99.9 | 2519 | 1721 |
