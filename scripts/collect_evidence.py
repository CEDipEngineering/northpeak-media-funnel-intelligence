"""Collect execution evidence from the live workspace into evidence/*.md (plain text, readable by reviewers).

    python scripts/collect_evidence.py [--section all|pipeline|uc|ml|genai|lakebase|genie|app|job]

Every number in these files is queried from the system at collection time. Nothing is typed by hand.
"""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from dbsql import CATALOG, client, query, to_md  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
EV.mkdir(exist_ok=True)
W = client()
STAMP = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def sql_block(title, sql, max_rows=40, note=None):
    cols, rows = query(sql)
    s = f"### {title}\n\n"
    if note:
        s += note + "\n\n"
    s += "```sql\n" + sql.strip() + "\n```\n\n" + to_md(cols, rows, max_rows) + "\n"
    return s


def write(name, title, parts):
    body = f"# {title}\n\n_Collected {STAMP} from workspace `{W.config.host}` by `scripts/collect_evidence.py`._\n\n" + "\n".join(parts)
    (EV / name).write_text(body)
    print("wrote", EV / name)


def fq(t):
    return ".".join(x for x in (t.get("catalog_name"), t.get("schema_name"), t.get("name")) if x)


def lineage_md(table):
    lin = W.api_client.do("GET", "/api/2.0/lineage-tracking/table-lineage",
                          query={"table_name": table, "include_entity_lineage": "true"})
    ups = sorted({fq(u["tableInfo"]) for u in lin.get("upstreams", []) if u.get("tableInfo")})
    downs = sorted({fq(d["tableInfo"]) for d in lin.get("downstreams", []) if d.get("tableInfo")})
    nbs = sorted({str(n.get("notebook_id")) for u in lin.get("upstreams", []) for n in u.get("notebookInfos", [])})
    pipes = sorted({p.get("pipeline_id", "") for u in lin.get("upstreams", []) for p in u.get("pipelineInfos", []) if isinstance(p, dict)})
    return (f"**`{table}`**\n\n- upstream tables: {', '.join(ups) or '-'}\n- downstream tables: {', '.join(downs) or '-'}\n"
            + (f"- produced by notebooks: {', '.join(nbs)}\n" if nbs else "") + (f"- produced by pipelines: {', '.join(pipes)}\n" if pipes else ""))


def find_pipeline(name="npm-sfdc-to-gold"):
    return next(p for p in W.pipelines.list_pipelines(filter=f"name LIKE '{name}'"))


def find_job(name="npm-funnel-e2e"):
    return next(j for j in W.jobs.list(name=name))


