# Executed notebook: 06_score_campaigns (task score_campaigns, run 25583117255548)

# 06 · Score open campaigns with the champion model

Scores every open campaign as of today:
* **C1–C4.** `ml.campaign_advance_model@champion` gives P(IO signed within 60 days), with the top 3 SHAP risk drivers written in plain English.
* **C5 (IO signed, waiting to launch).** Historical launch rate, cut back when the notes flag creative delays.

Output: `gold.campaign_risk_score`.

```python
%pip install -q lightgbm==4.6.0 shap==0.48.0 "mlflow[databricks]>=3.1"
%restart_python
```

**Output:**
```
[43mNote: you may need to restart the kernel using %restart_python or dbutils.library.restartPython() to use updated packages.[0m
```

```python
dbutils.widgets.text("catalog", "cedip_febar_catalog")
CATALOG = dbutils.widgets.get("catalog")
MODEL_NAME = f"{CATALOG}.ml.campaign_advance_model"

import mlflow
import numpy as np
import pandas as pd
from mlflow import MlflowClient

mlflow.set_registry_uri("databricks-uc")
champ = MlflowClient().get_model_version_by_alias(MODEL_NAME, "champion")
model = mlflow.pyfunc.load_model(f"models:/{MODEL_NAME}@champion").unwrap_python_model()
print("champion version", champ.version)

feats = spark.table(f"{CATALOG}.ml.campaign_snapshot_features").filter("is_scoring").toPandas()
feats["log_budget"] = np.log1p(feats.planned_budget.astype(float))
p = model.predict(None, feats)
sv, X = model.explain(feats)
FEATURES = list(X.columns)
STAGE = {1: "C1 Brief", 2: "C2 Planning", 3: "C3 Proposal & Measurement", 4: "C4 IO Negotiation"}
```

**Output:**
```
Downloading artifacts:   0%|          | 0/11 [00:00<?, ?it/s]
```

**Output:**
```
champion version 3
```

**Output:**
```
/local_disk0/.ephemeral_nfs/envs/pythonEnv-f0a38703-abe7-4915-b248-4da81e29405b/lib/python3.12/site-packages/shap/explainers/_tree.py:583: UserWarning: LightGBM binary classifier with TreeExplainer shap values output has changed to a list of ndarray
  warnings.warn(
```

```python

def describe(f, r):
    v = r[f]
    if f == "days_in_stage":
        return f"{v:.0f} days in {STAGE[int(r.stage_order)]}"
    if f == "days_since_last_activity":
        return f"No seller activity for {v:.0f} days"
    if f in ("activities_14d", "activities_30d"):
        n, w = int(v), 14 if f.endswith('14d') else 30
        return f"No touchpoints in the last {w} days" if n == 0 else f"{n} touchpoint{'s' if n != 1 else ''} in the last {w} days"
    if f == "meetings_30d":
        return f"{int(v)} meetings with the brand in 30 days"
    if f == "measurement_path":
        early = int(r.stage_order) <= 3  # measurement design is settled by the end of C3
        return {"Clean Room Closed-Loop": "Clean-room closed-loop measurement not yet agreed" if early
                else "Clean-room closed-loop measurement (slower path)",
                "Incrementality Test": "Incrementality test design pending" if early
                else "Incrementality test measurement"}.get(v, "Standard reporting path")
    if f == "ai_latest_blocker":
        return f"Notes flag blocker: {v}" if v != "None" else "No blocker mentioned in notes"
    if f == "ai_blocker_notes":
        return f"{int(v)} notes mention a blocker"
    if f == "ai_negative_notes_30d":
        return f"{int(v)} negative-sentiment notes in 30 days"
    if f == "ai_last_sentiment":
        return f"Last interaction sentiment: {v}"
    if f in ("primary_competitor", "competitor_present", "ai_competitor_mentioned"):
        return f"Competing offer: {r.primary_competitor}" if r.primary_competitor != "None" else "Competitor mentioned in notes"
    if f == "seller_open_campaigns":
        return f"Seller is juggling {int(v)} open campaigns"
    if f == "advertiser_win_rate_hist":
        return f"Advertiser historical IO win rate {v:.0%}"
    if f == "advertiser_losses_hist":
        return f"Advertiser lost {int(v)} campaigns before"
    if f == "days_to_flight_start":
        return f"Flight starts in {int(v)} days" if v >= 0 else f"Planned flight start passed {abs(int(v))} days ago"
    if f == "days_to_quarter_end":
        return f"{int(v)} days to fiscal quarter end"
    if f == "stage_order":
        dtf = r.days_to_flight_start
        return (f"Still at {STAGE[int(v)]} with flight starting in {int(dtf)} days" if dtf >= 0
                else f"Still at {STAGE[int(v)]}, planned flight start already passed")
    if f == "campaign_age_days":
        return f"Brief opened {v:.0f} days ago"
    if f == "log_budget":
        return f"Budget ${r.planned_budget / 1000:,.0f}k"
    if f in ("category", "advertiser_tier", "ad_product", "sales_region"):
        return f"{v} {f.replace('_', ' ')}"
    if f == "seller_tenure_years":
        return f"Seller tenure {v:.1f} years"
    if f == "event_anchored":
        return "Event-anchored flight (fixed dates)" if v else "Flexible flight dates"
    return f.replace("_", " ")


rows = []
for i, r in feats.iterrows():
    contrib = sv[i]
    order = np.argsort(contrib)  # most negative = pushes toward stalling
    risk = [describe(FEATURES[j], r) for j in order[:3] if contrib[j] < 0]
    protect = [describe(FEATURES[j], r) for j in order[::-1][:1] if contrib[j] > 0]
    rows.append(dict(campaign_id=r.campaign_id, stage_order=int(r.stage_order), p_advance=float(p[i]),
                     driver_1=risk[0] if len(risk) > 0 else None, driver_2=risk[1] if len(risk) > 1 else None,
                     driver_3=risk[2] if len(risk) > 2 else None, protective_factor=protect[0] if protect else None))
scored = pd.DataFrame(rows)
```

 ### C5: signed but not live yet

