# Databricks App: Funnel Command Center (React + FastAPI via apx)

_Collected 2026-11-27 13:18 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

## Databricks App

```json
{
  "name": "npm-command-center",
  "url": "https://npm-command-center-7474650286343990.aws.databricksapps.com",
  "app_status": "ApplicationState.RUNNING",
  "compute_status": "ComputeState.ACTIVE",
  "active_deployment": "01f1ea635ffd18019dbff01273245350",
  "deployment_status": "AppDeploymentState.SUCCEEDED",
  "service_principal": "app-2jiwlb npm-command-center",
  "resources": [
    "lakebase",
    "genie-space",
    "llm",
    "sql-warehouse"
  ],
  "user_api_scopes": [
    "dashboards.genie",
    "sql"
  ]
}
```

## Live API calls against `https://npm-command-center-7474650286343990.aws.databricksapps.com`

### `GET /api/version` → HTTP 200 in 1004 ms

```json
{
  "version": "0.0.0+20261127130313"
}
```

### `GET /api/me` → HTTP 200 in 676 ms

```json
{
  "email": "carlos.dip@databricks.com",
  "display_name": "Carlos Eduardo Dip",
  "persona": "leadership",
  "seller": null
}
```

### `GET /api/exec/kpis?fiscal_year=FY27` → HTTP 200 in 686 ms

```json
{
  "fiscal_year": "FY27",
  "region": null,
  "committed": 2050012000.0,
  "delivered": 1166597668.8100002,
  "forecast_delivered": 1606571784.2710388,
  "realization_to_date": 0.5690687024319858,
  "forecast_realization": 0.7836889658553408,
  "prior_year_realization": 0.7927221618456254,
  "leakage_forecast": 443566596.37757033,
  "revenue_at_risk_open": 55401167.40999999,
  "unplanned_commitment": 273857300.0,
  "open_campaigns": 1364,
  "high_risk_campaigns": 120,
  "jbps": 415,
  "commitment_elapsed_pct": 0.817752150523996,
  "as_of": "2026-11-27T23:59:59Z"
}
```

### `GET /api/exec/realization-trend` → HTTP 200 in 675 ms

```json
[
  {
    "fiscal_year": "FY25",
    "committed": 1387463000.0,
    "delivered": 1130858151.3799999,
    "forecast_delivered": 1130858151.3799999,
    "realization": 0.815054636685807,
    "forecast_realization": 0.815054636685807,
    "is_forecast": false
  },
  {
    "fiscal_year": "FY26",
    "committed": 1669245000.0,
    "delivered": 1323247505.050001,
    "forecast_delivered": 1323247505.050001,
    "realization": 0.7927221618456254,
    "forecast_realization": 0.7927221618456254,
    "is_forecast": false
  },
  {
    "fiscal_year": "FY27",
    "committed": 2050012000.0,
    "delivered": 1166597668.8100002,
    "forecast_delivered": 1606571784.2710388,
    "realization": 0.5690687024319858,
    "forecast_realization": 0.7836889658553408,
    "is_forecast": true
  }
]
```

### `GET /api/exec/breakdown?by=category&fiscal_year=FY27` → HTTP 200 in 682 ms

```json
[
  {
    "dimension": "Health & Wellness",
    "committed": 202199000.0,
    "forecast_realization": 0.69117463012118,
    "leakage_forecast": 62444180.96412756,
    "revenue_at_risk_open": 10722921.959999999,
    "high_risk_campaigns": 28
  },
  {
    "dimension": "Beer, Wine & Spirits",
    "committed": 179176000.0,
    "forecast_realization": 0.7148646538216623,
    "leakage_forecast": 51089410.786849834,
    "revenue_at_risk_open": 7480616.620000001,
    "high_risk_campaigns": 19
  },
  {
    "dimension": "Beauty",
    "committed": 217574000.0,
    "forecast_realization": 0.7722019653894826,
    "leakage_forecast": 49562929.582348734,
    "revenue_at_risk_open": 5863508.930000001,
    "high_risk_campaigns": 8
  },
  {
    "dimension": "Beverages",
    "committed": 244742000.0,
    "forecast_realization": 0.8092395218610927,
    "leakage_forecast": 46687100.94067238,
    "revenue_at_risk_open": 5203563.22,
    "high_risk_campaigns": 14
  },
  {
    "dimension": "Snacks",
    "committed": 261186000.0,
    "forecast_realization": 0.822347684949082,
    "leakage_forecast": 46526678.207499586,
    "revenue_at_risk_open": 4958249.0,
    "high_risk_campaigns": 3
  },
  {
    "dimensi
… (truncated)
```

