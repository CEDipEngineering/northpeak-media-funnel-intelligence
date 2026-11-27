-- NorthPeak Media+ · Lakeflow Declarative Pipeline · Gold (materialized views)
-- Business-ready funnel facts. NorthPeak fiscal year runs Feb -> Jan and is named by its ending year (FY27 = Feb 2026 - Jan 2027).

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.data_freshness
COMMENT 'As-of timestamps of the latest Salesforce and ad platform data in the lakehouse.'
AS SELECT
  (SELECT max(SystemModstamp) FROM ${catalog}.silver.sfdc_media_campaign) AS sfdc_as_of,
  (SELECT max(report_date) FROM ${catalog}.silver.ad_delivery_daily)       AS delivery_as_of,
  (SELECT count(*) FROM ${catalog}.silver.sfdc_media_campaign)            AS campaign_count;

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.dim_seller
COMMENT 'NorthPeak Media+ sellers (Account Directors) and their sales leadership, with region.'
AS SELECT
  u.Id AS seller_id, u.Name AS seller_name, u.Email AS seller_email, u.Title AS seller_title,
  u.Sales_Region__c AS sales_region, m.Name AS manager_name, u.CreatedDate AS hire_date,
  round(datediff(current_date(), u.CreatedDate) / 365.25, 1) AS tenure_years
FROM ${catalog}.silver.sfdc_user u
LEFT JOIN ${catalog}.silver.sfdc_user m ON u.ManagerId = m.Id;

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.dim_advertiser
COMMENT 'Advertiser accounts (CPG brands) with category, tier, region, agency and owning seller.'
AS SELECT
  a.Id AS advertiser_id, a.Name AS advertiser_name, a.Category__c AS category, a.Advertiser_Tier__c AS advertiser_tier,
  a.Sales_Region__c AS sales_region, a.Agency_of_Record__c AS agency, a.BillingState AS billing_state,
  a.BillingCountry AS billing_country, a.OwnerId AS seller_id, s.seller_name
FROM ${catalog}.silver.sfdc_account a
LEFT JOIN ${catalog}.gold.dim_seller s ON a.OwnerId = s.seller_id;

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.dim_contact (
  contact_id STRING, advertiser_id STRING, first_name STRING, last_name STRING, title STRING,
  email STRING MASK ${catalog}.ops.mask_email COMMENT 'PII: brand contact email (masked)',
  phone STRING MASK ${catalog}.ops.mask_phone COMMENT 'PII: brand contact phone (masked)')
COMMENT 'Brand-side contacts. Email and phone are PII and masked for non-privileged users.'
AS SELECT Id AS contact_id, AccountId AS advertiser_id, FirstName AS first_name, LastName AS last_name,
          Title AS title, Email AS email, Phone AS phone
FROM ${catalog}.silver.sfdc_contact;

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.fct_campaign_stage
WITH ROW FILTER ${catalog}.ops.region_filter ON (sales_region)
COMMENT 'One row per campaign per funnel stage visited (C1..C6): entry/exit time, days in stage and stage outcome (Advanced / Lost / Open). Grain for funnel conversion and velocity.'
AS WITH entries AS (
  SELECT Id AS campaign_id, 'C1 - Brief Received' AS stage, CreatedDate AS entered_at
  FROM ${catalog}.silver.sfdc_media_campaign
  UNION ALL
  SELECT ParentId, NewValue, CreatedDate FROM ${catalog}.silver.sfdc_media_campaign_stage_event
), seq AS (
  SELECT *, lead(stage) OVER (PARTITION BY campaign_id ORDER BY entered_at) AS next_stage,
            lead(entered_at) OVER (PARTITION BY campaign_id ORDER BY entered_at) AS exited_at
  FROM entries
), asof AS (SELECT max(SystemModstamp) AS as_of FROM ${catalog}.silver.sfdc_media_campaign)
SELECT
  s.campaign_id, s.stage, cast(substr(s.stage, 2, 1) AS INT) AS stage_order, s.entered_at, s.exited_at, s.next_stage,
  CASE WHEN s.next_stage IS NULL THEN 'Open' WHEN s.next_stage = 'Lost' THEN 'Lost' ELSE 'Advanced' END AS stage_outcome,
  round((unix_timestamp(coalesce(s.exited_at, a.as_of)) - unix_timestamp(s.entered_at)) / 86400, 1) AS days_in_stage,
  o.Fiscal_Year__c AS fiscal_year,
  -- fiscal year AND quarter both from the stage-entry date (FY runs Feb-Jan: Feb 2026 + 11 months = Jan 2027 -> FY27)
  concat('FY', right(cast(year(add_months(s.entered_at, 11)) AS STRING), 2), ' Q',
         cast(floor(((month(s.entered_at) + 10) % 12) / 3) + 1 AS STRING)) AS fiscal_quarter_entered,
  c.Name AS campaign_name, c.Planned_Budget__c AS planned_budget, c.Ad_Product__c AS ad_product,
  c.Measurement_Path__c AS measurement_path, c.Primary_Competitor__c AS primary_competitor,
  d.advertiser_id, d.advertiser_name, d.category, d.advertiser_tier, d.sales_region, c.OwnerId AS seller_id, sl.seller_name
