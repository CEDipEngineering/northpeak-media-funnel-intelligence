"""
NorthPeak Media+ · Lakeflow Declarative Pipeline · Bronze + Silver

Bronze: Auto Loader ingests the raw Salesforce (Bulk API CSV) and ad-platform extracts from the
        Unity Catalog landing volume, as-is, with file lineage columns.
Silver: typed + validated (expectations), and kept current with AUTO CDC keyed on the Salesforce Id and
        sequenced by SystemModstamp (SCD1), so daily incremental extracts upsert and deletes apply.
        Opportunities (JBP commitments) are kept as SCD Type 2 to preserve stage / amount history.
"""
from pyspark import pipelines as dp
from pyspark.sql import functions as F

CATALOG = spark.conf.get("catalog")
LANDING = f"/Volumes/{CATALOG}/raw/landing"
B, S = f"{CATALOG}.bronze", f"{CATALOG}.silver"

SFDC_OBJECTS = {
    "User": "sfdc_user",
    "Account": "sfdc_account",
    "Contact": "sfdc_contact",
    "Opportunity": "sfdc_opportunity",
    "Media_Campaign__c": "sfdc_media_campaign",
    "Media_Campaign__History": "sfdc_media_campaign_history",
    "Task": "sfdc_task",
}


def autoload_csv(path: str):
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "csv")
        .option("header", "true")
        .option("escape", '"')
        .option("multiLine", "true")
        .option("cloudFiles.inferColumnTypes", "false")
        .option("rescuedDataColumn", "_rescued_data")
        .load(path)
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_file_modification_time", F.col("_metadata.file_modification_time"))
        .withColumn("_ingested_at", F.current_timestamp())
    )


# ---------------------------------------------------------------- BRONZE
def make_bronze(obj: str, table: str):
    @dp.table(
        name=f"{B}.{table}",
        comment=f"Raw Salesforce `{obj}` records as landed from Bulk API extracts (strings, file lineage).",
        table_properties={"quality": "bronze", "source_system": "salesforce"},
    )
    def _bronze():
        return autoload_csv(f"{LANDING}/sfdc/{obj}/")


for _obj, _tbl in SFDC_OBJECTS.items():
    make_bronze(_obj, _tbl)


@dp.table(
    name=f"{B}.adplatform_delivery",
    comment="Raw NorthPeak Media+ ad platform daily delivery (campaign x placement) as landed.",
    table_properties={"quality": "bronze", "source_system": "ad_platform"},
)
def adplatform_delivery():
    return autoload_csv(f"{LANDING}/adplatform/delivery/")


# ---------------------------------------------------------------- SILVER helpers
def ts(c):
    return F.to_timestamp(F.col(c), "yyyy-MM-dd'T'HH:mm:ss.SSSX")


def boolcol(c):
    return F.lower(F.col(c)) == F.lit("true")


def scd1(target: str, source: str, comment: str, track_deletes=True):
    dp.create_streaming_table(name=f"{S}.{target}", comment=comment, table_properties={"quality": "silver"})
    dp.create_auto_cdc_flow(
        target=f"{S}.{target}",
        source=source,
        keys=["Id"],
        sequence_by=F.col("SystemModstamp"),
        apply_as_deletes=F.expr("IsDeleted = true") if track_deletes else None,
        except_column_list=["IsDeleted"],
        stored_as_scd_type=1,
    )


