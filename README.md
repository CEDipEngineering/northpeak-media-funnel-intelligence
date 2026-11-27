# NorthPeak Media+ · Funnel Command Center
### Turning committed ad dollars into delivered revenue for a retail media network, from Salesforce raw data to a seller's next action, on Databricks

> **Customer:** NorthPeak Retail, a major North American retailer, and its retail media network **NorthPeak Media+**.
> **Industry outcome map:** Retail → *Commerce Media Networks* · Advertising Sales → *Ad sales pipeline & deal management*.

## 1. The business problem and the outcome

CPG brands sign annual **Joint Business Plan (JBP)** commitments with NorthPeak Media+ ($2.05B for FY27). NorthPeak only earns
the revenue when the **media campaigns** under each JBP move through the funnel (Brief → Planning → Proposal & Measurement → IO →
Live) **and actually spend**. Campaigns stall quietly, and the unspent commitment leaks back to the brand or to Amazon Ads / Walmart Connect.

| | FY25 | FY26 | FY27 (forecast) |
|---|---|---|---|
| Committed (won JBPs) | $1.39B | $1.67B | **$2.05B** |
| Commit realization (delivered ÷ committed) | 81.5% | 79.3% | **78.4%** |
| Leakage | $257M | $346M | **$444M** |

**What the platform found** (all from the data, see `evidence/`):
- Leakage starts at **Proposal & Measurement**. Clean-room closed-loop campaigns convert **84.5% vs 94.1%** (standard reporting) at C3 and take **31 vs 14 days**. Clean-room demand grew from **17% → 37%** of campaigns.
- **211 open campaigns** have a blocker that only appears in seller notes. The CRM blocker field is empty. 78% of today's high-risk campaigns are still marked *Green* by their seller.
- **$55.4M of revenue is at risk right now** across 1,364 open campaigns. It's ranked and explained per seller.

**Value (estimated from a held-out back-test):** the model flags **49% of the budget that is eventually lost**, a median **63 days**
before the loss. If sellers rescue only 1 in 4 flagged campaigns, NorthPeak recovers **≈ $50M of media revenue a year (+2.5 pts
realization, ≈ $38M contribution)**, plus ~17k seller hours a year no longer spent on pipeline prep. At a 15% save rate it's still ~$30M.

**Who it's for:** SVP & GM NorthPeak Media+ (executive sponsor: realization, forecast) · VP Ad Sales & RevOps (domain owner: conversion, cycle time, seller productivity) · 120 Account Directors (the work queue).

➡ Business deck: [`deck/NorthPeak_Media_Funnel_Intelligence.pdf`](deck/NorthPeak_Media_Funnel_Intelligence.pdf) (also as [`.md`](deck/NorthPeak_Media_Funnel_Intelligence.md)) · Demo script and objection handling: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)

## 2. What we built

| Experience | For | What it does |
|---|---|---|
| **Commit-to-Spend Cockpit** | SVP & GM | Committed vs delivered vs forecast, leakage by category / region / tier, funnel conversion by measurement path, JBPs with the most revenue at risk |
| **Seller Work Queue** | Account Directors, RevOps | Open campaigns ranked by revenue at risk, plain-English model drivers, the blocker Claude read from notes, a playbook action, a Claude-drafted plan + email, one-click write-back of the seller's action |
| **Ask NorthPeak (Genie)** | Leaders, RevOps | Natural-language questions over the same governed KPIs (metric views). Runs as the user, so row filters apply |

## 3. The integrated data journey