FROM seq s
JOIN ${catalog}.silver.sfdc_media_campaign c ON s.campaign_id = c.Id
JOIN ${catalog}.silver.sfdc_opportunity_history o ON c.Opportunity__c = o.Id AND o.`__END_AT` IS NULL
LEFT JOIN ${catalog}.gold.dim_advertiser d ON c.Account__c = d.advertiser_id
LEFT JOIN ${catalog}.gold.dim_seller sl ON c.OwnerId = sl.seller_id
CROSS JOIN asof a
WHERE s.stage NOT IN ('Lost', 'Completed');

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.fct_campaign
WITH ROW FILTER ${catalog}.ops.region_filter ON (sales_region)
COMMENT 'One row per media campaign: current stage, budget, flight, delivery to date, activity recency and outcome.'
AS WITH asof AS (SELECT max(SystemModstamp) AS as_of FROM ${catalog}.silver.sfdc_media_campaign),
deliv AS (
  SELECT sfdc_campaign_id AS campaign_id, sum(spend_usd) AS delivered_spend, sum(impressions) AS impressions,
         sum(clicks) AS clicks, sum(attributed_sales_usd) AS attributed_sales,
         min(report_date) AS first_delivery_date, max(report_date) AS last_delivery_date
  FROM ${catalog}.silver.ad_delivery_daily GROUP BY 1
), act AS (
  SELECT t.WhatId AS campaign_id, max(t.CreatedDate) AS last_activity_at,
         count_if(t.CreatedDate >= a.as_of - INTERVAL 14 DAYS) AS activities_14d,
         count_if(t.CreatedDate >= a.as_of - INTERVAL 30 DAYS) AS activities_30d,
         count(*) AS activities_total, count(t.Description) AS notes_total
  FROM ${catalog}.silver.sfdc_task t CROSS JOIN asof a GROUP BY 1
), live AS (
  SELECT campaign_id, min(entered_at) AS live_at FROM ${catalog}.gold.fct_campaign_stage WHERE stage = 'C6 - Live' GROUP BY 1
)
SELECT
  c.Id AS campaign_id, c.Name AS campaign_name, c.Opportunity__c AS jbp_id, o.Name AS jbp_name, o.Fiscal_Year__c AS fiscal_year,
  d.advertiser_id, d.advertiser_name, d.category, d.advertiser_tier, d.sales_region, c.OwnerId AS seller_id, s.seller_name,
  c.Stage__c AS stage,
  CASE WHEN c.Stage__c IN ('Completed', 'Lost') THEN c.Stage__c WHEN c.Stage__c = 'C6 - Live' THEN 'Live' ELSE 'Open' END AS status,
  c.Stage_Entered_Date__c AS stage_entered_at,
  round((unix_timestamp(a.as_of) - unix_timestamp(c.Stage_Entered_Date__c)) / 86400, 1) AS days_in_current_stage,
  c.Ad_Product__c AS ad_product, c.Measurement_Path__c AS measurement_path, c.Primary_Competitor__c AS primary_competitor,
  c.Creative_Status__c AS creative_status, c.Health__c AS seller_health, c.Blocker__c AS seller_tagged_blocker,
  c.Lost_Reason__c AS lost_reason, c.Event_Anchored__c AS event_anchored, c.Replacement_Campaign__c AS is_replacement,
  c.Planned_Budget__c AS planned_budget, c.Flight_Start__c AS flight_start, c.Flight_End__c AS flight_end,
  c.CreatedDate AS created_at, l.live_at,
  round((unix_timestamp(l.live_at) - unix_timestamp(c.CreatedDate)) / 86400, 1) AS days_brief_to_live,
  coalesce(dv.delivered_spend, 0) AS delivered_spend, coalesce(dv.impressions, 0) AS impressions,
  coalesce(dv.clicks, 0) AS clicks, coalesce(dv.attributed_sales, 0) AS attributed_sales,
  round(coalesce(dv.attributed_sales, 0) / nullif(dv.delivered_spend, 0), 2) AS roas,
  dv.first_delivery_date, dv.last_delivery_date,
  ac.last_activity_at, round((unix_timestamp(a.as_of) - unix_timestamp(ac.last_activity_at)) / 86400, 1) AS days_since_last_activity,
  coalesce(ac.activities_14d, 0) AS activities_14d, coalesce(ac.activities_30d, 0) AS activities_30d,
  coalesce(ac.activities_total, 0) AS activities_total, coalesce(ac.notes_total, 0) AS notes_total, a.as_of