# ---------------------------------------------------------------- SILVER: users / accounts / contacts
@dp.view(name="v_user_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
def v_user_clean():
    return spark.readStream.table(f"{B}.sfdc_user").select(
        "Id", "FirstName", "LastName", "Name", "Email", "Title", "Department", "Sales_Region__c", "ManagerId",
        boolcol("IsActive").alias("IsActive"), ts("CreatedDate").alias("CreatedDate"),
        ts("SystemModstamp").alias("SystemModstamp"), boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_user", "v_user_clean", "Salesforce users: NorthPeak Media+ sellers and sales leadership (current state).")


@dp.view(name="v_account_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
@dp.expect("known_tier", "Advertiser_Tier__c IN ('Strategic','Key','Growth','Emerging')")
def v_account_clean():
    return spark.readStream.table(f"{B}.sfdc_account").select(
        "Id", "Name", "Type", "Industry", "Category__c", "Advertiser_Tier__c", "Sales_Region__c", "OwnerId",
        "Agency_of_Record__c", "BillingState", "BillingCountry", "Website",
        F.col("AnnualRevenue").cast("double").alias("AnnualRevenue"), ts("CreatedDate").alias("CreatedDate"),
        ts("SystemModstamp").alias("SystemModstamp"), boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_account", "v_account_clean", "Advertiser accounts (CPG brands) from Salesforce, current state.")


@dp.view(name="v_contact_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
@dp.expect_or_drop("has_account", "AccountId IS NOT NULL")
def v_contact_clean():
    return spark.readStream.table(f"{B}.sfdc_contact").select(
        "Id", "AccountId", "FirstName", "LastName", "Title", "Email", "Phone",
        ts("CreatedDate").alias("CreatedDate"), ts("SystemModstamp").alias("SystemModstamp"),
        boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_contact", "v_contact_clean", "Brand-side contacts (PII: email, phone) from Salesforce, current state.")


# ---------------------------------------------------------------- SILVER: opportunities (JBP) as SCD2
@dp.view(name="v_opportunity_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
@dp.expect_or_drop("positive_amount", "Amount > 0")
@dp.expect("valid_stage", "StageName IN ('Prospecting','Needs Analysis','Proposal','Negotiation','Closed Won','Closed Lost')")
def v_opportunity_clean():
    return spark.readStream.table(f"{B}.sfdc_opportunity").select(
        "Id", "AccountId", "OwnerId", "Name", "Type", "StageName",
        F.col("Amount").cast("decimal(18,2)").alias("Amount"), F.col("Probability").cast("int").alias("Probability"),
        "ForecastCategoryName", F.to_date("CloseDate").alias("CloseDate"), "Fiscal_Year__c",
        F.to_date("Commitment_Start__c").alias("Commitment_Start__c"),
        F.to_date("Commitment_End__c").alias("Commitment_End__c"), "LossReason__c",
        ts("CreatedDate").alias("CreatedDate"), ts("LastModifiedDate").alias("LastModifiedDate"),
        ts("SystemModstamp").alias("SystemModstamp"), boolcol("IsDeleted").alias("IsDeleted"))


dp.create_streaming_table(
    name=f"{S}.sfdc_opportunity_history",
    comment="JBP commitments & incremental ad deals (Salesforce Opportunity) as SCD Type 2: one row per version of "
            "stage / amount / forecast category / close date. Current rows have __END_AT IS NULL.",
    table_properties={"quality": "silver"},
)
dp.create_auto_cdc_flow(
    target=f"{S}.sfdc_opportunity_history",
    source="v_opportunity_clean",
    keys=["Id"],
    sequence_by=F.col("SystemModstamp"),
    apply_as_deletes=F.expr("IsDeleted = true"),
    except_column_list=["IsDeleted"],
    stored_as_scd_type=2,
    track_history_column_list=["StageName", "Amount", "ForecastCategoryName", "CloseDate", "Probability"],
)


# ---------------------------------------------------------------- SILVER: media campaigns (UCO-style child records)
@dp.view(name="v_media_campaign_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
@dp.expect_or_drop("has_opportunity", "Opportunity__c IS NOT NULL")
@dp.expect_or_drop("non_negative_budget", "Planned_Budget__c >= 0")
@dp.expect_or_drop("valid_stage", "Stage__c IN ('C1 - Brief Received','C2 - Planning','C3 - Proposal & Measurement',"
                                  "'C4 - IO Negotiation','C5 - IO Signed','C6 - Live','Completed','Lost')")
@dp.expect("flight_dates_ordered", "Flight_End__c >= Flight_Start__c")
def v_media_campaign_clean():
    return spark.readStream.table(f"{B}.sfdc_media_campaign").select(
        "Id", F.regexp_replace("Name", "'S ", "'s ").alias("Name"), "Opportunity__c", "Account__c", "OwnerId", "Stage__c",
        ts("Stage_Entered_Date__c").alias("Stage_Entered_Date__c"), "Ad_Product__c", "Measurement_Path__c",
        "Primary_Competitor__c", F.col("Planned_Budget__c").cast("decimal(18,2)").alias("Planned_Budget__c"),
        F.to_date("Flight_Start__c").alias("Flight_Start__c"), F.to_date("Flight_End__c").alias("Flight_End__c"),
        boolcol("Event_Anchored__c").alias("Event_Anchored__c"), "Creative_Status__c", "Health__c", "Blocker__c",
        "Lost_Reason__c", boolcol("Replacement_Campaign__c").alias("Replacement_Campaign__c"),
        ts("CreatedDate").alias("CreatedDate"), ts("LastModifiedDate").alias("LastModifiedDate"),
        ts("SystemModstamp").alias("SystemModstamp"), boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_media_campaign", "v_media_campaign_clean",
     "Media campaigns (custom object Media_Campaign__c): children of a JBP Opportunity that move C1 -> C6 and "
     "realize the commitment as delivered spend. Current state, deduplicated by Id / SystemModstamp.")


@dp.view(name="v_campaign_history_clean")
@dp.expect_or_drop("stage_field_only", "Field = 'Stage__c'")
@dp.expect_or_drop("has_parent", "ParentId IS NOT NULL")
def v_campaign_history_clean():
    return spark.readStream.table(f"{B}.sfdc_media_campaign_history").select(
        "Id", "ParentId", "Field", "OldValue", "NewValue", "CreatedById",
        ts("CreatedDate").alias("CreatedDate"), ts("CreatedDate").alias("SystemModstamp"),
        boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_media_campaign_stage_event", "v_campaign_history_clean",
     "Field history for Media_Campaign__c.Stage__c: one row per stage transition (old -> new) with timestamp.")


@dp.view(name="v_task_clean")
@dp.expect_or_drop("valid_id", "Id IS NOT NULL AND length(Id) = 18")
@dp.expect_or_drop("has_related_record", "WhatId IS NOT NULL")
def v_task_clean():
    return spark.readStream.table(f"{B}.sfdc_task").select(
        "Id", "WhatId", "WhoId", "OwnerId", "Subject", "Type", "Status", "Priority",
        F.to_date("ActivityDate").alias("ActivityDate"), "Description", ts("CreatedDate").alias("CreatedDate"),
        ts("SystemModstamp").alias("SystemModstamp"), boolcol("IsDeleted").alias("IsDeleted"))


scd1("sfdc_task", "v_task_clean",
     "Seller activities (calls, meetings, emails) logged against media campaigns. Description holds the seller's notes.")


# ---------------------------------------------------------------- SILVER: ad delivery
@dp.table(
    name=f"{S}.ad_delivery_daily",
    comment="Daily delivered impressions, clicks, spend and attributed sales per campaign and placement (USD).",
    table_properties={"quality": "silver"},
)
@dp.expect_or_drop("has_campaign", "sfdc_campaign_id IS NOT NULL")
@dp.expect_or_drop("non_negative_spend", "spend_usd >= 0")
@dp.expect("impressions_present", "impressions > 0 OR spend_usd = 0")
def ad_delivery_daily():
    return spark.readStream.table(f"{B}.adplatform_delivery").select(
        F.to_date("report_date").alias("report_date"), "io_number", "sfdc_campaign_id", "ad_product", "placement",
        F.col("impressions").cast("bigint").alias("impressions"), F.col("clicks").cast("bigint").alias("clicks"),
        F.col("spend_usd").cast("decimal(18,2)").alias("spend_usd"),
        F.col("attributed_sales_usd").cast("decimal(18,2)").alias("attributed_sales_usd"),
        "_source_file")