# ------------------------------------------------------------------ 01/02 source extracts + Lakeflow
def pipeline():
    parts = []
    files = []
    for sub in ("sfdc", "adplatform"):
        for d in W.files.list_directory_contents(f"/Volumes/{CATALOG}/raw/landing/{sub}"):
            for f in W.files.list_directory_contents(d.path):
                files.append((d.name, f.name, f.file_size))
    by_obj = {}
    for obj, name, size in files:
        e = by_obj.setdefault(obj, [0, 0, []])
        e[0] += 1
        e[1] += size or 0
        e[2].append(name)
    lines = ["| source object | files | MB | example files |", "|---|---|---|---|"]
    for obj, (n, size, names) in sorted(by_obj.items()):
        ex = ", ".join(sorted(names)[:2] + (["…"] if n > 3 else []) + sorted(names)[-1:]) if n > 2 else ", ".join(sorted(names))
        lines.append(f"| {obj} | {n} | {size / 1e6:.1f} | {ex} |")
    parts.append("## Raw extracts landed in the Unity Catalog volume `raw.landing`\n\n" + "\n".join(lines) + "\n")
    parts.append(sql_block("Bronze row counts (Auto Loader, file lineage kept)", f"""
SELECT 'sfdc_user' AS bronze_table, count(*) AS rows, count(DISTINCT _source_file) AS files FROM bronze.sfdc_user UNION ALL
SELECT 'sfdc_account', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_account UNION ALL
SELECT 'sfdc_contact', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_contact UNION ALL
SELECT 'sfdc_opportunity', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_opportunity UNION ALL
SELECT 'sfdc_media_campaign', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_media_campaign UNION ALL
SELECT 'sfdc_media_campaign_history', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_media_campaign_history UNION ALL
SELECT 'sfdc_task', count(*), count(DISTINCT _source_file) FROM bronze.sfdc_task UNION ALL
SELECT 'adplatform_delivery', count(*), count(DISTINCT _source_file) FROM bronze.adplatform_delivery"""))
    parts.append(sql_block("Incremental extracts processed (rows per landed file, latest files)", """
SELECT regexp_extract(_source_file, '/([^/]+)$', 1) AS file, count(*) AS rows, min(_ingested_at) AS ingested_at
FROM bronze.sfdc_media_campaign GROUP BY 1 ORDER BY 3"""))
    parts.append(sql_block("Silver: current-state tables after AUTO CDC (dedup by Id / SystemModstamp, deletes applied)", """
SELECT 'sfdc_media_campaign' AS silver_table, count(*) AS rows FROM silver.sfdc_media_campaign UNION ALL
SELECT 'sfdc_media_campaign_stage_event', count(*) FROM silver.sfdc_media_campaign_stage_event UNION ALL
SELECT 'sfdc_opportunity_history (SCD2 versions)', count(*) FROM silver.sfdc_opportunity_history UNION ALL
SELECT 'sfdc_opportunity_history (current)', count(*) FROM silver.sfdc_opportunity_history WHERE __END_AT IS NULL UNION ALL
SELECT 'sfdc_task', count(*) FROM silver.sfdc_task UNION ALL
SELECT 'ad_delivery_daily', count(*) FROM silver.ad_delivery_daily"""))
    parts.append(sql_block("SCD Type 2 in action: FY28 JBP negotiations whose stage/amount changed in the daily increments", """
SELECT Id, Name, StageName, Amount, __START_AT, __END_AT
FROM silver.sfdc_opportunity_history
WHERE Id IN (SELECT Id FROM silver.sfdc_opportunity_history GROUP BY Id HAVING count(*) > 1)
ORDER BY Id, __START_AT LIMIT 12"""))
    p = find_pipeline()
    ups = list(W.pipelines.list_updates(p.pipeline_id, max_results=10).updates or [])
    lines = ["| update_id | state | cause | full refresh | created |", "|---|---|---|---|---|"]
    for u in ups:
        lines.append(f"| {u.update_id} | {u.state.value if u.state else ''} | {u.cause.value if u.cause else ''} | "
                     f"{u.full_refresh} | {datetime.fromtimestamp(u.creation_time / 1000, timezone.utc):%Y-%m-%d %H:%M} |")
    parts.append(f"## Lakeflow Declarative Pipeline `{p.name}` (id `{p.pipeline_id}`)\n\n" + "\n".join(lines) + "\n")
    parts.append(sql_block("Rows written per flow per pipeline update (pipeline event log)", f"""
SELECT origin.update_id, origin.flow_name,
       sum(details:flow_progress.metrics.num_output_rows::bigint) AS output_rows,
       max(timestamp) AS finished_at
FROM event_log('{p.pipeline_id}')
WHERE event_type = 'flow_progress' AND details:flow_progress.status = 'COMPLETED'
  AND details:flow_progress.metrics.num_output_rows IS NOT NULL
GROUP BY ALL ORDER BY finished_at DESC, output_rows DESC""", max_rows=60))
    parts.append(sql_block("Data quality expectations (pipeline event log): passed / failed records per rule", f"""
SELECT flow_name, exp.name AS expectation, sum(exp.passed_records) AS passed, sum(exp.failed_records) AS failed
FROM (
  SELECT origin.flow_name AS flow_name,
         explode(from_json(details:flow_progress.data_quality.expectations,
                 'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS exp
  FROM event_log('{p.pipeline_id}')
  WHERE event_type = 'flow_progress' AND details:flow_progress.data_quality.expectations IS NOT NULL)
GROUP BY ALL ORDER BY failed DESC, flow_name""", max_rows=60))
    parts.append(sql_block("Gold: headline commit realization by fiscal year (gold.fct_jbp_commitment)", """
SELECT fiscal_year, count(*) AS jbps, round(sum(committed_amount)/1e6,1) AS committed_m,
       round(sum(delivered_spend)/1e6,1) AS delivered_m, round(sum(delivered_spend)/sum(committed_amount),3) AS realization_to_date,
       round(sum(lost_budget)/1e6,1) AS lost_budget_m, round(sum(open_pipeline_budget)/1e6,1) AS open_pipeline_m
FROM gold.fct_jbp_commitment GROUP BY 1 ORDER BY 1"""))
    write("02_lakeflow_pipeline.md", "Lakeflow: Salesforce + ad platform extracts → bronze → silver → gold", parts)