FROM ${catalog}.silver.sfdc_media_campaign c
JOIN ${catalog}.silver.sfdc_opportunity_history o ON c.Opportunity__c = o.Id AND o.`__END_AT` IS NULL
LEFT JOIN ${catalog}.gold.dim_advertiser d ON c.Account__c = d.advertiser_id
LEFT JOIN ${catalog}.gold.dim_seller s ON c.OwnerId = s.seller_id
LEFT JOIN deliv dv ON dv.campaign_id = c.Id
LEFT JOIN act ac ON ac.campaign_id = c.Id
LEFT JOIN live l ON l.campaign_id = c.Id
CROSS JOIN asof a;

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.fct_jbp_commitment
WITH ROW FILTER ${catalog}.ops.region_filter ON (sales_region)
COMMENT 'One row per won JBP / incremental commitment (Salesforce Opportunity): committed $, planned, booked (IO signed), delivered to date, lost, and commit realization to date.'
AS WITH asof AS (SELECT max(SystemModstamp) AS as_of FROM ${catalog}.silver.sfdc_media_campaign),
camp AS (
  SELECT jbp_id,
         count(*) AS campaigns, count_if(status = 'Open') AS open_campaigns, count_if(status = 'Lost') AS lost_campaigns,
         sum(planned_budget) AS planned_budget_total,
         sum(CASE WHEN status <> 'Lost' THEN planned_budget ELSE 0 END) AS planned_budget_active,
         sum(CASE WHEN status = 'Open' THEN planned_budget ELSE 0 END) AS open_pipeline_budget,
         sum(CASE WHEN stage IN ('C5 - IO Signed', 'C6 - Live', 'Completed') THEN planned_budget ELSE 0 END) AS booked_budget,
         sum(CASE WHEN status = 'Lost' THEN planned_budget ELSE 0 END) AS lost_budget,
         sum(delivered_spend) AS delivered_spend
  FROM ${catalog}.gold.fct_campaign GROUP BY 1
)
SELECT
  o.Id AS jbp_id, o.Name AS jbp_name, o.Type AS deal_type, o.Fiscal_Year__c AS fiscal_year,
  o.Commitment_Start__c AS commitment_start, o.Commitment_End__c AS commitment_end, o.CloseDate AS close_date,
  d.advertiser_id, d.advertiser_name, d.category, d.advertiser_tier, d.sales_region, o.OwnerId AS seller_id, s.seller_name,
  o.Amount AS committed_amount, coalesce(c.campaigns, 0) AS campaigns, coalesce(c.open_campaigns, 0) AS open_campaigns,
  coalesce(c.lost_campaigns, 0) AS lost_campaigns, coalesce(c.planned_budget_total, 0) AS planned_budget_total,
  coalesce(c.planned_budget_active, 0) AS planned_budget_active, coalesce(c.open_pipeline_budget, 0) AS open_pipeline_budget,
  coalesce(c.booked_budget, 0) AS booked_budget, coalesce(c.lost_budget, 0) AS lost_budget,
  coalesce(c.delivered_spend, 0) AS delivered_spend,
  greatest(o.Amount - coalesce(c.planned_budget_active, 0), 0) AS unplanned_commitment,
  round(coalesce(c.delivered_spend, 0) / o.Amount, 4) AS realization_to_date,
  round(least(greatest(datediff(a.as_of, o.Commitment_Start__c) / nullif(datediff(o.Commitment_End__c, o.Commitment_Start__c), 0), 0), 1), 4) AS commitment_elapsed_pct,
  a.as_of
FROM ${catalog}.silver.sfdc_opportunity_history o
LEFT JOIN camp c ON c.jbp_id = o.Id
LEFT JOIN ${catalog}.gold.dim_advertiser d ON o.AccountId = d.advertiser_id
LEFT JOIN ${catalog}.gold.dim_seller s ON o.OwnerId = s.seller_id
CROSS JOIN asof a
WHERE o.`__END_AT` IS NULL AND o.StageName = 'Closed Won';

CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.gold.fct_jbp_pipeline
WITH ROW FILTER ${catalog}.ops.region_filter ON (sales_region)
COMMENT 'Open FY28 JBP negotiations and other open ad deals (Salesforce Opportunity, not yet won), with stage history depth.'
AS SELECT o.Id AS opportunity_id, o.Name AS opportunity_name, o.Type AS deal_type, o.Fiscal_Year__c AS fiscal_year,
          o.StageName AS stage, o.ForecastCategoryName AS forecast_category, o.Probability AS probability,
          o.Amount AS amount, o.CloseDate AS expected_close_date, d.advertiser_name, d.category, d.advertiser_tier,
          d.sales_region, s.seller_name, v.versions_tracked
   FROM ${catalog}.silver.sfdc_opportunity_history o
   JOIN (SELECT Id, count(*) AS versions_tracked FROM ${catalog}.silver.sfdc_opportunity_history GROUP BY Id) v ON v.Id = o.Id
   LEFT JOIN ${catalog}.gold.dim_advertiser d ON o.AccountId = d.advertiser_id
   LEFT JOIN ${catalog}.gold.dim_seller s ON o.OwnerId = s.seller_id
   WHERE o.`__END_AT` IS NULL AND o.StageName NOT IN ('Closed Won', 'Closed Lost');
