# Job run 196557294913953: npm-funnel-e2e

Run page: https://fe-sandbox-cedip-febar.cloud.databricks.com/?o=7474650286343990#job/433773598036188/run/196557294913953

| task | state | notebook (with outputs) |
|---|---|---|
| governance_policies | SUCCESS | [02_governance.md](governance_policies__02_governance.md) |
| land_extracts | SUCCESS | [01_extract_salesforce_and_adserver.md](land_extracts__01_extract_salesforce_and_adserver.md) |
| ingest_to_gold | SUCCESS | (not a notebook task) |
| genai_enrich_notes | SUCCESS | [03_genai_enrich_notes.md](genai_enrich_notes__03_genai_enrich_notes.md) |
| build_features | SUCCESS | [04_build_features.md](build_features__04_build_features.md) |
| retrain_requested | SUCCESS | (not a notebook task) |
| train_model | SUCCESS | [05_train_model.md](train_model__05_train_model.md) |
| score_campaigns | SUCCESS | [06_score_campaigns.md](score_campaigns__06_score_campaigns.md) |
| governance_grants_tags | SUCCESS (repaired; earlier attempt FAILED, FAILED) | [02_governance.md](governance_grants_tags__02_governance.md) |
| publish_gold_and_serving | SUCCESS (repaired; earlier attempt UPSTREAM_FAILED) | [07_publish_gold_and_serving.md](publish_gold_and_serving__07_publish_gold_and_serving.md) |
| refresh_lakebase | SUCCESS (repaired; earlier attempt UPSTREAM_FAILED) | [08_refresh_lakebase.md](refresh_lakebase__08_refresh_lakebase.md) |

**About the repair:** the first attempt of `governance_grants_tags` failed by design. The governance task now fails instead of
skipping a tag that doesn't apply, and the account's governed tag `row_filter` rejected the value `sales_region`. It was changed to
the allowed value `region`, and the failed task plus its dependents were re-run with a repair run (same run id). Everything else
(including the retrain and the new back-test) ran in the first attempt.
