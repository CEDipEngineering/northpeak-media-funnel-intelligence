# Lakeflow Jobs: end-to-end runs

_Collected 2026-11-27 14:05 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

Job **npm-funnel-e2e** (`433773598036188`): one DAG for the whole data journey.

## Run 183143397519947: SUCCESS · 2026-11-27 13:58 UTC · params {'mode': 'increment', 'increment_date': '2026-11-27', 'retrain': 'false'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/183143397519947

| task | state | duration (s) |
|---|---|---|
| governance_policies | SUCCESS | 31 |
| land_extracts | SUCCESS | 60 |
| ingest_to_gold | SUCCESS | 132 |
| genai_enrich_notes | SUCCESS | 21 |
| governance_grants_tags | SUCCESS | 28 |
| build_features | SUCCESS | 23 |
| retrain_requested | SUCCESS | 1 |
| train_model | EXCLUDED | 0 |
| score_campaigns | SUCCESS | 66 |
| publish_gold_and_serving | SUCCESS | 40 |
| refresh_lakebase | SUCCESS | 66 |

## Run 273541374382213: SUCCESS · 2026-11-27 13:06 UTC · params {'mode': 'increment', 'increment_date': '2026-11-27', 'retrain': 'true'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/273541374382213

| task | state | duration (s) |
|---|---|---|
| governance_policies | SUCCESS | 29 |
| land_extracts | SUCCESS | 62 |
| ingest_to_gold | SUCCESS | 122 |
| genai_enrich_notes | SUCCESS | 20 |
| governance_grants_tags | SUCCESS | 27 |
| build_features | SUCCESS | 21 |
| retrain_requested | SUCCESS | 1 |
| train_model | SUCCESS | 78 |
| score_campaigns | SUCCESS | 59 |
| publish_gold_and_serving | SUCCESS | 52 |
| refresh_lakebase | SUCCESS | 62 |

## Run 256448452432093: SUCCESS · 2026-11-27 12:54 UTC · params {'mode': 'increment', 'increment_date': '2026-11-27', 'retrain': 'false'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/256448452432093

| task | state | duration (s) |
|---|---|---|
| governance_policies | SUCCESS | 35 |
| land_extracts | SUCCESS | 66 |
| ingest_to_gold | SUCCESS | 122 |
| genai_enrich_notes | SUCCESS | 20 |
| governance_grants_tags | SUCCESS | 28 |
| build_features | SUCCESS | 21 |
| retrain_requested | SUCCESS | 1 |
| train_model | EXCLUDED | 0 |
| score_campaigns | SUCCESS | 89 |
| publish_gold_and_serving | SUCCESS | 46 |
| refresh_lakebase | SUCCESS | 92 |

## Run 558525628655993: SUCCESS · 2026-11-27 12:37 UTC · params {'mode': 'increment', 'increment_date': '2026-11-27', 'retrain': 'true'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/558525628655993

| task | state | duration (s) |
|---|---|---|
| governance_policies | SUCCESS | 30 |
| land_extracts | SUCCESS | 60 |
| ingest_to_gold | SUCCESS | 132 |
| genai_enrich_notes | SUCCESS | 29 |
| governance_grants_tags | SUCCESS | 39 |
| build_features | SUCCESS | 22 |
| retrain_requested | SUCCESS | 1 |
| train_model | SUCCESS | 81 |
| score_campaigns | FAILED | 56 |
| publish_gold_and_serving | UPSTREAM_FAILED | 0 |
| score_campaigns | SUCCESS | 89 |
| publish_gold_and_serving | SUCCESS | 43 |

## Run 331877476450706: CANCELED · 2026-11-27 12:29 UTC · params {'mode': 'increment', 'increment_date': '2026-11-27', 'retrain': 'true'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/331877476450706

| task | state | duration (s) |
|---|---|---|
| publish_gold_and_serving | UPSTREAM_CANCELED | 1795782919 |
| score_campaigns | UPSTREAM_CANCELED | 1795782919 |
| governance_policies | SUCCESS | 29 |
| land_extracts | SUCCESS | 58 |
| ingest_to_gold | SUCCESS | 132 |
| genai_enrich_notes | SUCCESS | 57 |
| governance_grants_tags | SUCCESS | 40 |
| build_features | SUCCESS | 20 |
| retrain_requested | SUCCESS | 1 |
| train_model | FAILED | 42 |
| train_model | CANCELED | 44 |

## Run 1058628432911099: FAILED · 2026-11-27 12:20 UTC · params {'mode': 'increment', 'increment_date': '2026-11-26', 'retrain': 'true'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/1058628432911099

| task | state | duration (s) |
|---|---|---|
| publish_gold_and_serving | UPSTREAM_CANCELED | 1795782364 |
| score_campaigns | UPSTREAM_CANCELED | 1795782364 |
| governance_policies | SUCCESS | 33 |
| land_extracts | SUCCESS | 62 |
| ingest_to_gold | SUCCESS | 132 |
| genai_enrich_notes | SUCCESS | 52 |
| governance_grants_tags | SUCCESS | 30 |
| build_features | SUCCESS | 23 |
| retrain_requested | SUCCESS | 1 |
| train_model | FAILED | 40 |
| train_model | CANCELED | 55 |
| build_features | SUCCESS | 25 |
| retrain_requested | SUCCESS | 1 |
| train_model | EXCLUDED | 0 |
| score_campaigns | FAILED | 29 |
| score_campaigns | FAILED | 39 |
| publish_gold_and_serving | UPSTREAM_FAILED | 0 |

## Run 7649300145751: SUCCESS · 2026-11-27 11:31 UTC · params {'mode': 'backfill', 'increment_date': None, 'retrain': 'true'}

https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/7649300145751

| task | state | duration (s) |
|---|---|---|
| land_extracts | SUCCESS | 117 |
| ingest_to_gold | SUCCESS | 132 |