### `GET /api/exec/funnel?fiscal_year=FY27` → HTTP 200 in 664 ms

```json
[
  {
    "fiscal_year": "FY27",
    "measurement_path": "Clean Room Closed-Loop",
    "stages": [
      {
        "stage": "C1 - Brief Received",
        "stage_order": 1,
        "entries": 2759,
        "advanced": 2726,
        "lost": 26,
        "conversion_rate": 0.9905523255813954,
        "median_days": 5.923728197674418,
        "budget_lost": 6751200.0
      },
      {
        "stage": "C2 - Planning",
        "stage_order": 2,
        "entries": 2726,
        "advanced": 2659,
        "lost": 33,
        "conversion_rate": 0.9877414561664191,
        "median_days": 8.972585438335809,
        "budget_lost": 7105400.0
      },
      {
        "stage": "C3 - Proposal & Measurement",
        "stage_order": 3,
        "entries": 2659,
        "advanced": 1964,
        "lost": 359,
        "conversion_rate": 0.8454584588893672,
        "median_days": 30.43228583727938,
        "budget_lost": 87172100.0
      },
      {
        "stage": "C4 - IO Negotiation",
        "stage_order": 4,
        "entries": 1964,
        "advanced": 1825,
        "lost": 57,
        "conversion_rate": 0.9697130712008502,
        "median_days": 8.265302869287991,
        "budget_lost": 17722200.0
      },
      {
        "stage": "C5 - IO Signed",
        "stage_order": 5,
        "entries": 1825,
        "advanced": 1568,
        "lost": 118,
        "conversion_rate": 0.930011862396204,
     
… (truncated)
```

### `GET /api/exec/top-jbps?fiscal_year=FY27&limit=5` → HTTP 200 in 686 ms

```json
[
  {
    "jbp_id": "0065Hn00000UnUYN3B",
    "jbp_name": "Red Canyon Cellars - FY27 JBP",
    "advertiser_name": "Red Canyon Cellars",
    "category": "Beer, Wine & Spirits",
    "sales_region": "West",
    "seller_name": "Julia King",
    "committed_amount": 38692000.0,
    "delivered_spend": 17754284.3,
    "forecast_realization": 0.6387,
    "leakage_forecast": 13977968.113171142,
    "revenue_at_risk_open": 2665914.74,
    "high_risk_campaigns": 4
  },
  {
    "jbp_id": "0065Hn00000UnUJnKA",
    "jbp_name": "Nightingale Remedies - FY27 JBP",
    "advertiser_name": "Nightingale Remedies",
    "category": "Health & Wellness",
    "sales_region": "Canada",
    "seller_name": "Zoe Adams",
    "committed_amount": 39528000.0,
    "delivered_spend": 20739518.58,
    "forecast_realization": 0.7388,
    "leakage_forecast": 10325614.954174977,
    "revenue_at_risk_open": 1683560.1799999997,
    "high_risk_campaigns": 1
  },
  {
    "jbp_id": "0065Hn00000Unafncs",
    "jbp_name": "Larkspur Wellness - FY27 JBP",
    "advertiser_name": "Larkspur Wellness",
    "category": "Health & Wellness",
    "sales_region": "East",
    "seller_name": "Monica Martin",
    "committed_amount": 29689000.0,
    "delivered_spend": 12582835.12,
    "forecast_realization": 0.683,
    "leakage_forecast": 9412041.99504555,
    "revenue_at_risk_open": 1528052.55,
    "high_risk_campaigns": 3
  },
  {
    "jb
… (truncated)
```

### `GET /api/queue?limit=5` → HTTP 200 in 676 ms