```python
hist = spark.sql(f"""SELECT avg(CASE WHEN stage_outcome = 'Advanced' THEN 1.0 ELSE 0.0 END) AS r
                     FROM {CATALOG}.gold.fct_campaign_stage WHERE stage_order = 5 AND stage_outcome <> 'Open'""").first().r
hist = float(hist)
c5 = spark.sql(f"""
  SELECT c.campaign_id, c.days_in_current_stage, c.flight_start, c.creative_status,
         coalesce(n.blocker_category, 'None') AS blocker
  FROM {CATALOG}.gold.fct_campaign c
  LEFT JOIN (SELECT campaign_id, max_by(blocker_category, note_created_at) AS blocker_category
             FROM {CATALOG}.gold.note_insights WHERE blocker_category <> 'None' GROUP BY 1) n ON n.campaign_id = c.campaign_id
  WHERE c.stage = 'C5 - IO Signed'""").toPandas()
# Signed campaigns with a creative blocker go live less often: use the observed C5 rate for those campaigns.
hist_creative = spark.sql(f"""
  SELECT avg(CASE WHEN s.stage_outcome = 'Advanced' THEN 1.0 ELSE 0.0 END) AS r
  FROM {CATALOG}.gold.fct_campaign_stage s
  JOIN (SELECT DISTINCT campaign_id FROM {CATALOG}.gold.note_insights WHERE blocker_category = 'Creative Delays') n
    ON n.campaign_id = s.campaign_id
  WHERE s.stage_order = 5 AND s.stage_outcome <> 'Open'""").first().r
hist_creative = float(hist_creative) if hist_creative is not None else hist
print(f"C5 -> Live rate: all {hist:.3f}, with creative-delay notes {hist_creative:.3f}")
c5["p_advance"] = np.where(c5.blocker == "Creative Delays", hist_creative, hist)
c5["stage_order"] = 5
c5["driver_1"] = np.where(c5.blocker == "Creative Delays", "Notes flag creative delays before launch",
                          np.where(c5.creative_status != "Ready", f"Creative status not ready", None))
c5["driver_2"] = None
c5["driver_3"] = None
c5["protective_factor"] = "IO already signed"
scored = pd.concat([scored, c5[scored.columns]], ignore_index=True)
print(f"historical C5 -> live rate {hist:.3f}; scored {len(scored):,} open campaigns")
```

**Output:**
```
C5 -> Live rate: all 0.957, with creative-delay notes 0.977
historical C5 -> live rate 0.957; scored 1,364 open campaigns
```