# ------------------------------------------------------------------ 03 Unity Catalog governance
def uc():
    parts = []
    parts.append(sql_block("Policy functions", "SHOW USER FUNCTIONS IN ops"))
    for fn in ("region_filter", "mask_email"):
        cols, rows = query(f"DESCRIBE FUNCTION EXTENDED ops.{fn}")
        body = "\n".join(" ".join(str(x) for x in r if x) for r in rows if r and r[0])
        parts.append(f"### `ops.{fn}`\n\n```\n{body[:1800]}\n```\n")
    parts.append(sql_block("Region access mapping (drives the row filter)", "SELECT * FROM ops.region_access ORDER BY 2"))
    for t in ("gold.fct_campaign", "gold.campaign_360", "gold.jbp_commit_forecast", "gold.dim_contact"):
        cols, rows = query(f"DESCRIBE TABLE EXTENDED {t}")
        keep = [r for r in rows if r[0] and any(k in str(r[0]) for k in ("Row Filter", "Column Mask", "Owner", "Type", "Comment"))
                or (r[2] and "MASK" in str(r[2]).upper())]
        parts.append(f"### Policies on `{t}` (DESCRIBE TABLE EXTENDED)\n\n" + to_md(cols, keep) + "\n")
    parts.append(sql_block("Grants on the gold schema", "SHOW GRANTS ON SCHEMA gold"))
    parts.append(sql_block("Governed tags", f"""
SELECT schema_name, table_name, tag_name, tag_value FROM information_schema.table_tags
WHERE catalog_name = '{CATALOG}' ORDER BY 1, 2, 3"""))
    parts.append(sql_block("Column tags", f"""
SELECT schema_name, table_name, column_name, tag_name, tag_value FROM information_schema.column_tags
WHERE catalog_name = '{CATALOG}' ORDER BY 1, 2, 3"""))
    parts.append(sql_block("Masking check, as the builder (member of data engineering: sees clear values)",
                           "SELECT contact_id, email, phone FROM gold.dim_contact ORDER BY contact_id LIMIT 3"))
    parts.append("### Lineage (Unity Catalog lineage API): Salesforce extract → app serving table\n\n" + "\n".join(
        lineage_md(f"{CATALOG}.{t}") for t in ("serving.seller_work_queue", "gold.campaign_360", "gold.fct_campaign",
                                               "silver.sfdc_media_campaign", "bronze.sfdc_media_campaign")))
    rls = EV / "_row_filter_as_seller.md"
    if rls.exists():
        parts.append(rls.read_text())
    write("03_unity_catalog.md", "Unity Catalog: governance (row filters, masks, grants, tags, lineage)", parts)


