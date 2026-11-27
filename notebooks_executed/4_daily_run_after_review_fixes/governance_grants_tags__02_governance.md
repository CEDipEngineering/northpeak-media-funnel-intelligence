# Executed notebook: 02_governance (task governance_grants_tags, run 111278547853638)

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
        run(f"GRANT USE SCHEMA ON SCHEMA {CATALOG}.gold TO `{g}`")
    run(f"GRANT SELECT ON SCHEMA {CATALOG}.gold TO `{LEADERSHIP}`")
    # Sellers get SELECT only on governed objects: row-filtered by region, masked, or non-sensitive dimensions.
    # No schema-wide SELECT, so a new gold table is invisible to sellers until it is governed and added here.
    SELLER_TABLES = ["fct_campaign", "fct_campaign_stage", "fct_jbp_commitment", "fct_jbp_pipeline", "note_insights",
                     "campaign_360", "jbp_commit_forecast", "mv_commit_realization", "mv_campaign_funnel",
                     "dim_contact", "dim_advertiser", "dim_seller", "data_freshness"]
    existing = {r.tableName for r in spark.sql(f"SHOW TABLES IN {CATALOG}.gold").collect()}
    for g in SELLER_GROUPS.values():
        try:
            run(f"REVOKE SELECT ON SCHEMA {CATALOG}.gold FROM `{g}`")
        except Exception as e:
            print(f"  revoke skipped: {str(e).splitlines()[0][:120]}")
        for t in SELLER_TABLES:
            if t in existing:  # tables built later in the job grant themselves (03, 07)
                run(f"GRANT SELECT ON TABLE {CATALOG}.gold.{t} TO `{g}`")
    run(f"GRANT USE SCHEMA, SELECT ON SCHEMA {CATALOG}.silver TO `{LEADERSHIP}`")
    for g in readers:  # policy functions are evaluated by the engine, readers need EXECUTE on the schema's functions
        run(f"GRANT USE SCHEMA ON SCHEMA {CATALOG}.ops TO `{g}`")
        run(f"GRANT EXECUTE ON FUNCTION {CATALOG}.ops.region_filter TO `{g}`")

    tags = {
        # `sensitivity` and `pii` are governed tags on this account: use their allowed values
        "gold.fct_campaign": {"domain": "retail_media", "sensitivity": "BUS.Proprietary", "row_filter": "region"},
        "gold.fct_jbp_commitment": {"domain": "retail_media", "sensitivity": "BUS.Proprietary", "row_filter": "region"},
        "gold.fct_campaign_stage": {"domain": "retail_media", "sensitivity": "BUS.Proprietary", "row_filter": "region"},
        "gold.fct_jbp_pipeline": {"domain": "retail_media", "sensitivity": "BUS.Proprietary", "row_filter": "region"},
        "gold.dim_contact": {"domain": "retail_media", "pii": "GENERAL"},
        "silver.sfdc_contact": {"domain": "retail_media", "pii": "GENERAL"},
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
        else:
            raise RuntimeError(f"could not tag {t}")  # fail loudly: governance claims must hold
    for col in ("Email", "Phone"):
        for kind in ("STREAMING TABLE", "TABLE"):
            try:
                run(f"ALTER {kind} {CATALOG}.silver.sfdc_contact ALTER COLUMN {col} SET TAGS ('pii' = '{col.upper()}')")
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
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_media_leadership`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_east`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_east`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_central`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_central`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_west`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_west`
GRANT USE CATALOG ON CATALOG cedip_febar_catalog TO `cedip_npm_sellers_canada`
GRANT USE SCHEMA ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_sellers_canada`
GRANT SELECT ON SCHEMA cedip_febar_catalog.gold TO `cedip_npm_media_leadership`
REVOKE SELECT ON SCHEMA cedip_febar_catalog.gold FROM `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign_stage TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_commitment TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_pipeline TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.note_insights TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.campaign_360 TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.jbp_commit_forecast TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_commit_realization TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_campaign_funnel TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_contact TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_advertiser TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_seller TO `cedip_npm_sellers_east`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.data_freshness TO `cedip_npm_sellers_east`
REVOKE SELECT ON SCHEMA cedip_febar_catalog.gold FROM `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign_stage TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_commitment TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_pipeline TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.note_insights TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.campaign_360 TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.jbp_commit_forecast TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_commit_realization TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_campaign_funnel TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_contact TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_advertiser TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_seller TO `cedip_npm_sellers_central`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.data_freshness TO `cedip_npm_sellers_central`
REVOKE SELECT ON SCHEMA cedip_febar_catalog.gold FROM `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign_stage TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_commitment TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_pipeline TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.note_insights TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.campaign_360 TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.jbp_commit_forecast TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_commit_realization TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_campaign_funnel TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_contact TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_advertiser TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_seller TO `cedip_npm_sellers_west`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.data_freshness TO `cedip_npm_sellers_west`
REVOKE SELECT ON SCHEMA cedip_febar_catalog.gold FROM `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_campaign_stage TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_commitment TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.fct_jbp_pipeline TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.note_insights TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.campaign_360 TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.jbp_commit_forecast TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_commit_realization TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.mv_campaign_funnel TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_contact TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_advertiser TO `cedip_npm_sellers_canada`
GRANT SELECT ON TABLE cedip_febar_catalog.gold.dim_seller TO `cedip_npm_sellers_canada`
GRA
```

**Output:**

| Principal | ActionType | ObjectType | ObjectKey |
|---|---|---|---|
| guy.livni@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| rupesh.maharjan@databricks.com | READ METADATA | METASTORE | metastore_aws_us_east_2_vending_machine |
| cedip_npm_media_leadership | SELECT | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_media_leadership | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_canada | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_east | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
| cedip_npm_sellers_west | USE SCHEMA | SCHEMA | cedip_febar_catalog.gold |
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
| cedip_febar_catalog | gold | dim_contact | domain | retail_media |
| cedip_febar_catalog | gold | dim_contact | pii | GENERAL |
| cedip_febar_catalog | gold | dim_seller | domain | retail_media |
| cedip_febar_catalog | gold | fct_campaign | domain | retail_media |
| cedip_febar_catalog | gold | fct_campaign | row_filter | region |
| cedip_febar_catalog | gold | fct_campaign | sensitivity | BUS.Proprietary |
| cedip_febar_catalog | gold | fct_campaign_stage | domain | retail_media |
| cedip_febar_catalog | gold | fct_campaign_stage | row_filter | region |
| cedip_febar_catalog | gold | fct_campaign_stage | sensitivity | BUS.Proprietary |
| cedip_febar_catalog | gold | fct_jbp_commitment | domain | retail_media |
| cedip_febar_catalog | gold | fct_jbp_commitment | row_filter | region |
| cedip_febar_catalog | gold | fct_jbp_commitment | sensitivity | BUS.Proprietary |
| cedip_febar_catalog | gold | fct_jbp_pipeline | domain | retail_media |
| cedip_febar_catalog | gold | fct_jbp_pipeline | row_filter | region |
| cedip_febar_catalog | gold | fct_jbp_pipeline | sensitivity | BUS.Proprietary |
| cedip_febar_catalog | silver | sfdc_contact | domain | retail_media |
| cedip_febar_catalog | silver | sfdc_contact | pii | GENERAL |
