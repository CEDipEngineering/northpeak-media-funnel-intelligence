# Executed notebook: 05_train_model (task train_model, run 1084541784873164)

# 05 · Train the campaign advance model (MLflow + Unity Catalog)

* **Target.** A pre-IO campaign reaches IO Signed within 60 days (1) or stalls / is lost (0).
* **Split.** By time, never randomly. Train on snapshots up to Aug 2025, validate Sep–Dec 2025, test from Jan 2026 to the last labelled snapshot.
* **Candidates.** Logistic regression baseline vs. LightGBM. The champion is registered in UC as `ml.campaign_advance_model@champion`.
* **Back-test.** If sellers had worked the weekly top-risk list, how much of the budget that was eventually lost would have been flagged in time?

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

import json

import lightgbm as lgb
import mlflow
import numpy as np
import pandas as pd
import shap
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

mlflow.set_registry_uri("databricks-uc")
user = spark.sql("SELECT current_user()").first()[0]
mlflow.set_experiment(f"/Users/{user}/npm_campaign_advance_model")

CATEGORICAL = ["sales_region", "category", "advertiser_tier", "ad_product", "measurement_path", "primary_competitor",
               "ai_latest_blocker", "ai_last_sentiment"]
NUMERIC = ["stage_order", "days_in_stage", "campaign_age_days", "days_to_flight_start", "days_to_quarter_end",
           "activities_14d", "activities_30d", "meetings_30d", "days_since_last_activity", "ai_blocker_notes",
           "ai_negative_notes_30d", "ai_competitor_mentioned", "seller_open_campaigns", "seller_tenure_years",
           "advertiser_win_rate_hist", "advertiser_losses_hist", "competitor_present", "event_anchored",
           "is_replacement", "log_budget"]
FEATURES = CATEGORICAL + NUMERIC

df = spark.table(f"{CATALOG}.ml.campaign_snapshot_features").filter("label_available AND NOT is_scoring").toPandas()
df["log_budget"] = np.log1p(df.planned_budget.astype(float))
df[NUMERIC] = df[NUMERIC].astype("float64")
for c in CATEGORICAL:
    df[c] = df[c].astype("category")
df["snapshot_ts"] = pd.to_datetime(df.snapshot_ts)
train = df[df.snapshot_ts < "2025-09-01"]
valid = df[(df.snapshot_ts >= "2025-09-01") & (df.snapshot_ts < "2026-01-01")]
test = df[df.snapshot_ts >= "2026-01-01"]
print({k: (len(v), round(v.label_advance_60d.mean(), 3)) for k, v in dict(train=train, valid=valid, test=test).items()})
```

**Output:**
```
[1;38;5;208mIf you are using MLflow Tracing, you can migrate your traces to Unity Catalog for unlimited storage, fine-grained access controls, and queryability from notebooks, SQL, and dashboards. [94mLearn more: https://docs.databricks.com/aws/en/mlflow3/genai/tracing/migrate-traces-to-uc[0m
```

**Output:**
```
{'train': (51261, np.float64(0.788)), 'valid': (14352, np.float64(0.774)), 'test': (40332, np.float64(0.733))}
```

```python

def evaluate(y, p):
    order = np.argsort(p)  # lowest advance probability = highest risk
    k = max(int(len(p) * 0.1), 1)
    top_risk = np.asarray(y)[order[:k]]
    base_stall = 1 - np.mean(y)
    return {"roc_auc": roc_auc_score(y, p), "pr_auc_stall": average_precision_score(1 - np.asarray(y), 1 - p),
            "brier": brier_score_loss(y, p), "stall_rate_top_decile": float(1 - top_risk.mean()),
            "stall_rate_overall": float(base_stall), "top_decile_lift": float((1 - top_risk.mean()) / base_stall)}


class CampaignAdvanceModel(mlflow.pyfunc.PythonModel):
    """LightGBM wrapper: accepts plain strings for categoricals, returns P(advance to IO within 60d); explain() gives SHAP."""

    def __init__(self, clf, categories):
        self.clf, self.categories = clf, categories

    def _prep(self, df):
        df = df[FEATURES].copy()
        for c, cats in self.categories.items():
            df[c] = pd.Categorical(df[c].astype(str), categories=cats)
        return df.astype({c: "float64" for c in NUMERIC})

    def predict(self, context, model_input, params=None):
        return self.clf.predict_proba(self._prep(model_input))[:, 1]

    def explain(self, df):
        import shap
        X = self._prep(df)
        sv = shap.TreeExplainer(self.clf.booster_).shap_values(X)
        return (sv[1] if isinstance(sv, list) else sv), X


results = {}
with mlflow.start_run(run_name="logreg_baseline") as run_lr:
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL), ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUMERIC)])
    lr = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000, C=0.5))])
    Xtr = train[FEATURES].astype({c: str for c in CATEGORICAL})
    lr.fit(Xtr, train.label_advance_60d)
    p_lr = lr.predict_proba(test[FEATURES].astype({c: str for c in CATEGORICAL}))[:, 1]
    results["logreg"] = evaluate(test.label_advance_60d, p_lr)
    mlflow.log_params({"model": "logistic_regression", "C": 0.5})
    mlflow.log_metrics({f"test_{k}": v for k, v in results["logreg"].items()})

