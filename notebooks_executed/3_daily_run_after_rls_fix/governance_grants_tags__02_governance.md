# Executed notebook: 02_governance (task governance_grants_tags, run 500578202689018)

# 02 · Unity Catalog governance (NorthPeak Media+)

* **Row-level security.** Sellers only see campaigns and commitments for their own sales region, leadership and data engineering see everything. The mapping is data (`ops.region_access`), not code.
* **Column masks.** Brand contact email and phone are PII, masked for anyone outside leadership and data engineering.
* **Least-privilege grants** per account group. Tags and comments for discovery, and for Genie.

`phase=pre` creates the policy functions. It runs before the pipeline because the gold tables attach these policies. `phase=post` applies grants and tags once the tables exist.

```python
dbutils.widgets.text("catalog", "cedip_febar_catalog")
dbutils.widgets.dropdown("phase", "post", ["pre", "post"])
CATALOG = dbutils.widgets.get("catalog")
PHASE = dbutils.widgets.get("phase")
spark.sql(f"USE CATALOG {CATALOG}")
P = "cedip_npm_"
LEADERSHIP, DATA_ENG = f"{P}media_leadership", f"{P}data_engineering"
SELLER_GROUPS = {"East": f"{P}sellers_east", "Central": f"{P}sellers_central", "West": f"{P}sellers_west",
                 "Canada": f"{P}sellers_canada"}


def run(sql):
    print(sql.strip().splitlines()[0][:160])
    return spark.sql(sql)
```

 ## Policy functions (phase = pre)

```python
run("""CREATE TABLE IF NOT EXISTS ops.region_access (group_name STRING, sales_region STRING)
       COMMENT 'Which account group may see which sales region (drives the region row filter).'""")
rows = ", ".join(f"('{g}', '{r}')" for r, g in SELLER_GROUPS.items())
run(f"INSERT OVERWRITE ops.region_access VALUES {rows}")

# NB: the parameter must not share a name with a column of ops.region_access, or the predicate inside EXISTS
# binds to the mapping table's own column and the filter silently allows everything.
run(f"""CREATE OR REPLACE FUNCTION ops.region_filter(row_region STRING)
RETURNS BOOLEAN
COMMENT 'Row filter: leadership + data engineering see all regions; sellers see only their region(s) via ops.region_access.'
RETURN is_account_group_member('{LEADERSHIP}') OR is_account_group_member('{DATA_ENG}')
    OR EXISTS (SELECT 1 FROM {CATALOG}.ops.region_access m
               WHERE m.sales_region = row_region AND is_account_group_member(m.group_name))""")

run(f"""CREATE OR REPLACE FUNCTION ops.mask_email(email STRING)
RETURNS STRING
COMMENT 'Column mask: show brand contact email only to leadership and data engineering.'
RETURN CASE WHEN is_account_group_member('{LEADERSHIP}') OR is_account_group_member('{DATA_ENG}') THEN email
            ELSE regexp_replace(email, '^(.).*@', '$1*****@') END""")

run(f"""CREATE OR REPLACE FUNCTION ops.mask_phone(phone STRING)
RETURNS STRING
COMMENT 'Column mask: show brand contact phone only to leadership and data engineering.'
RETURN CASE WHEN is_account_group_member('{LEADERSHIP}') OR is_account_group_member('{DATA_ENG}') THEN phone
            ELSE concat('***-***-', right(phone, 4)) END""")

display(spark.sql("SELECT * FROM ops.region_access"))
```

**Output:**
```
CREATE TABLE IF NOT EXISTS ops.region_access (group_name STRING, sales_region STRING)
INSERT OVERWRITE ops.region_access VALUES ('cedip_npm_sellers_east', 'East'), ('cedip_npm_sellers_central', 'Central'), ('cedip_npm_sellers_west', 'West'), ('ce
CREATE OR REPLACE FUNCTION ops.region_filter(row_region STRING)
CREATE OR REPLACE FUNCTION ops.mask_email(email STRING)
CREATE OR REPLACE FUNCTION ops.mask_phone(phone STRING)
```

**Output:**

| group_name | sales_region |
|---|---|
| cedip_npm_sellers_east | East |
| cedip_npm_sellers_central | Central |
| cedip_npm_sellers_west | West |
| cedip_npm_sellers_canada | Canada |

 ## Grants, tags (phase = post)