# ------------------------------------------------------------------ 04 ML
def ml():
    import mlflow
    from mlflow import MlflowClient
    mlflow.set_tracking_uri("databricks://febar-ws")
    mlflow.set_registry_uri("databricks-uc://febar-ws")
    c = MlflowClient()
    me = W.current_user.me().user_name
    exp = c.get_experiment_by_name(f"/Users/{me}/npm_campaign_advance_model")
    runs = c.search_runs([exp.experiment_id], order_by=["start_time DESC"], max_results=10)
    lines = ["| run | run_id | started | test ROC AUC | PR AUC (stall) | Brier | top-decile stall rate | lift |", "|---|---|---|---|---|---|---|---|"]
    incomplete = 0
    for r in runs:
        m = r.data.metrics
        if "test_roc_auc" not in m:  # attempt stopped before evaluation (fixed bugs, see docs/AI_WORKFLOW.md)
            incomplete += 1
            continue
        lines.append(f"| {r.info.run_name} | {r.info.run_id} | {datetime.fromtimestamp(r.info.start_time / 1000, timezone.utc):%Y-%m-%d %H:%M} | "
                     f"{m.get('test_roc_auc', float('nan')):.3f} | {m.get('test_pr_auc_stall', float('nan')):.3f} | {m.get('test_brier', float('nan')):.3f} | "
                     f"{m.get('test_stall_rate_top_decile', float('nan')):.3f} | {m.get('test_top_decile_lift', float('nan')):.2f} |")
    parts = [f"## MLflow experiment `{exp.name}`\n\n" + "\n".join(lines) + "\n"
             + (f"\n_{incomplete} earlier run(s) among the last 10 stopped before evaluation during development (label nulls, decimal dtypes) and are omitted; the fixes are described in `docs/AI_WORKFLOW.md`._\n" if incomplete else "")]
    name = f"{CATALOG}.ml.campaign_advance_model"
    vers = c.search_model_versions(f"name='{name}'")
    champ = c.get_model_version_by_alias(name, "champion")
    vl = ["| version | run_id | status | aliases | description |", "|---|---|---|---|---|"]
    for v in sorted(vers, key=lambda v: int(v.version)):
        full = c.get_model_version(name, v.version)
        aliases = ", ".join(full.aliases) if isinstance(full.aliases, (list, tuple)) else ("champion" if str(v.version) == str(champ.version) else "")
        vl.append(f"| {v.version} | {v.run_id} | {v.status} | {aliases} | {full.description or ''} |")
    parts.append(f"## Unity Catalog registered model `{name}` (champion = v{champ.version})\n\n" + "\n".join(vl) + "\n")
    gbm = next(r for r in runs if r.info.run_name == "lightgbm")
    try:
        p = c.download_artifacts(gbm.info.run_id, "feature_importance.json", "/tmp")
        fi = json.load(open(p))
        cols, data = fi["columns"], fi["data"]
        parts.append("## Feature importance (LightGBM gain)\n\n" + to_md(cols, data[:15]) + "\n")
        p2 = c.download_artifacts(gbm.info.run_id, "backtest_summary.json", "/tmp")
        bt = json.load(open(p2))
        parts.append("## Back-test on held-out period\n\n```json\n" + json.dumps(bt, indent=2) + "\n```\n")
    except Exception as e:
        parts.append(f"_artifact read failed: {e}_\n")
    parts.append(sql_block("Training set (point-in-time weekly snapshots)", """
SELECT is_scoring, label_available, count(*) AS rows, count(DISTINCT campaign_id) AS campaigns,
       count(DISTINCT snapshot_ts) AS snapshots, round(avg(label_advance_60d), 3) AS advance_rate_60d
FROM ml.campaign_snapshot_features GROUP BY 1, 2 ORDER BY 1, 2"""))
    parts.append(sql_block("What drives stalls (training data): advance rate by measurement path and AI-detected blocker", """
SELECT measurement_path, ai_latest_blocker, count(*) AS rows, round(avg(label_advance_60d), 3) AS advance_rate_60d
FROM ml.campaign_snapshot_features WHERE label_available
GROUP BY 1, 2 HAVING count(*) > 300 ORDER BY advance_rate_60d"""))
    parts.append(sql_block("Live scores: open campaigns by risk tier (gold.campaign_risk_score)", """
SELECT r.risk_tier, count(*) AS campaigns, round(avg(r.p_advance), 3) AS avg_p_advance,
       round(sum(c.planned_budget) / 1e6, 1) AS budget_m, round(sum(c.planned_budget * r.risk_score) / 1e6, 1) AS revenue_at_risk_m
FROM gold.campaign_risk_score r JOIN gold.fct_campaign c USING (campaign_id) GROUP BY 1 ORDER BY 2 DESC"""))
    parts.append(sql_block("Top 10 at-risk campaigns with plain-English model drivers", """
SELECT advertiser_name, campaign_name, stage, planned_budget, risk_score, revenue_at_risk, driver_1, driver_2, driver_3
FROM gold.campaign_360 WHERE status = 'Open' ORDER BY revenue_at_risk DESC LIMIT 10"""))
    write("04_ml.md", "ML: campaign advance / stall model (MLflow, Unity Catalog registry, batch scoring)", parts)


