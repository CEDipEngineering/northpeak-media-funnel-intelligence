# Databricks notebook source
# MAGIC %md
# MAGIC # 08 · Refresh Lakebase synced tables
# MAGIC
# MAGIC Pushes the freshly published `serving.*` Delta tables to **Lakebase Postgres** (project `npm-funnel`) by triggering
# MAGIC each synced table's managed pipeline, then waits until every sync completes. The Funnel Command Center app
# MAGIC reads these Postgres tables with low latency.

# COMMAND ----------

dbutils.widgets.text("catalog", "cedip_febar_catalog")
CATALOG = dbutils.widgets.get("catalog")
TABLES = ["seller_work_queue", "jbp_commit_forecast", "funnel_summary", "seller_directory"]

import time

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

# COMMAND ----------

pipelines = {}
for t in TABLES:
    st = w.postgres.get_synced_table(name=f"synced_tables/{CATALOG}.lakebase.{t}")
    pid = st.status.pipeline_id if st.status and st.status.pipeline_id else None
    if pid is None and getattr(st, "spec", None) is not None:
        pid = getattr(st.spec, "existing_pipeline_id", None)
    pipelines[t] = pid
    print(t, "->", pid)

started = {}
for t, pid in pipelines.items():
    for attempt in range(10):
        try:
            started[t] = w.pipelines.start_update(pipeline_id=pid).update_id
            break
        except Exception as e:  # an update may already be running right after deploy
            print(f"{t}: {str(e)[:120]} (retry)")
            time.sleep(20)

# COMMAND ----------

results = {}
deadline = time.time() + 1800
while time.time() < deadline and len(results) < len(started):
    for t, uid in started.items():
        if t in results:
            continue
        u = w.pipelines.get_update(pipeline_id=pipelines[t], update_id=uid).update
        state = str(u.state.value if u.state else "")
        if state in ("COMPLETED", "FAILED", "CANCELED"):
            results[t] = state
            print(f"{t}: {state}")
    time.sleep(15)
assert all(v == "COMPLETED" for v in results.values()) and len(results) == len(TABLES), results

# COMMAND ----------

for t in TABLES:
    st = w.postgres.get_synced_table(name=f"synced_tables/{CATALOG}.lakebase.{t}")
    print(t, st.status.detailed_state if st.status else None)
display(spark.sql(f"""
  SELECT 'seller_work_queue' AS source_table, count(*) AS delta_rows FROM {CATALOG}.serving.seller_work_queue UNION ALL
  SELECT 'jbp_commit_forecast', count(*) FROM {CATALOG}.serving.jbp_commit_forecast UNION ALL
  SELECT 'funnel_summary', count(*) FROM {CATALOG}.serving.funnel_summary UNION ALL
  SELECT 'seller_directory', count(*) FROM {CATALOG}.serving.seller_directory"""))
