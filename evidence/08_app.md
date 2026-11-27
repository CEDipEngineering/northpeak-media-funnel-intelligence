# Databricks App: Funnel Command Center (React + FastAPI via apx)

_Collected 2026-11-27 16:29 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

## Databricks App

```json
{
  "name": "npm-command-center",
  "url": "https://npm-command-center-7474650286343990.aws.databricksapps.com",
  "app_status": "ApplicationState.RUNNING",
  "compute_status": "ComputeState.ACTIVE",
  "active_deployment": "01f1ea7d77fa1066bf984583b8702ec7",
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

## App region scope: builder vs East seller (same API calls)

App `https://npm-command-center-7474650286343990.aws.databricksapps.com`. The app reads Lakebase as its own service principal, so it resolves each caller's regions by querying a row-filtered Unity Catalog table **as that caller** and enforces them on every route (`app/src/npm_command_center/backend/scope.py`). The region picker in the UI can only narrow the scope.

| API call | builder (media leadership) | East seller SP |
|---|---|---|
| `GET /api/me` | persona=leadership, regions=['Canada', 'Central', 'East', 'West'] | persona=seller, regions=['East'] |
| `GET /api/exec/kpis?fiscal_year=FY27` | committed=$2.05B, revenue at risk=$54.5M, JBPs=415 | committed=$0.70B, revenue at risk=$18.9M, JBPs=144 |
| `GET /api/exec/breakdown?by=sales_region&fiscal_year=FY27` | regions: East, Central, West, Canada | regions: East |
| `GET /api/queue?limit=500` | scope='all regions', open=1,364, at risk=$54.5M, regions in rows=['Canada', 'Central', 'East', 'West'] | scope='region East', open=491, at risk=$18.9M, regions in rows=['East'] |
| `GET /api/queue?region=West` | scope='region West', open=356, at risk=$13.9M, regions in rows=['West'] | HTTP 403: region West is outside your access |
| `GET /api/sellers` | 110 sellers, regions=['Canada', 'Central', 'East', 'West'] | 35 sellers, regions=['East'] |
| `GET /api/campaigns/<West campaign id>` | HTTP 200 | HTTP 404: campaign not in your open work queue |
| `GET /api/actions/recent` | 2 actions | 0 actions |

## Live API calls against `https://npm-command-center-7474650286343990.aws.databricksapps.com`

### `GET /api/version` → HTTP 200 in 854 ms

```json
{
  "version": "0.0.0+20261127161220"
}
```

### `GET /api/me` → HTTP 200 in 742 ms

```json
{
  "email": "carlos.dip@databricks.com",
  "display_name": "Carlos Eduardo Dip",
  "persona": "leadership",
  "seller": null,
  "regions": [
    "Canada",
    "Central",
    "East",
    "West"
  ],
  "all_regions": true
}
```

### `GET /api/exec/kpis?fiscal_year=FY27` → HTTP 200 in 663 ms

```json
{
  "fiscal_year": "FY27",
  "region": null,
  "committed": 2050012000.0,
  "delivered": 1166597668.8100002,
  "forecast_delivered": 1607457868.3741426,
  "realization_to_date": 0.5690687024319858,
  "forecast_realization": 0.7841211994730483,
  "prior_year_realization": 0.7927221618456254,
  "leakage_forecast": 442680512.2744665,
  "revenue_at_risk_open": 54451310.88999998,
  "unplanned_commitment": 273857300.0,
  "open_campaigns": 1364,
  "high_risk_campaigns": 120,
  "jbps": 415,
  "commitment_elapsed_pct": 0.817752150523996,
  "as_of": "2026-11-27T23:59:59Z"
}
```