# ------------------------------------------------------------------ 05 GenAI
def genai():
    parts = [sql_block("Notes enriched by Claude (ai_query), by model and day", """
SELECT model, date(enriched_at) AS enriched_on, count(*) AS notes FROM gold.note_insights GROUP BY 1, 2 ORDER BY 2""")]
    parts.append(sql_block("Extracted blocker distribution", """
SELECT blocker_category, count(*) AS notes, round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM gold.note_insights GROUP BY 1 ORDER BY 2 DESC"""))
    parts.append(sql_block("Sample of real model outputs (note → structured fields)", """
SELECT note_text, blocker_category, sentiment, competitor_mentioned, summary
FROM gold.note_insights WHERE blocker_category <> 'None' ORDER BY note_id LIMIT 8"""))
    parts.append(sql_block("Agreement with seller-tagged CRM blocker + coverage gain", """
WITH ai AS (
  SELECT campaign_id, blocker_category,
         row_number() OVER (PARTITION BY campaign_id ORDER BY count(*) DESC, max(note_created_at) DESC) AS rk
  FROM gold.note_insights WHERE blocker_category <> 'None' GROUP BY 1, 2
), top AS (SELECT campaign_id, blocker_category AS ai_blocker FROM ai WHERE rk = 1)
SELECT count_if(c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL) AS tagged_campaigns_with_ai_read,
       round(100 * avg(CASE WHEN c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL THEN CAST(c.Blocker__c = t.ai_blocker AS INT) END), 1) AS agreement_pct,
       count_if(c.Stage__c RLIKE '^C[1-5]' AND c.Blocker__c IS NULL AND t.ai_blocker IS NOT NULL) AS open_campaigns_blocker_only_in_notes,
       count_if(c.Stage__c RLIKE '^C[1-5]' AND c.Blocker__c IS NOT NULL) AS open_campaigns_blocker_tagged_in_crm
FROM silver.sfdc_media_campaign c LEFT JOIN top t ON t.campaign_id = c.Id"""))
    f = EV / "_genai_drafts.md"
    if f.exists():
        parts.append(f.read_text())
    write("05_genai.md", "GenAI: seller notes → structured signals (ai_query + Claude) and next-step drafting", parts)


# ------------------------------------------------------------------ 06 Lakebase
def psql_rows(sql):
    import psycopg
    ep = next(iter(W.postgres.list_endpoints(parent="projects/npm-funnel/branches/production")))
    tok = W.postgres.generate_database_credential(endpoint=ep.name).token
    user = W.current_user.me().user_name
    with psycopg.connect(host=ep.status.hosts.host, dbname="databricks_postgres", user=user, password=tok,
                         sslmode="require") as con:
        t0 = time.perf_counter()
        cur = con.execute(sql)
        ms = (time.perf_counter() - t0) * 1000
        cols = [d.name for d in cur.description] if cur.description else []
        return cols, cur.fetchall() if cols else [], ms