```python
if PHASE == "post":
    readers = [LEADERSHIP] + list(SELLER_GROUPS.values())
    run(f"GRANT ALL PRIVILEGES ON CATALOG {CATALOG} TO `{DATA_ENG}`")
    for g in readers:
        run(f"GRANT USE CATALOG ON CATALOG {CATALOG} TO `{g}`")
        run(f"GRANT USE SCHEMA, SELECT ON SCHEMA {CATALOG}.gold TO `{g}`")
    run(f"GRANT USE SCHEMA, SELECT ON SCHEMA {CATALOG}.silver TO `{LEADERSHIP}`")
    for g in readers:  # policy functions are evaluated by the engine, readers need EXECUTE on the schema's functions
        run(f"GRANT USE SCHEMA ON SCHEMA {CATALOG}.ops TO `{g}`")
        run(f"GRANT EXECUTE ON FUNCTION {CATALOG}.ops.region_filter TO `{g}`")

    tags = {
        "gold.fct_campaign": {"domain": "retail_media", "sensitivity": "brand_confidential", "row_filter": "sales_region"},
        "gold.fct_jbp_commitment": {"domain": "retail_media", "sensitivity": "brand_confidential", "row_filter": "sales_region"},
        "gold.fct_campaign_stage": {"domain": "retail_media", "sensitivity": "brand_confidential", "row_filter": "sales_region"},
        "gold.dim_contact": {"domain": "retail_media", "pii": "contact"},
        "silver.sfdc_contact": {"domain": "retail_media", "pii": "contact"},
        "gold.dim_advertiser": {"domain": "retail_media"},
        "gold.dim_seller": {"domain": "retail_media"},
    }
    for t, tg in tags.items():
        kv = ", ".join(f"'{k}' = '{v}'" for k, v in tg.items())
        kind = "STREAMING TABLE" if t.startswith("silver") else "MATERIALIZED VIEW"
        for stmt in (f"ALTER {kind} {CATALOG}.{t} SET TAGS ({kv})", f"ALTER TABLE {CATALOG}.{t} SET TAGS ({kv})"):
            try:
                run(stmt)
                break
            except Exception as e:
                print(f"  skipped ({type(e).__name__}): {str(e).splitlines()[0][:140]}")
    for col in ("Email", "Phone"):
        for kind in ("STREAMING TABLE", "TABLE"):
            try:
                run(f"ALTER {kind} {CATALOG}.silver.sfdc_contact ALTER COLUMN {col} SET TAGS ('pii' = '{col.lower()}')")
                break
            except Exception as e:
                print(f"  skipped ({type(e).__name__}): {str(e).splitlines()[0][:140]}")

    display(spark.sql(f"SHOW GRANTS ON SCHEMA {CATALOG}.gold"))
    display(spark.sql(f"""SELECT catalog_name, schema_name, table_name, tag_name, tag_value
                          FROM {CATALOG}.information_schema.table_tags ORDER BY schema_name, table_name, tag_name"""))
```