with mlflow.start_run(run_name="lightgbm") as run_gbm:
    params = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=80, feature_fraction=0.8,
                  bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, seed=7)
    dtr = lgb.Dataset(train[FEATURES], train.label_advance_60d, categorical_feature=CATEGORICAL)
    dva = lgb.Dataset(valid[FEATURES], valid.label_advance_60d, categorical_feature=CATEGORICAL, reference=dtr)
    booster = lgb.train(params, dtr, num_boost_round=3000, valid_sets=[dva],
                        callbacks=[lgb.early_stopping(100, verbose=False), lgb.log_evaluation(0)])
    p_gbm = booster.predict(test[FEATURES], num_iteration=booster.best_iteration)
    results["lightgbm"] = evaluate(test.label_advance_60d, p_gbm)
    mlflow.log_params({**params, "best_iteration": booster.best_iteration, "model": "lightgbm"})
    mlflow.log_metrics({f"test_{k}": v for k, v in results["lightgbm"].items()})
    mlflow.log_metrics({f"valid_roc_auc": roc_auc_score(valid.label_advance_60d,
                                                        booster.predict(valid[FEATURES], num_iteration=booster.best_iteration))})

    clf = lgb.LGBMClassifier(**{k: v for k, v in params.items() if k not in ("objective",)}, n_estimators=booster.best_iteration)
    full = pd.concat([train, valid])
    clf.fit(full[FEATURES], full.label_advance_60d, categorical_feature=CATEGORICAL)
    categories = {c: list(full[c].cat.categories) for c in CATEGORICAL}
    wrapped = CampaignAdvanceModel(clf, categories)
    sample = test[FEATURES].head(200).astype({c: str for c in CATEGORICAL})
    sig = infer_signature(sample, wrapped.predict(None, sample))
    info = mlflow.pyfunc.log_model(name="model", python_model=wrapped, signature=sig, input_example=sample.head(3),
                                   registered_model_name=MODEL_NAME,
                                   pip_requirements=["lightgbm==4.6.0", "shap==0.48.0", "scikit-learn", "pandas", "numpy"])
    imp = pd.DataFrame({"feature": FEATURES, "gain": booster.feature_importance("gain")}).sort_values("gain", ascending=False)
    imp["gain_pct"] = (100 * imp.gain / imp.gain.sum()).round(1)
    mlflow.log_table(imp, "feature_importance.json")
    expl = shap.TreeExplainer(booster)
    sv = expl.shap_values(test[FEATURES].sample(4000, random_state=1))
    sv = sv[1] if isinstance(sv, list) else sv
    shap_imp = pd.DataFrame({"feature": FEATURES, "mean_abs_shap": np.abs(sv).mean(axis=0)}).sort_values("mean_abs_shap", ascending=False)