def lakebase():
    parts = []
    proj = W.postgres.get_project(name="projects/npm-funnel")
    ep = next(iter(W.postgres.list_endpoints(parent="projects/npm-funnel/branches/production")))
    parts.append("## Lakebase Autoscaling project\n\n```json\n" + json.dumps({
        "project": proj.name, "display_name": proj.status.display_name if proj.status else None,
        "pg_version": proj.status.pg_version if proj.status else None,
        "endpoint": ep.name, "endpoint_type": str(ep.status.endpoint_type), "state": str(ep.status.current_state),
        "autoscaling_cu": [ep.status.autoscaling_limit_min_cu, ep.status.autoscaling_limit_max_cu],
        "host": ep.status.hosts.host}, indent=2, default=str) + "\n```\n")
    lines = ["| synced table (UC) | source Delta table | state |", "|---|---|---|"]
    for t in ("seller_work_queue", "jbp_commit_forecast", "funnel_summary", "seller_directory"):
        st = W.postgres.get_synced_table(name=f"synced_tables/{CATALOG}.lakebase.{t}")
        lines.append(f"| {CATALOG}.lakebase.{t} | {CATALOG}.serving.{t} | {st.status.detailed_state if st.status else ''} |")
    parts.append("## Synced tables (Delta → Postgres)\n\n" + "\n".join(lines) + "\n")
    for title, q in [
        ("Row counts in Postgres", """SELECT 'lakebase.seller_work_queue' t, count(*) FROM lakebase.seller_work_queue UNION ALL
SELECT 'lakebase.jbp_commit_forecast', count(*) FROM lakebase.jbp_commit_forecast UNION ALL
SELECT 'lakebase.funnel_summary', count(*) FROM lakebase.funnel_summary UNION ALL
SELECT 'lakebase.seller_directory', count(*) FROM lakebase.seller_directory UNION ALL
SELECT 'app.seller_actions (native OLTP)', count(*) FROM app.seller_actions"""),
        ("App query: one seller's top-5 work queue (served from Postgres)", """SELECT seller_name, advertiser_name, stage, round(planned_budget) budget, risk_tier, round(revenue_at_risk) at_risk, ai_blocker
FROM lakebase.seller_work_queue WHERE seller_id = (SELECT seller_id FROM lakebase.seller_work_queue ORDER BY revenue_at_risk DESC LIMIT 1)
ORDER BY revenue_at_risk DESC LIMIT 5"""),
        ("Write-back: latest seller actions in Lakebase (written by the app)", """SELECT created_at, actor_email, action_type, advertiser_name, left(note, 80) note, ai_draft_used, round(revenue_at_risk_at_action) at_risk
FROM app.seller_actions ORDER BY created_at DESC LIMIT 8"""),
    ]:
        cols, rows, ms = psql_rows(q)
        parts.append(f"### {title}\n\n```sql\n{q}\n```\n\n_{ms:.0f} ms round trip from the collector (includes network)_\n\n" + to_md(cols, [list(r) for r in rows]) + "\n")
    try:
        parts.append(sql_block("Closed loop: seller actions replicated back to Unity Catalog (Lakebase change data feed → Delta)",
                               "SELECT _pg_change_type, _pg_lsn, _timestamp AS replicated_at, created_at, actor_email, action_type, advertiser_name, ai_draft_used, round(revenue_at_risk_at_action) AS at_risk FROM app_writeback.lb_seller_actions_history ORDER BY created_at DESC LIMIT 8"))
    except Exception as e:
        parts.append(f"_UC replica not available yet: {str(e)[:200]}_\n")
    write("06_lakebase.md", "Lakebase: operational serving (synced tables + transactional write-back)", parts)


# ------------------------------------------------------------------ 07 Genie
def genie():
    sp = next(s for s in W.genie.list_spaces().spaces if s.title == "NorthPeak Media+ Ad Sales Funnel")
    qs = ["What is our forecast commit realization for FY27 vs FY26?",
          "Which 10 JBPs have the most revenue at risk right now? Include the seller.",
          "Does clean-room measurement slow campaigns down at the proposal stage?",
          "Which blockers do seller notes mention most for high-risk open campaigns?",
          "Which sellers in the East region have the most revenue at risk in open campaigns?",
          "How much committed FY27 money is still not planned into any campaign?"]
    parts = [f"Genie space **{sp.title}** (`{sp.space_id}`), warehouse `{sp.warehouse_id}`. Questions asked through the "
             "Genie Conversation API; the SQL is generated by Genie, results returned by the warehouse.\n"]
    for q in qs:
        msg = W.genie.start_conversation_and_wait(sp.space_id, q)
        text, sql, cols, rows = None, None, [], []
        for a in msg.attachments or []:
            if a.text and a.text.content:
                text = a.text.content
            if a.query:
                sql = a.query.query
                r = W.genie.get_message_attachment_query_result(sp.space_id, msg.conversation_id, msg.id, a.attachment_id)
                sr = r.statement_response
                cols = [c.name for c in sr.manifest.schema.columns] if sr and sr.manifest and sr.manifest.schema.columns else []
                rows = (sr.result.data_array or []) if sr and sr.result else []
        parts.append(f"## Q: {q}\n\nstatus: `{msg.status.value if msg.status else ''}`\n\n"
                     + (f"**Genie:** {text}\n\n" if text else "")
                     + (f"```sql\n{sql}\n```\n\n" + to_md(cols, rows, 15) + "\n" if sql else ""))
        time.sleep(3)
    write("07_genie.md", "Genie: natural-language questions over governed ad sales data", parts)