```json
{
  "scope": "all regions",
  "total_open": 1364,
  "total_revenue_at_risk": 55401167.40999992,
  "high_risk": 120,
  "items": [
    {
      "campaign_id": "a1N5Hn00000UnpKjs3",
      "campaign_name": "Red Back-To-School Onsite Display FY27",
      "jbp_name": "Red Canyon Cellars - FY27 JBP",
      "advertiser_name": "Red Canyon Cellars",
      "category": "Beer, Wine & Spirits",
      "advertiser_tier": "Strategic",
      "sales_region": "West",
      "seller_id": "0055Hn00000UnV1bNk",
      "seller_name": "Julia King",
      "stage": "C2 - Planning",
      "days_in_current_stage": 6.8,
      "ad_product": "Onsite Display",
      "measurement_path": "Clean Room Closed-Loop",
      "primary_competitor": "Amazon Ads",
      "planned_budget": 1475200.0,
      "flight_start": "2026-12-30",
      "flight_end": "2027-01-31",
      "seller_health": "Green",
      "seller_tagged_blocker": null,
      "days_since_last_activity": null,
      "activities_14d": 0,
      "ai_blocker": null,
      "latest_note_summary": null,
      "latest_note_sentiment": null,
      "p_advance": 0.4372,
      "risk_score": 0.5628,
      "risk_tier": "High",
      "driver_1": "Still at C2 Planning with flight starting in 33 days",
      "driver_2": "Clean-room closed-loop measurement not yet agreed",
      "driver_3": "Beer, Wine & Spirits category",
      "protective_factor": "Budget $1,475k",
      "revenue_at_risk": 830242.56,
      "recommended_action": "Keep momentum: confirm the next milestone date with the brand.",
      "seller_priority_rank": 1,
      "last_action": null,
      "last_action_at": null
    },
    {
      "campaign_id": "a1N5Hn00000UnUOnG7",
      "campaign_name": "Juniper Canada Day Sponsored Products FY27",
      "jbp_name": "Juniper Juice Co. - FY27 JBP",
      "advertiser_name": "Juniper Juice Co.",
      "category": "Beverages",
      "advertiser_tier": "Strategic",
      "sales_region": "Central",
      "seller_id": "0055Hn00000UnUgrvS",
      "seller_name": "Jason Nguyen",
      "stage": "C2 - Planning",
      "days_in_current_stage": 11.7,
      "ad_product": "Sponsored Products",
      "measurement_path": "Clean Room Closed-Loop",
      "primary_competitor": "Instacart Ads",
      "planned_budget": 950200.0,
      "flight_start": "2026-12-21",
      "flight_end": "2027-01-22",
      "seller_health": "Green",
      "seller_tagged_blocker": null,
      "days_since_last_activity": 3.4,
      "activities_14d": 4,
      "ai_blocker": null,
      "latest_note
… (truncated)
```

### `GET /api/sellers?region=East` → HTTP 200 in 647 ms

```json
[
  {
    "seller_id": "0055Hn00000UnU4bxd",
    "seller_name": "Alyssa Martin",
    "seller_email": "alyssa.martin@northpeakmedia.com",
    "seller_title": "Account Director",
    "sales_region": "East",
    "manager_name": "Monica Harris"
  },
  {
    "seller_id": "0055Hn00000UnUMJuc",
    "seller_name": "Alyssa White",
    "seller_email": "alyssa.white@northpeakmedia.com",
    "seller_title": "Senior Account Director",
    "sales_region": "East",
    "manager_name": "Monica Harris"
  },
  {
    "seller_id": "0055Hn00000UnUNBAc",
    "seller_name": "Andre Bouchard",
    "seller_email": "andr
… (truncated)
```

### `GET /api/queue?seller_id=0055Hn00000UnU4bxd&limit=3` → HTTP 200 in 649 ms

```json
{
  "scope": "seller 0055Hn00000UnU4bxd",
  "total_open": 6,
  "total_revenue_at_risk": 99309.33,
  "high_risk": 0,
  "items": [
    {
      "campaign_id": "a1N5Hn00000UqaXd2I",
      "campaign_name": "Bluebird Summer Grilling Onsite Display FY27",
      "jbp_name": "Bluebird Pet Nutrition - FY27 JBP",
      "advertiser_name": "Bluebird Pet Nutrition",
      "category": "Pet Care",
      "advertiser_tier": "Growth",
      "sales_region": "East",
      "seller_id": "0055Hn00000UnU4bxd",
      "seller_name": "Alyssa Martin",
      "stage": "C3 - Proposal & Measurement",
      "days_in_current_stage": 43.7,
      "ad_product": "Onsite Display",
      "measurement_path": "Clean Room Closed-Loop",
      "primary_competitor": "None",
      "planned_budget": 115200.0,
      "flight_start": "2026-11-02",
      "flight_end": "2026-12-19",
      "seller_health": "Green",
      "seller_tagged_blocker": null,
      "days_since_last_activity": 22.6,
      "activities_14d": 0,
      "ai_blocker": null,
      "latest_note_summary": null,
      "latest_note_sentiment": null,
      "p_advance": 0.6513,
      "risk_score": 0.3487,
      "risk_tier": "Medium",
      "driver_1": "Clean-room closed-loop measurement not yet agreed",
      "driver_2": "Brief opened 79 days ago",
      "driver_3": "Last interaction sentiment: Unknown",
      "protective_factor": "Competitor mentioned in notes",
      "revenue_at_risk": 40170.24,
      "recommended_action": "Brand has gone quiet: schedule a check-in with the decision maker this week.",
      "seller_priority_rank": 1,
      "last_action": null,
      "last_action_at": null
    },
    {
      "campaign_id": "a1N5Hn00000UqaRUiP",
      "campaign_name": "Bluebird Mother's Day Offsite Programmatic FY27",
      "jbp_name": "Bluebird Pet Nutrition - 
… (truncated)
```