**Output:**
```
GRANT ALL PRIVILEGES ON CATALOG cedip_febar_catalog TO `cedip_npm_data_engineering`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_media_leadership`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_media_leadership`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_east`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_east`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_central`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_central`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_west`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_west`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_canada`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_canada`
GRANT USE SCHEMA, SELECT ON SCHEMA cedip_febar_catalog.silver TO `cedip_npm_media_leadership`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.ops TO `cedip_npm_media_leadership`
GRANT EXECUTE ON FUNCTION cedip_febar_catalog.ops.region_filter TO `cedip_npm_media_leadership`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.ops TO `cedip_npm_sellers_east`
GRANT EXECUTE ON FUNCTION cedip_febar_catalog.ops.region_filter TO `cedip_npm_sellers_east`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.ops TO `cedip_npm_sellers_central`
GRANT EXECUTE ON FUNCTION cedip_febar_catalog.ops.region_filter TO `cedip_npm_sellers_central`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.ops TO `cedip_npm_sellers_west`
GRANT EXECUTE ON FUNCTION cedip_febar_catalog.ops.region_filter TO `cedip_npm_sellers_west`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.ops TO `cedip_npm_sellers_canada`
GRANT EXECUTE ON FUNCTION cedip_febar_catalog.ops.region_filter TO `cedip_npm_sellers_canada`
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.fct_campaign SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 'sales_r
  skipped (AnalysisException): [RequestId=6289051e-b056-4ab4-bc2c-ece2104e1206 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER TABLE cedip_febar_catalog.gold.fct_campaign SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 'sales_region')
  skipped (AnalysisException): [RequestId=a5c36cd0-39ca-4753-973b-af5ba1fd7e96 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.fct_jbp_commitment SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 's
  skipped (AnalysisException): [RequestId=18a7800c-2095-4778-8ba2-a7e128b9bc9a ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER TABLE cedip_febar_catalog.gold.fct_jbp_commitment SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 'sales_region'
  skipped (AnalysisException): [RequestId=148dbde4-c904-4224-9b1f-d6679dce4e6c ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.fct_campaign_stage SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 's
  skipped (AnalysisException): [RequestId=6a86c226-b86a-477c-9ecf-b474d63a524d ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER TABLE cedip_febar_catalog.gold.fct_campaign_stage SET TAGS ('domain' = 'retail_media', 'sensitivity' = 'brand_confidential', 'row_filter' = 'sales_region'
  skipped (AnalysisException): [RequestId=3153d7d8-5ece-40dd-93d3-9856716a2408 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value brand_confiden
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.dim_contact SET TAGS ('domain' = 'retail_media', 'pii' = 'contact')
  skipped (AnalysisException): [RequestId=a24715fc-74ee-486e-9f70-e95176ff4c67 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value contact is not
ALTER TABLE cedip_febar_catalog.gold.dim_contact SET TAGS ('domain' = 'retail_media', 'pii' = 'contact')
  skipped (AnalysisException): [RequestId=b98ba0fc-2c24-424c-84f1-d01b25cded00 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value contact is not
ALTER STREAMING TABLE cedip_febar_catalog.silver.sfdc_contact SET TAGS ('domain' = 'retail_media', 'pii' = 'contact')
  skipped (AnalysisException): [RequestId=3f089a9f-4859-4d2f-b2b6-8e62088f0deb ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value contact is not
ALTER TABLE cedip_febar_catalog.silver.sfdc_contact SET TAGS ('domain' = 'retail_media', 'pii' = 'contact')
  skipped (AnalysisException): [RequestId=9002d7fd-c89b-4c07-bfc8-4dc589db0332 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value contact is not
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.dim_advertiser SET TAGS ('domain' = 'retail_media')
ALTER MATERIALIZED VIEW cedip_febar_catalog.gold.dim_seller SET TAGS ('domain' = 'retail_media')
ALTER STREAMING TABLE cedip_febar_catalog.silver.sfdc_contact ALTER COLUMN Email SET TAGS ('pii' = 'email')
  skipped (AnalysisException): [RequestId=db5e44a2-ce9f-4575-93f7-13ccc7ebf4e6 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value email is not a
ALTER TABLE cedip_febar_catalog.silver.sfdc_contact ALTER COLUMN Email SET TAGS ('pii' = 'email')
  skipped (AnalysisException): [RequestId=7ab9b392-752b-46be-be40-20ee0104a491 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_POLICY_VALUE_NOT_ALLOWED] Tag value email is not a
ALTER STREAMING TABLE cedip_febar_catalog.silver.sfdc_contact ALTER COLUMN Phone SET TAGS ('pii' = 'phone')
  skipped (AnalysisException): [RequestId=e93c16e9-2119-4ba6-9989-348449288184 ErrorClass=INVALID_PARAMETER_VALUE.UC_TAG_
```

**Output:**

| Principal | ActionType | ObjectType | ObjectKey |
|---|---|---|---|
| guy.livni@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| rupesh.maharjan@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| cedip_npm_media_leadership | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_media_leadership | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_canada | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_canada | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_east | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_east | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_west | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_west | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_central | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_central | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_data_engineering | ALL PRIVILEGES | CATALOG | cedip_febar_catalog |
| carlos.dip@databricks.com | ALL PRIVILEGES | CATALOG | cedip_febar_catalog |
| carlos.dip@databricks.com | MANAGE | CATALOG | cedip_febar_catalog |
| logan.rupert@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| evan.oneill@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| ali.karaouzene@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |

**Output:**

| catalog_name | schema_name | table_name | tag_name | tag_value |
|---|---|---|---|---|
| cedip_febar_catalog | gold | dim_advertiser | domain | retail_media |
| cedip_febar_catalog | gold | dim_seller | domain | retail_media |