```python
out = spark.createDataFrame(scored)
out.createOrReplaceTempView("scored")
spark.sql(f"""
CREATE OR REPLACE TABLE {CATALOG}.gold.campaign_risk_score
COMMENT 'Latest risk score for every open media campaign: probability to reach IO signed (C1-C4: champion LightGBM, 60-day horizon; C5: historical launch rate), risk tier and plain-English SHAP drivers.'
AS SELECT s.campaign_id, s.stage_order, round(s.p_advance, 4) AS p_advance, round(1 - s.p_advance, 4) AS risk_score,
          CASE WHEN 1 - s.p_advance >= 0.45 THEN 'High' WHEN 1 - s.p_advance >= 0.22 THEN 'Medium' ELSE 'Low' END AS risk_tier,
          s.driver_1, s.driver_2, s.driver_3, s.protective_factor,
          '{champ.version}' AS model_version, current_timestamp() AS scored_at
FROM scored s""")
display(spark.sql(f"""SELECT risk_tier, count(*) AS campaigns, round(avg(p_advance), 3) AS avg_p_advance
                      FROM {CATALOG}.gold.campaign_risk_score GROUP BY 1 ORDER BY 2 DESC"""))
```

**Output:**

| risk_tier | campaigns | avg_p_advance |
|---|---|---|
| Low | 986 | 0.928 |
| Medium | 258 | 0.689 |
| High | 120 | 0.406 |

```python
display(spark.sql(f"""SELECT r.campaign_id, c.campaign_name, c.stage, r.risk_score, r.driver_1, r.driver_2, r.driver_3
                      FROM {CATALOG}.gold.campaign_risk_score r JOIN {CATALOG}.gold.fct_campaign c USING (campaign_id)
                      ORDER BY r.risk_score * c.planned_budget DESC LIMIT 10"""))
```

**Output:**

| campaign_id | campaign_name | stage | risk_score | driver_1 | driver_2 | driver_3 |
|---|---|---|---|---|---|---|
| a1N5Hn00000UnpKjs3 | Red Back-To-School Onsite Display FY27 | C2 - Planning | 0.5628 | Still at C2 Planning with flight starting in 33 days | Clean-room closed-loop measurement not yet agreed | Beer, Wine & Spirits category |
| a1N5Hn00000UnUOnG7 | Juniper Canada Day Sponsored Products FY27 | C2 - Planning | 0.5332 | Clean-room closed-loop measurement not yet agreed | Still at C2 Planning with flight starting in 24 days | Brief opened 26 days ago |
| a1N5Hn00000Uo4dC7E | Lakeshore Always-On Search Sponsored Products FY27 | C3 - Proposal & Measurement | 0.4236 | Clean-room closed-loop measurement not yet agreed | Brief opened 63 days ago | Beer, Wine & Spirits category |
| a1N5Hn00000Unp6nqs | Red Always-On Search In-Store Digital Screens FY27 | C3 - Proposal & Measurement | 0.3195 | Clean-room closed-loop measurement not yet agreed | Brief opened 64 days ago | Beer, Wine & Spirits category |
| a1N5Hn00000UpwKfMG | Rosewood Mother's Day Sponsored Products FY27 | C2 - Planning | 0.6822 | Still at C2 Planning with flight starting in 11 days | Clean-room closed-loop measurement not yet agreed | Brief opened 30 days ago |
| a1N5Hn00000UpTj7Uc | Brightwater Holiday Sponsored Products FY27 | C1 - Brief Received | 0.5145 | Still at C1 Brief with flight starting in 44 days | Clean-room closed-loop measurement not yet agreed | No touchpoints in the last 30 days |
| a1N5Hn00000UocB6QS | Sweetwater New Year Wellness Connected TV FY27 | C3 - Proposal & Measurement | 0.4004 | Clean-room closed-loop measurement not yet agreed | Brief opened 75 days ago | Health & Wellness category |
| a1N5Hn00000UoQNhS3 | Sweetwater Spring Refresh Onsite Display FY27 | C2 - Planning | 0.2698 | Brief opened 54 days ago | Still at C2 Planning with flight starting in 27 days | Last interaction sentiment: Neutral |
| a1N5Hn00000UnaWjoE | Elmstead New Year Wellness Connected TV FY27 | C2 - Planning | 0.2199 | Clean-room closed-loop measurement not yet agreed | Still at C2 Planning with flight starting in 33 days | Last interaction sentiment: Neutral |
| a1N5Hn00000UpZTuMX | Larkspur New Product Launch Sponsored Products FY27 | C3 - Proposal & Measurement | 0.8531 | Brief opened 83 days ago | Clean-room closed-loop measurement not yet agreed | 54 days in C3 Proposal & Measurement |