# ------------------------------------------------------------------ 08 App
def app():
    a = W.apps.get("npm-command-center")
    parts = ["## Databricks App\n\n```json\n" + json.dumps({
        "name": a.name, "url": a.url, "app_status": str(a.app_status.state if a.app_status else None),
        "compute_status": str(a.compute_status.state if a.compute_status else None),
        "active_deployment": a.active_deployment.deployment_id if a.active_deployment else None,
        "deployment_status": str(a.active_deployment.status.state) if a.active_deployment and a.active_deployment.status else None,
        "service_principal": a.service_principal_name,
        "resources": [r.name for r in a.resources or []], "user_api_scopes": a.user_api_scopes}, indent=2, default=str) + "\n```\n"]
    for name in ("_app_scope_as_seller.md", "_app_api_calls.md"):
        f = EV / name
        if f.exists():
            parts.append(f.read_text().replace("# App region scope", "## App region scope"))
    write("08_app.md", "Databricks App: Funnel Command Center (React + FastAPI via apx)", parts)


# ------------------------------------------------------------------ 09 Job runs
def job():
    j = find_job()
    runs = list(W.jobs.list_runs(job_id=j.job_id, limit=10, expand_tasks=True))
    parts = [f"Job **{j.settings.name}** (`{j.job_id}`): one DAG for the whole data journey.\n",
             "The runs cited in the README are the SUCCESS runs (all exported with outputs under `notebooks_executed/`). "
             "FAILED or CANCELED runs below are development attempts, each followed by a fix: training on labels with nulls and "
             "decimal dtypes, a scoring type error, a missing MLflow dependency on serverless, and a tag value rejected by the "
             "account tag policy (fixed with a repair run). They are kept for transparency.\n"]
    for r in runs:
        params = {p.name: p.value for p in (r.job_parameters or [])}
        parts.append(f"## Run {r.run_id}: {r.state.result_state.value if r.state and r.state.result_state else r.state.life_cycle_state}"
                     f" · {datetime.fromtimestamp(r.start_time / 1000, timezone.utc):%Y-%m-%d %H:%M} UTC · params {params}\n\n{r.run_page_url}\n")
        lines = ["| task | state | duration (s) |", "|---|---|---|"]
        for t in sorted(r.tasks or [], key=lambda t: t.start_time or 0):
            st = t.state.result_state.value if t.state and t.state.result_state else (t.state.life_cycle_state.value if t.state else "")
            dur = ((t.end_time or 0) - (t.start_time or 0)) / 1000 if t.end_time else ""
            lines.append(f"| {t.task_key} | {st} | {dur if dur == '' else round(dur)} |")
        parts.append("\n".join(lines) + "\n")
    write("09_job_runs.md", "Lakeflow Jobs: end-to-end runs", parts)


SECTIONS = {"pipeline": pipeline, "uc": uc, "ml": ml, "genai": genai, "lakebase": lakebase, "genie": genie, "app": app, "job": job}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--section", default="all")
    a = ap.parse_args()
    for k, fn in SECTIONS.items():
        if a.section in ("all", k):
            try:
                fn()
            except Exception as e:
                print(f"[{k}] FAILED: {e}")
                if a.section != "all":
                    raise