```
Salesforce (Opportunity = JBP, Media_Campaign__c + __History, Task notes, Account, Contact, User)  +  Ad platform delivery
        │  Bulk-API-shaped CSV extracts: 3-year backfill + daily incrementals (SystemModstamp)
        ▼
[Lakeflow]  UC Volume → Auto Loader → bronze → silver (AUTO CDC SCD1 + SCD2, expectations) → gold MVs     (one Lakeflow job DAG)
        ▼
[Unity Catalog]  region row filters + PII masks declared in the pipeline · grants · tags · lineage · metric views
        ▼
[GenAI]  ai_query + Claude Haiku 5.5: 40k seller notes → blocker / sentiment / competitor / summary  ─┐
[ML]     point-in-time features → LightGBM (vs LR baseline) → UC model @champion → SHAP drivers  ◄─────┘ (AI notes are features)
        ▼
gold.campaign_360 · gold.jbp_commit_forecast  ──► [Genie] space over metric views + gold
        ▼  synced tables (snapshot)
[Lakebase Autoscaling Postgres]  lakebase.* (ms reads)  +  app.seller_actions (OLTP write-back)
        ▼                                                        │ Lakebase change data feed
[Databricks App] apx: React + FastAPI  (Claude Sonnet 5.5 drafts) └──► UC Delta app_writeback.lb_seller_actions_history
```

| Required stage | Implementation | Code | Execution evidence |
|---|---|---|---|
| **Lakeflow**: ingest | Declarative pipeline `npm-sfdc-to-gold` (Python + SQL), Auto Loader, AUTO CDC, expectations. Job `npm-funnel-e2e` (11 tasks, conditional retrain) | [`src/pipeline/`](src/pipeline), [`resources/`](resources) | [`evidence/02_lakeflow_pipeline.md`](evidence/02_lakeflow_pipeline.md), [`evidence/09_job_runs.md`](evidence/09_job_runs.md) |
| **Unity Catalog**: govern | Account groups and SPs, row filter `ops.region_filter` (data-driven), masks `ops.mask_email/phone`, grants, tags, lineage, metric views. **Proven with the same SQL as builder vs an East-seller principal** (seller sees East only, PII masked) | [`src/notebooks/02_governance.py`](src/notebooks/02_governance.py), [`scripts/setup_identity.py`](scripts/setup_identity.py) | [`evidence/01_identity.md`](evidence/01_identity.md), [`evidence/03_unity_catalog.md`](evidence/03_unity_catalog.md) |
| **Lakebase**: serve | Autoscaling project `npm-funnel`, 4 synced tables, native `app.seller_actions`, CDF back to Delta | [`resources/lakebase*.yml`](resources), [`src/notebooks/08_refresh_lakebase.py`](src/notebooks/08_refresh_lakebase.py) | [`evidence/06_lakebase.md`](evidence/06_lakebase.md) |
| **ML + GenAI**: intelligence | `ai_query` note enrichment. Point-in-time features. LightGBM in MLflow + UC registry. SHAP drivers. Back-test. Claude drafting in app | [`src/notebooks/03`–`07`](src/notebooks) | [`evidence/04_ml.md`](evidence/04_ml.md), [`evidence/05_genai.md`](evidence/05_genai.md) |
| **Genie**: NL query | Space "NorthPeak Media+ Ad Sales Funnel" (metric views + gold, instructions, example SQL, benchmarks), deployed from the bundle | [`scripts/build_genie_space.py`](scripts/build_genie_space.py), [`resources/genie/`](resources/genie) | [`evidence/07_genie.md`](evidence/07_genie.md) |
| **Databricks App**: surface | `npm-command-center` (apx: React/Tailwind/shadcn + FastAPI), OBO Genie, Lakebase read/write | [`app/`](app) | [`evidence/08_app.md`](evidence/08_app.md) |

**Executed notebooks with their real outputs** (exported from the job runs, `.ipynb` + readable `.md`):
[`notebooks_executed/1_initial_backfill`](notebooks_executed/1_initial_backfill) · [`1b_genai_notes_backfill`](notebooks_executed/1b_genai_notes_backfill) · [`2_daily_run_with_retrain`](notebooks_executed/2_daily_run_with_retrain) (all 11 tasks SUCCESS, model retrained) · [`3_daily_run_after_rls_fix`](notebooks_executed/3_daily_run_after_rls_fix) (daily run, retrain skipped by the condition task).

## 4. Key results (from the evidence files)