### `GET /api/campaigns/a1N5Hn00000UnpKjs3` → HTTP 200 in 681 ms

```json
{
  "item": {
    "campaign_id": "a1N5Hn00000UnpKjs3",
    "campaign_name": "Red Back-To-School Onsite Display FY27",
    "jbp_name": "Red Canyon Cellars - FY27 JBP",
    "advertiser_name": "Red Canyon Cellars",
    "category": "Beer, Wine & Spirits",
    "advertiser_tier": "Strategic",
    "sales_region": "West",
    "seller_id": "0055Hn00000UnV1bNk",
    "seller_name": "Julia King",
    "stage": "C2 - Planning",
    "days_in_current_stage": 6.8,
    "ad_product": "Onsite Display",
    "measurement_path": "Clean Room Closed-Loop",
    "primary_competitor": "Amazon Ads",
    "planned_budget": 1475200.0,
    "flight_start": "2026-12-30",
    "flight_end": "2027-01-31",
    "seller_health": "Green",
    "seller_tagged_blocker": null,
    "days_since_last_activity": null,
    "activities_14d": 0,
    "ai_blocker": null,
    "latest_note_summary": null,
    "latest_note_sentiment": null,
    "p_advance": 0.4372,
    "risk_score": 0.5628,
    "risk_tier": "High",
    "driver_1": "Still at C2 Planning with flight starting in 33 days",
    "driver_2": "Clean-room closed-loop measurement not yet agreed",
    "driver_3": "Beer, Wine & Spirits category",
    "protective_factor": "Budget $1,475k",
    "revenue_at_risk": 830242.56,
    "recommended_action": "Keep momentum: confirm the next milestone date with the brand.",
    "seller_priority_rank": 1,
    "last_action": null,
    "last_action_at": null
  },
  "actions": []
}
```

### `POST /api/campaigns/a1N5Hn00000UnpKjs3/draft` → HTTP 200 in 12311 ms

```json
{
  "campaign_id": "a1N5Hn00000UnpKjs3",
  "plan": "\u2022 Lock the measurement path (Mon\u2013Tue): Draft a one-page Clean Room Closed-Loop measurement outline for Red Canyon Cellars covering the proposed KPIs, the data inputs needed from each side, and a setup timeline that works back from the Dec 30 flight start. Send it ahead of the call so the brand has something concrete to approve or edit.\n\u2022 Get a dated meeting on the calendar (Tue\u2013Wed): Propose a 30-minute planning call next week with the brand contact and anyone who needs to approve measurement. The goal is a decision on measurement and a confirmed date for the next milestone (e.g., moving from C2 Planning toward the next stage). Loop in our measurement/clean-room team so open questions can be answered live.\n\u2022 Protect the $1.48M plan (Thu\u2013Fri): Build a backward timeline from the Dec 30 start (33 days out) listing every step needed to launch: measurement sign-off, creative and approvals, and campaign setup. Share it with the brand so any slip is visible early. Prepare a short point of view on why closed-loop measurement on NorthPeak Onsite Display is worth the setup, since Amazon Ads is the main competitor. Note any Beer, Wine & Spirits considerations to confirm with the brand.",
  "email_subject": "Red Back-To-School Onsite Display FY27: aligning on measurement before Dec 30",
  "email_body": "Hi [Contact first name],\n\nThanks for the work so far on the Red Back-To-School Onsite Display FY27 campaign. With the Dec 30 flight start about 33 days away, I'd like to settle the measurement approach so we can keep planning on track.\n\nThe open item is the Clean Room Closed-Loop measurement path. To make it easy to decide, I'll send a one-page outline before we talk. It will cover proposed KPIs, the data each side would need to provide, and a setup timeline that works back from the flight start.\n\nCould we hold a 30-minute call next Tuesday at 10:00 AM? On the call we would:\n1. Confirm the measurement approach and any questions or concerns.\n2. Agree on the remaining steps and owners to be launch-ready for Dec 30.\n3. Lock the date for our next milestone.\n\nIf Tuesday doesn't work, I'm also open Wednesday. Feel free to add anyone from your team who needs to weigh in on measurement.\n\nThanks,\nJulia King\nNorthPeak Media+",
  "model": "databricks-claude-sonnet-5-5"
}
```