res = pd.DataFrame(results).T.round(4)
display(res.reset_index().rename(columns={"index": "model"}))
```

**Output:**
```
/local_disk0/.ephemeral_nfs/envs/pythonEnv-22fc6a14-3a8f-476f-a860-7b0136620ac1/lib/python3.12/site-packages/mlflow/pyfunc/utils/data_validation.py:187: UserWarning: [33mAdd type hints to the `predict` method to enable data validation and automatic signature inference during model logging. Check https://mlflow.org/docs/latest/model/python_model.html#type-hint-usage-in-pythonmodel for more details.[0m
  color_warning(
🔗 View Logged Model at: https://fe-sandbox-cedip-febar.cloud.databricks.com/ml/experiments/1297085331228580/models/m-3176c5d6790e4a62a4eb3db972eefad4?o=7474650286343990
2026/11/27 16:17:45 INFO mlflow.pyfunc: Validating input example against model signature
Registered model 'cedip_febar_catalog.ml.campaign_advance_model' already exists. Creating a new version of this model...
```

**Output:**
```
Uploading artifacts:   0%|          | 0/11 [00:00<?, ?it/s]
```

**Output:**
```
🔗 Created version '3' of model 'cedip_febar_catalog.ml.campaign_advance_model': https://fe-sandbox-cedip-febar.cloud.databricks.com/explore/data/models/cedip_febar_catalog/ml/campaign_advance_model/version/3?o=7474650286343990
/local_disk0/.ephemeral_nfs/envs/pythonEnv-22fc6a14-3a8f-476f-a860-7b0136620ac1/lib/python3.12/site-packages/shap/explainers/_tree.py:583: UserWarning: LightGBM binary classifier with TreeExplainer shap values output has changed to a list of ndarray
  warnings.warn(
```

**Output:**

| model | roc_auc | pr_auc_stall | brier | stall_rate_top_decile | stall_rate_overall | top_decile_lift |
|---|---|---|---|---|---|---|
| logreg | 0.7477 | 0.5078 | 0.1671 | 0.605 | 0.2667 | 2.2688 |
| lightgbm | 0.7625 | 0.5335 | 0.1635 | 0.6318 | 0.2667 | 2.3692 |

 ## Register champion

```python
from mlflow import MlflowClient

client = MlflowClient()
version = max(int(v.version) for v in client.search_model_versions(f"name='{MODEL_NAME}'"))
champion_auc = None
try:
    cur = client.get_model_version_by_alias(MODEL_NAME, "champion")
    champion_auc = client.get_run(cur.run_id).data.metrics.get("test_roc_auc")
except Exception:
    cur = None
new_auc = results["lightgbm"]["roc_auc"]
promote = champion_auc is None or new_auc >= champion_auc - 0.005
if promote:
    client.set_registered_model_alias(MODEL_NAME, "champion", version)
client.update_model_version(MODEL_NAME, version, description=(
    f"LightGBM campaign advance-to-IO (60d). Test ROC AUC {new_auc:.3f}, top-decile stall lift "
    f"{results['lightgbm']['top_decile_lift']:.2f}x vs. logistic baseline AUC {results['logreg']['roc_auc']:.3f}."))
print(json.dumps({"model": MODEL_NAME, "version": version, "promoted_to_champion": promote,
                  "previous_champion_auc": champion_auc, "new_auc": round(new_auc, 4)}, indent=2))
```

**Output:**
```
{
  "model": "cedip_febar_catalog.ml.campaign_advance_model",
  "version": 3,
  "promoted_to_champion": true,
  "previous_champion_auc": 0.7625056391352378,
  "new_auc": 0.7625
}
```

```python
display(imp.head(15))
```

**Output:**

| feature | gain | gain_pct |
|---|---|---|
| stage_order | 48273.919427871704 | 22.1 |
| measurement_path | 30891.670040130615 | 14.1 |
| category | 22992.091611385345 | 10.5 |
| log_budget | 17974.69703269005 | 8.2 |
| campaign_age_days | 15733.789104938507 | 7.2 |
| seller_tenure_years | 10297.150760173798 | 4.7 |
| advertiser_win_rate_hist | 9395.784856796265 | 4.3 |
| ai_last_sentiment | 9019.36864566803 | 4.1 |
| days_in_stage | 7761.2956166267395 | 3.5 |
| primary_competitor | 6486.818291187286 | 3.0 |
| advertiser_losses_hist | 5170.895481586456 | 2.4 |
| activities_30d | 4698.81867980957 | 2.1 |
| seller_open_campaigns | 4630.480270385742 | 2.1 |
| ad_product | 3928.7777376174927 | 1.8 |
| days_since_last_activity | 3854.424523830414 | 1.8 |

```python
display(shap_imp.head(15))
```

**Output:**

| feature | mean_abs_shap |
|---|---|
| stage_order | 0.5831826120707243 |
| measurement_path | 0.4236596407559658 |
| campaign_age_days | 0.2612245036094698 |
| category | 0.23357224435319007 |
| ai_last_sentiment | 0.15211975160760083 |
| primary_competitor | 0.11536123517845008 |
| activities_30d | 0.09294022178345544 |
| advertiser_losses_hist | 0.0827985076798112 |
| log_budget | 0.06987009065262803 |
| advertiser_tier | 0.06289559483712505 |
| days_in_stage | 0.04988627309808805 |
| seller_tenure_years | 0.04261914657055641 |
| activities_14d | 0.035755010688785824 |
| days_since_last_activity | 0.03544701758486191 |
| advertiser_win_rate_hist | 0.03201667049973951 |

## Back-test: what would the weekly risk list have caught?
Every weekly snapshot in the test period ranks open campaigns by **revenue at risk** = budget × (1 − p).
A campaign counts as *flagged* if it appears in the top 10% of a week's list before it was lost.

To keep the claim honest we compare against two naive lists of the same size (biggest budgets; model risk only),
annualize over the full span in which losses were observed, and net out what already comes back without help
(lost budget re-planned into replacement campaigns) and the normal under-delivery of saved campaigns.

```python
bt = test[["snapshot_ts", "campaign_id", "planned_budget", "lost_at"]].copy()
bt["p"] = p_gbm
bt["lost_at"] = pd.to_datetime(bt.lost_at)
rankers = {"model_rev_at_risk": bt.planned_budget * (1 - bt.p),   # what the work queue uses
           "budget_only": bt.planned_budget,                      # naive: chase the biggest campaigns
           "model_risk_only": 1 - bt.p}                           # naive: chase the riskiest, ignore size
camp = bt.groupby("campaign_id").agg(budget=("planned_budget", "first"), lost_at=("lost_at", "first"))
camp["lost"] = camp.lost_at.notna()


def evaluate(score):
    rank = score.groupby(bt.snapshot_ts).rank(ascending=False, pct=True)
    hit = bt[(rank <= 0.10) & (bt.lost_at.isna() | (bt.snapshot_ts < bt.lost_at))]
    flagged_at = hit.groupby("campaign_id").snapshot_ts.min()
    c = camp.assign(flagged_at=flagged_at)
    lost = c[c.lost]
    caught = lost[lost.flagged_at.notna()]
    return c, caught, {
        "lost_budget_flagged_pct": float(caught.budget.sum() / lost.budget.sum()),
        "lost_campaigns_flagged_pct": float(len(caught) / len(lost)),
        "flag_precision_pct": float(c[c.flagged_at.notna()].lost.mean()),
        "share_of_campaigns_ever_flagged": float(c.flagged_at.notna().mean()),
    }


results = {name: evaluate(score) for name, score in rankers.items()}
c, caught, main = results["model_rev_at_risk"]
lost = camp[camp.lost]
lead_days = (caught.lost_at - caught.flagged_at).dt.days
# Annualize over the whole span in which the scored campaigns' losses were observed (not just the snapshot window).
span_months = (lost.lost_at.max() - test.snapshot_ts.min()).days / 30.4

hist = spark.sql(f"""
  SELECT sum(CASE WHEN is_replacement THEN planned_budget END) / sum(CASE WHEN status = 'Lost' THEN planned_budget END) AS replacement_recovery,
         sum(CASE WHEN status = 'Completed' THEN delivered_spend END) / sum(CASE WHEN status = 'Completed' THEN planned_budget END) AS delivery_ratio
  FROM {CATALOG}.gold.fct_campaign WHERE fiscal_year IN ('FY26', 'FY27')""").first()
replacement_recovery, delivery_ratio = float(hist.replacement_recovery), float(hist.delivery_ratio)
net_factor = (1 - replacement_recovery) * delivery_ratio

summary = {
    "test_window": f"{test.snapshot_ts.min().date()} to {test.snapshot_ts.max().date()}",
    "loss_observation_months": round(span_months, 1),
    "campaigns_scored": int(len(camp)), "campaigns_lost": int(len(lost)),
    "lost_budget_usd": float(lost.budget.sum()),
    **main,
    "median_lead_time_days": float(lead_days.median()),
    "baseline_budget_only_lost_budget_flagged_pct": results["budget_only"][2]["lost_budget_flagged_pct"],
    "baseline_budget_only_flag_precision_pct": results["budget_only"][2]["flag_precision_pct"],
    "baseline_risk_only_lost_budget_flagged_pct": results["model_risk_only"][2]["lost_budget_flagged_pct"],
    "baseline_risk_only_flag_precision_pct": results["model_risk_only"][2]["flag_precision_pct"],
    "replacement_recovery_pct": replacement_recovery, "saved_campaign_delivery_ratio": delivery_ratio,
    "net_revenue_factor": net_factor,
}
flagged_lost_per_year = caught.budget.sum() * 12 / span_months
for rate in (0.15, 0.25):  # assumption: share of flagged at-risk campaigns sellers rescue; the pilot measures it
    summary[f"gross_budget_rescued_per_year_at_{int(rate * 100)}pct_save_usd"] = float(flagged_lost_per_year * rate)
    summary[f"net_incremental_revenue_per_year_at_{int(rate * 100)}pct_save_usd"] = float(flagged_lost_per_year * rate * net_factor)
spark.createDataFrame(pd.DataFrame([{k: str(v) for k, v in summary.items()}])).write.mode("overwrite") \
    .option("overwriteSchema", "true").saveAsTable(f"{CATALOG}.ml.backtest_results")
with mlflow.start_run(run_id=run_gbm.info.run_id):
    mlflow.log_dict(summary, "backtest_summary.json")
print(json.dumps(summary, indent=2, default=str))
```

**Output:**
```
{
  "test_window": "2026-01-05 to 2026-09-28",
  "loss_observation_months": 10.7,
  "campaigns_scored": 6388,
  "campaigns_lost": 1214,
  "lost_budget_usd": 297659900.0,
  "lost_budget_flagged_pct": 0.49254199171604907,
  "lost_campaigns_flagged_pct": 0.23228995057660626,
  "flag_precision_pct": 0.2211764705882353,
  "share_of_campaigns_ever_flagged": 0.1995929868503444,
  "median_lead_time_days": 63.0,
  "baseline_budget_only_lost_budget_flagged_pct": 0.2944034450055248,
  "baseline_budget_only_flag_precision_pct": 0.15214180206794684,
  "baseline_risk_only_lost_budget_flagged_pct": 0.34873861074333495,
  "baseline_risk_only_flag_precision_pct": 0.31339401820546164,
  "replacement_recovery_pct": 0.2275846894,
  "saved_campaign_delivery_ratio": 0.933057,
  "net_revenue_factor": 0.7207075124625042,
  "gross_budget_rescued_per_year_at_15pct_save_usd": 24608893.251533736,
  "net_incremental_revenue_per_year_at_15pct_save_usd": 17735814.239768185,
  "gross_budget_rescued_per_year_at_25pct_save_usd": 41014822.08588956,
  "net_incremental_revenue_per_year_at_25pct_save_usd": 29559690.399613645
}
```

```python
display(pd.DataFrame([{"weekly top-10% list": k, **{m: round(v, 3) for m, v in r[2].items()}} for k, r in results.items()]))
```

**Output:**

| weekly top-10% list | lost_budget_flagged_pct | lost_campaigns_flagged_pct | flag_precision_pct | share_of_campaigns_ever_flagged |
|---|---|---|---|---|
| model_rev_at_risk | 0.493 | 0.232 | 0.221 | 0.2 |
| budget_only | 0.294 | 0.085 | 0.152 | 0.106 |
| model_risk_only | 0.349 | 0.397 | 0.313 | 0.241 |
