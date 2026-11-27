# Executed notebook: 08_refresh_lakebase (task refresh_lakebase, run 1099545191761626)

# 08 · Refresh Lakebase synced tables

Pushes the freshly published `serving.*` Delta tables to **Lakebase Postgres** (project `npm-funnel`) by triggering
each synced table's managed pipeline, then waits until every sync completes. The Funnel Command Center app
reads these Postgres tables with low latency.

```python
dbutils.widgets.text("catalog", "cedip_febar_catalog")
CATALOG = dbutils.widgets.get("catalog")
TABLES = ["seller_work_queue", "jbp_commit_forecast", "funnel_summary", "seller_directory"]

import time

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
```

```python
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
```

**Output:**
```
seller_work_queue -> 9868f80f-ba1a-4f3f-b7aa-4e0e5831bfa0
jbp_commit_forecast -> ed474185-90ed-4d5c-a0a0-fee00355351f
funnel_summary -> 7dfd17f1-0fc6-4310-b671-242966931ee1
seller_directory -> b6dd7adc-54bf-45b8-b95e-3fe73e11de5f
```

```python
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
```

**Output:**
```
seller_work_queue: COMPLETED
jbp_commit_forecast: COMPLETED
funnel_summary: COMPLETED
seller_directory: COMPLETED
```

```python
for t in TABLES:
    st = w.postgres.get_synced_table(name=f"synced_tables/{CATALOG}.lakebase.{t}")
    print(t, st.status.detailed_state if st.status else None)
display(spark.sql(f"""
  SELECT 'seller_work_queue' AS source_table, count(*) AS delta_rows FROM {CATALOG}.serving.seller_work_queue UNION ALL
  SELECT 'jbp_commit_forecast', count(*) FROM {CATALOG}.serving.jbp_commit_forecast UNION ALL
  SELECT 'funnel_summary', count(*) FROM {CATALOG}.serving.funnel_summary UNION ALL
  SELECT 'seller_directory', count(*) FROM {CATALOG}.serving.seller_directory"""))
```

**Output:**
```
seller_work_queue SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE
jbp_commit_forecast SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE
funnel_summary SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE
seller_directory SyncedTableState.SYNCED_TABLE_ONLINE_NO_PENDING_UPDATE
```

**Output:**

| source_table | delta_rows |
|---|---|
| seller_work_queue | 1364 |
| jbp_commit_forecast | 1098 |
| funnel_summary | 216 |
| seller_directory | 128 |