### `POST /api/campaigns/a1N5Hn00000UnpKjs3/actions` → HTTP 200 in 704 ms

Request body: `{"action_type": "next_step_logged", "ai_draft_used": true, "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template."}`

```json
{
  "action_id": "f7817b74-87d2-4046-96f6-0486def7d858",
  "campaign_id": "a1N5Hn00000UnpKjs3",
  "campaign_name": "Red Back-To-School Onsite Display FY27",
  "advertiser_name": "Red Canyon Cellars",
  "actor_email": "carlos.dip@databricks.com",
  "action_type": "next_step_logged",
  "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template.",
  "ai_draft_used": true,
  "risk_score_at_action": 0.5628,
  "revenue_at_risk_at_action": 830242.56,
  "created_at": "2026-11-27T13:15:19.679818Z"
}
```

### `POST /api/campaigns/a1N5Hn00000UnUOnG7/actions` → HTTP 200 in 680 ms

Request body: `{"action_type": "acknowledged", "ai_draft_used": false}`

```json
{
  "action_id": "7212d03d-1794-4414-a6c4-fb72050af3ff",
  "campaign_id": "a1N5Hn00000UnUOnG7",
  "campaign_name": "Juniper Canada Day Sponsored Products FY27",
  "advertiser_name": "Juniper Juice Co.",
  "actor_email": "carlos.dip@databricks.com",
  "action_type": "acknowledged",
  "note": null,
  "ai_draft_used": false,
  "risk_score_at_action": 0.5332,
  "revenue_at_risk_at_action": 506646.64,
  "created_at": "2026-11-27T13:15:20.361650Z"
}
```

### `GET /api/actions/recent?limit=5` → HTTP 200 in 642 ms

```json
[
  {
    "action_id": "7212d03d-1794-4414-a6c4-fb72050af3ff",
    "campaign_id": "a1N5Hn00000UnUOnG7",
    "campaign_name": "Juniper Canada Day Sponsored Products FY27",
    "advertiser_name": "Juniper Juice Co.",
    "actor_email": "carlos.dip@databricks.com",
    "action_type": "acknowledged",
    "note": null,
    "ai_draft_used": false,
    "risk_score_at_action": 0.5332,
    "revenue_at_risk_at_action": 506646.64,
    "created_at": "2026-11-27T13:15:20.361650Z"
  },
  {
    "action_id": "f7817b74-87d2-4046-96f6-0486def7d858",
    "campaign_id": "a1N5Hn00000UnpKjs3",
    "campaign_name": "Red Back-To-School Onsite Display FY27",
    "advertiser_name": "Red Canyon Cellars",
    "actor_email": "carlos.dip@databricks.com",
    "action_type": "next_step_logged",
    "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template.",
    "ai_draft_used": true,
    "risk_score_at_action": 0.5628,
    "revenue_at_risk_at_action": 830242.56,
    "created_at": "2026-11-27T13:15:19.679818Z"
  }
]
```

### `POST /api/genie/ask` → HTTP 200 in 18206 ms

Request body: `{"question": "What is our forecast commit realization for FY27 vs FY26?"}`

```json
{
  "conversation_id": "01f1ea64999a1d4996df6c166ae5c610",
  "message_id": "01f1ea6499b0122ab31a0730cd8075ff",
  "status": "COMPLETED",
  "text": "Forecast commit realization is **79.3%** for **FY26** and **78.4%** for **FY27**. Based on these two years, **FY27 is 0.9 percentage points lower** than FY26.",
  "sql": "SELECT\n  `fiscal_year`,\n  MEASURE(`forecast_realization`) AS `forecast_realization`\nFROM `cedip_febar_catalog`.`gold`.`mv_commit_realization`\nWHERE `fiscal_year` IN ('FY27', 'FY26')\n  AND `fiscal_year` IS NOT NULL\nGROUP BY ALL\nORDER BY `fiscal_year` ASC",
  "sql_description": "You want to see the forecast commit realization for fiscal years FY27 and FY26, showing the forecasted percentage of committed dollars expected to be realized for each year.",
  "columns": [
    "fiscal_year",
    "forecast_realization"
  ],
  "rows": [
    [
      "FY26",
      "0.7927221618456255"
    ],
    [
      "FY27",
      "0.7836889658553413"
    ]
  ],
  "suggested_questions": [
    "What is the forecast commit realization for FY27 by sales region?",
    "What is the forecast commit realization for FY27 by advertiser tier?",
    "What is the forecast commit realization for FY27 by deal type?"
  ],
  "identity": "user:carlos.dip@databricks.com"
}
```