- **Pipeline:** 17,508 campaigns · 92k stage events · 337k activities · 0.95M daily delivery rows. Expectations dropped 9 negative-budget and 5 orphan campaign records per pass. Daily increments upserted via AUTO CDC, FY28 JBP changes kept as SCD2 versions.
- **GenAI:** 40,444 notes enriched by Claude (4 unparseable, retried automatically). Blockers found on 9.2k notes. A live Claude next-step draft is in `evidence/05_genai.md`.
- **ML:** test ROC AUC **0.76** (LR baseline 0.75), top-decile stall rate **2.4×** average, back-test: 49% of lost $ flagged, 63-day median lead. The model is `cedip_febar_catalog.ml.campaign_advance_model@champion`.
- **Genie:** 6/6 benchmark questions answered from the metric views, consistent with the cockpit (for example, FY27 forecast realization 78.4%).
- **Lakebase / App:** all API routes HTTP 200. Seller actions written through the app appear in Postgres and replicate to Delta through Lakebase CDF.

## 5. Decisions and trade-offs (top 6, full list in [`docs/DECISIONS.md`](docs/DECISIONS.md))

1. **Retail media funnel** rather than generic sales: highest-margin retail growth line, and leakage is measurable in dollars.
2. **Salesforce-shaped extracts + Auto Loader** now, **Lakeflow Connect Salesforce** in production. Bronze keeps SFDC API names, so nothing downstream changes.
3. **Point-in-time weekly snapshots** to avoid label leakage. A time-based split and a logistic baseline keep the model honest.
4. **AI-read blockers feed the model**: one signal chain (notes → GenAI → features → risk → action), not two disconnected demos.
5. **Lakebase for serving + write-back**, warehouse for analytics/Genie. Synced tables plus CDF instead of custom ETL.
6. **Nightly batch scoring** instead of an always-on endpoint: cheap and consistent across app, Genie and Lakebase.

Architecture (as built): [`docs/architecture.html`](docs/architecture.html) · How AI was used to build this: [`docs/AI_WORKFLOW.md`](docs/AI_WORKFLOW.md)

## 6. Repository map

```
databricks.yml, resources/   Declarative Automation Bundle: schemas, volume, pipeline, job, Lakebase project + synced tables, Genie space, app
src/notebooks/               01 extracts · 02 governance · 03 GenAI · 04 features · 05 train · 06 score · 07 publish · 08 Lakebase refresh
src/pipeline/                Lakeflow declarative pipeline (bronze/silver Python, gold SQL)
app/                         Funnel Command Center (apx: FastAPI backend + React frontend)
scripts/                     identity setup, Lakebase grants, Genie space builder, evidence collection, notebook export, app smoke test
evidence/                    text evidence regenerated from the live workspace
notebooks_executed/          executed notebooks with outputs (from job runs)
deck/                        business deck (PDF + MD) generated from live numbers
docs/                        architecture, decisions, AI workflow, demo script
```

## 7. Reproduce

```bash
python scripts/setup_identity.py --account-profile <account-profile>      # account groups + SPs (additive)
databricks bundle deploy -p <workspace-profile>                            # everything else
databricks bundle run npm_funnel_e2e -p <workspace-profile> --params mode=backfill,retrain=true
databricks bundle run npm_funnel_e2e -p <workspace-profile> --params mode=increment,increment_date=2026-11-26,retrain=true
python scripts/grant_lakebase_app_access.py && databricks bundle run npm_command_center -p <workspace-profile>
python scripts/app_smoke_test.py --write-action && python scripts/collect_evidence.py
```

## 8. About the data

**All data in this repository is synthetic.** NorthPeak Retail and NorthPeak Media+ are fictional, and so are every brand, person,
email and number. The source extracts are produced by `src/notebooks/01_extract_salesforce_and_adserver.py` (seeded and reproducible),
shaped like a Salesforce Bulk API export and an ad-platform delivery feed. The funnel structure (a commitment realized through
child records on a staged ladder, with days-in-stage, health, blockers and competitors) follows a common Salesforce
Opportunity → child-object pattern. No customer or corporate records were used.