### `GET /api/exec/realization-trend` → HTTP 200 in 698 ms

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
    "forecast_delivered": 1607457868.3741426,
    "realization": 0.5690687024319858,
    "forecast_realization": 0.7841211994730483,
    "is_forecast": true
  }
]
```

### `GET /api/exec/breakdown?by=category&fiscal_year=FY27` → HTTP 200 in 662 ms

```json
[
  {
    "dimension": "Health & Wellness",
    "committed": 202199000.0,
    "forecast_realization": 0.6916468614582253,
    "leakage_forecast": 62348696.26000831,
    "revenue_at_risk_open": 10620565.120000001,
    "high_risk_campaigns": 28
  },
  {
    "dimension": "Beer, Wine & Spirits",
    "committed": 179176000.0,
    "forecast_realization": 0.716029898714536,
    "leakage_forecast": 50880626.86792431,
    "revenue_at_risk_open": 7256806.300000002,
    "high_risk_campaigns": 19
  },
  {
    "dimension": "Beauty",
    "committed": 217574000.0,
    "forecast_realization": 0.7728349163843345,
    "leakage_forecast": 49425215.902594835,
    "revenue_at_risk_open": 5715883.85,
    "high_risk_campaigns": 8
  },
  {
    "dimension": "Beverages",
    "committed": 244742000.0,
    "forecast_realization": 0.8096364627507868,
    "leakage_forecast": 46589952.833446816,
    "revenue_at_risk_open": 5099423.26,
    "high_risk_campaigns": 14
  },
  {
    "dimension": "Snacks",
    "committed": 261186000.0,
    "forecast_realization": 0.8227480883514054,
    "leakage_forecast": 46422098.444460295,
    "revenue_at_risk_open": 4846142.5200000005,
    "high_risk_campaigns": 3
  },
  {
    "dim
… (truncated)
```

### `GET /api/exec/funnel?fiscal_year=FY27` → HTTP 200 in 657 ms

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

### `GET /api/exec/top-jbps?fiscal_year=FY27&limit=5` → HTTP 200 in 657 ms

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

### `GET /api/queue?limit=5` → HTTP 200 in 697 ms

```json
{
  "scope": "all regions",
  "total_open": 1364,
  "total_revenue_at_risk": 54451310.88999995,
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
      "last_action": "next_step_logged",
      "last_action_at": "2026-11-27T13:15:19.679818Z"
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
     
… (truncated)
```

### `GET /api/sellers?region=East` → HTTP 200 in 666 ms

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

### `GET /api/queue?seller_id=0055Hn00000UnU4bxd&limit=3` → HTTP 200 in 672 ms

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

### `GET /api/campaigns/a1N5Hn00000UnpKjs3` → HTTP 200 in 642 ms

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
    "last_action": "next_step_logged",
    "last_action_at": "2026-11-27T13:15:19.679818Z"
  },
  "actions": [
    {
      "action_id": "f7817b74-87d2-4046-96f6-0486def7d858",
      "campaign_id": "a1N5Hn00000UnpKjs3",
      "campaign_name": "Red Back-To-School Onsite Display FY27",
      "advertiser_name": "Red Canyon Cellars",
      "actor_email": "carlos.dip@databricks.com",
      "action_type": "next_step_logged",
      "note": "
… (truncated)
```

### `POST /api/campaigns/a1N5Hn00000UnpKjs3/draft` → HTTP 200 in 12328 ms

```json
{
  "campaign_id": "a1N5Hn00000UnpKjs3",
  "plan": "\u2022 Lock the measurement path (today/tomorrow): Send the brand a one-page summary of the Clean Room Closed-Loop approach for the Onsite Display campaign. It should cover what will be measured, the data needed, and who needs to approve on each side. Ask the brand to name its decision-maker for measurement sign-off.\n\u2022 Book a 30-minute working session early next week (proposed: Tue, Dec 1): Use it to agree on the measurement approach and to confirm the C2 Planning milestones that lead to the Dec 30 flight start, which is 33 days away. Invite the right people from both sides so the decision can be made in the meeting.\n\u2022 Prepare a fallback and a competitive angle: Work out with the team what measurement alternative could keep the Dec 30 \u2013 Jan 31 timeline on track if clean-room alignment slips. Be ready to explain the closed-loop value against Amazon Ads for the $1.48M planned budget. Add a calendar checkpoint after the session so the next milestone date is confirmed in writing.",
  "email_subject": "Red Back-To-School Onsite Display FY27: aligning on measurement this week",
  "email_body": "Hi [Contact first name],\n\nThanks again for working with us on the Red Back-To-School Onsite Display FY27 campaign. With the Dec 30 flight start about a month away, I want to keep planning moving so you have everything you need to launch with confidence.\n\nThe main open item is agreeing on the Clean Room Closed-Loop measurement approach. I'll send a one-page summary today covering what we'll measure, the data inputs, and who needs to sign off on each side, so it's easy to review and share internally.\n\nCould we hold a 30-minute working session on Tuesday, Dec 1 to finalize the measurement approach and confirm the remaining planning milestones through the Jan 31 flight end? If another time that day or later in the week suits you better, I'm happy to work around your schedule. It would also help to have whoever approves measurement on your side join us, so we can settle it in one conversation.\n\nDoes Tuesday work for you?\n\nBest,\nJulia King\nNorthPeak Media+",
  "model": "databricks-claude-sonnet-5-5"
}
```

### `POST /api/campaigns/a1N5Hn00000UnpKjs3/actions` → HTTP 200 in 692 ms

Request body: `{"action_type": "next_step_logged", "ai_draft_used": true, "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template."}`

```json
{
  "action_id": "b9da8985-dce5-4afd-b04f-0c3a4c4e67f1",
  "campaign_id": "a1N5Hn00000UnpKjs3",
  "campaign_name": "Red Back-To-School Onsite Display FY27",
  "advertiser_name": "Red Canyon Cellars",
  "actor_email": "carlos.dip@databricks.com",
  "action_type": "next_step_logged",
  "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template.",
  "ai_draft_used": true,
  "risk_score_at_action": 0.5628,
  "revenue_at_risk_at_action": 830242.56,
  "created_at": "2026-11-27T16:24:36.746923Z"
}
```

### `POST /api/campaigns/a1N5Hn00000UnUOnG7/actions` → HTTP 200 in 705 ms

Request body: `{"action_type": "acknowledged", "ai_draft_used": false}`

```json
{
  "action_id": "d93aa797-2601-44d7-be11-1cb1baae5fb8",
  "campaign_id": "a1N5Hn00000UnUOnG7",
  "campaign_name": "Juniper Canada Day Sponsored Products FY27",
  "advertiser_name": "Juniper Juice Co.",
  "actor_email": "carlos.dip@databricks.com",
  "action_type": "acknowledged",
  "note": null,
  "ai_draft_used": false,
  "risk_score_at_action": 0.5332,
  "revenue_at_risk_at_action": 506646.64,
  "created_at": "2026-11-27T16:24:37.455377Z"
}
```

### `GET /api/actions/recent?limit=5` → HTTP 200 in 659 ms

```json
[
  {
    "action_id": "d93aa797-2601-44d7-be11-1cb1baae5fb8",
    "campaign_id": "a1N5Hn00000UnUOnG7",
    "campaign_name": "Juniper Canada Day Sponsored Products FY27",
    "advertiser_name": "Juniper Juice Co.",
    "actor_email": "carlos.dip@databricks.com",
    "action_type": "acknowledged",
    "note": null,
    "ai_draft_used": false,
    "risk_score_at_action": 0.5332,
    "revenue_at_risk_at_action": 506646.64,
    "created_at": "2026-11-27T16:24:37.455377Z"
  },
  {
    "action_id": "b9da8985-dce5-4afd-b04f-0c3a4c4e67f1",
    "campaign_id": "a1N5Hn00000UnpKjs3",
    "campaign_name": "Red Back-To-School Onsite Display FY27",
    "advertiser_name": "Red Canyon Cellars",
    "actor_email": "carlos.dip@databricks.com",
    "action_type": "next_step_logged",
    "note": "Booked measurement design session with brand insights team for Tuesday; sent clean-room starter template.",
    "ai_draft_used": true,
    "risk_score_at_action": 0.5628,
    "revenue_at_risk_at_action": 830242.56,
    "created_at": "2026-11-27T16:24:36.746923Z"
  },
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
    "risk_score_at_action
… (truncated)
```

### `POST /api/genie/ask` → HTTP 200 in 13451 ms

Request body: `{"question": "What is our forecast commit realization for FY27 vs FY26?"}`

```json
{
  "conversation_id": "01f1ea7f0aef123a8c92a448c3e45a36",
  "message_id": "01f1ea7f0b0511e29539e6edb9f51bcf",
  "status": "COMPLETED",
  "text": "Forecast commit realization is **79.3% for FY26** versus **78.4% for FY27**, so **FY27 is 0.9 percentage points lower**. FY27 also has a larger commitment base (**$2.1B** vs **$1.7B**) and higher forecast leakage (**$442.7M** vs **$346.0M**), which aligns with the slightly lower realization.",
  "sql": "SELECT\n  `fiscal_year`,\n  MEASURE(`committed_amount`) AS `committed_amount`,\n  MEASURE(`forecast_realization`) AS `forecast_realization`,\n  MEASURE(`leakage_forecast`) AS `leakage_forecast`\nFROM `cedip_febar_catalog`.`gold`.`mv_commit_realization`\nWHERE `fiscal_year` IN ('FY27', 'FY26')\n  AND `fiscal_year` IS NOT NULL\nGROUP BY ALL\nORDER BY `fiscal_year` ASC",
  "sql_description": "You want to see the forecast commit realization for FY27 broken down by category, including the total committed amount, the forecasted realization rate, and the forecasted leakage rate for each category.",
  "columns": [
    "fiscal_year",
    "committed_amount",
    "forecast_realization",
    "leakage_forecast"
  ],
  "rows": [
    [
      "FY26",
      "1669245000.00",
      "0.7927221618456255",
      "3.4604322815999997E8"
    ],
    [
      "FY27",
      "2050012000.00",
      "0.7841211994730488",
      "4.426805122744666E8"
    ]
  ],
  "suggested_questions": [
    "What is the forecast commit realization for FY27 and FY26 by sales region?",
    "Can you provide the committed amount and forecast realization for FY27 and FY26 by advertiser tier?",
    "What is the forecast commit realization for FY27 and FY26 by deal type?"
  ],
  "identity": "user:carlos.dip@databricks.com"
}
```
