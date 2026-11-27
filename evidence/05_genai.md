# GenAI: seller notes → structured signals (ai_query + Claude) and next-step drafting

_Collected 2026-11-27 16:25 UTC from workspace `https://fe-sandbox-cedip-febar.cloud.databricks.com` by `scripts/collect_evidence.py`._

### Notes enriched by Claude (ai_query), by model and day

```sql
SELECT model, date(enriched_at) AS enriched_on, count(*) AS notes FROM gold.note_insights GROUP BY 1, 2 ORDER BY 2
```

| model | enriched_on | notes |
|---|---|---|
| databricks-claude-haiku-5-5 | 2026-11-27 | 40554 |

### Extracted blocker distribution

```sql
SELECT blocker_category, count(*) AS notes, round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM gold.note_insights GROUP BY 1 ORDER BY 2 DESC
```

| blocker_category | notes | pct |
|---|---|---|
| None | 31319 | 77.2 |
| Measurement / Clean Room | 4102 | 10.1 |
| Competing Network | 2009 | 5.0 |
| Audience Approval | 839 | 2.1 |
| Budget Freeze | 722 | 1.8 |
| Creative Delays | 610 | 1.5 |
| Legal / IO Terms | 581 | 1.4 |
| Inventory Availability | 372 | 0.9 |

### Sample of real model outputs (note → structured fields)

```sql
SELECT note_text, blocker_category, sentiment, competitor_mentioned, summary
FROM gold.note_insights WHERE blocker_category <> 'None' ORDER BY note_id LIMIT 8
```

| note_text | blocker_category | sentiment | competitor_mentioned | summary |
|---|---|---|---|---|
| In-person meeting with Leah (Shopper Marketing Manager). IO redlines in progress. Measurement is the sticking point: they want third-party verification of in-store lift. Slow to respond lately. Will loop in our measurement team. | Measurement / Clean Room | Neutral |  | Leah wants third-party verification of in-store lift; IO redlines in progress, measurement team looping in. |
| Phone sync with Leah re: Juniper Always-On Search Sponsored Products FY25. IO countersigned; trafficking in progress. Spend approvals paused by their CFO office. Good energy on the call. Next step: confirm budget split. | Budget Freeze | Positive |  | Juniper search campaign IO countersigned and trafficking; CFO paused spend approvals; confirm budget split next. |
| Quarterly business review with Juniper Juice Co.. IO countersigned; trafficking in progress. Brand is comparing our proposal with a another retail network package at a lower CPM. Good energy on the call. | Competing Network | Positive |  | Juniper Juice IO countersigned and trafficking; brand comparing our proposal against lower-CPM rival network. |
| Met with the Juniper Juice Co. brand team. Working through IO rates and makegood language. Clean room onboarding is stuck on their side; data team still configuring the match keys. Contact is responsive and engaged. Next step: confirm budget split. | Measurement / Clean Room | Positive |  | Clean room onboarding stalled on advertiser side; match keys in progress. Contact engaged. Confirm budget split next. |
| Working session with Tara and the Meridian Media Group team. Signed IO received, setting up line items. Clean room onboarding is stuck on their side; data team still configuring the match keys. Will loop in our measurement team. | Measurement / Clean Room | Positive |  | Signed IO received; clean room onboarding stalled on advertiser's data team match keys. |
| Quick call with Leah. Mid-flight check-in: pacing 97%, ROAS 3.6. Clean room onboarding is stuck on their side; data team still configuring the match keys. Contact is responsive and engaged. Following up Thursday. | Measurement / Clean Room | Positive |  | Pacing 97%, ROAS 3.6; clean room onboarding stalled on advertiser's data team. Follow-up Thursday. |
| Quarterly business review with Juniper Juice Co.. IO redlines in progress. They mentioned Walmart Connect is offering bonus impressions for the same flight. They're excited after last flight's results. Next step: confirm budget split. | Competing Network | Positive | Walmart Connect | Juniper Juice excited; Walmart Connect bonus offer pressures budget split, confirm next. |
| Phone sync with Leah re: Juniper Spring Refresh Offsite Programmatic FY25. Presented the proposal at $331k across Offsite Programmatic. Heard the agency is shifting part of this budget to Amazon Ads. Good energy on the call. Next step: confirm budget split. | Competing Network | Positive | Amazon Ads | Juniper proposal ($331k) presented; agency shifting part of budget to Amazon Ads; confirming split next. |

### Agreement with seller-tagged CRM blocker + coverage gain

```sql
WITH ai AS (
  SELECT campaign_id, blocker_category,
         row_number() OVER (PARTITION BY campaign_id ORDER BY count(*) DESC, max(note_created_at) DESC) AS rk
  FROM gold.note_insights WHERE blocker_category <> 'None' GROUP BY 1, 2
), top AS (SELECT campaign_id, blocker_category AS ai_blocker FROM ai WHERE rk = 1)
SELECT count_if(c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL) AS tagged_campaigns_with_ai_read,
       round(100 * avg(CASE WHEN c.Blocker__c IS NOT NULL AND t.ai_blocker IS NOT NULL THEN CAST(c.Blocker__c = t.ai_blocker AS INT) END), 1) AS agreement_pct,
       count_if(c.Stage__c RLIKE '^C[1-5]' AND c.Blocker__c IS NULL AND t.ai_blocker IS NOT NULL) AS open_campaigns_blocker_only_in_notes,
       count_if(c.Stage__c RLIKE '^C[1-5]' AND c.Blocker__c IS NOT NULL) AS open_campaigns_blocker_tagged_in_crm
FROM silver.sfdc_media_campaign c LEFT JOIN top t ON t.campaign_id = c.Id
```

| tagged_campaigns_with_ai_read | agreement_pct | open_campaigns_blocker_only_in_notes | open_campaigns_blocker_tagged_in_crm |
|---|---|---|---|
| 1523 | 99.9 | 211 | 160 |

### Interactive GenAI: Claude next-step draft from the app (live response)

Campaign: **Red Canyon Cellars / Red Back-To-School Onsite Display FY27**, risk 0.5628, blocker: None

```json
{
  "campaign_id": "a1N5Hn00000UnpKjs3",
  "plan": "\u2022 Lock the measurement path (today/tomorrow): Send the brand a one-page summary of the Clean Room Closed-Loop approach for the Onsite Display campaign. It should cover what will be measured, the data needed, and who needs to approve on each side. Ask the brand to name its decision-maker for measurement sign-off.\n\u2022 Book a 30-minute working session early next week (proposed: Tue, Dec 1): Use it to agree on the measurement approach and to confirm the C2 Planning milestones that lead to the Dec 30 flight start, which is 33 days away. Invite the right people from both sides so the decision can be made in the meeting.\n\u2022 Prepare a fallback and a competitive angle: Work out with the team what measurement alternative could keep the Dec 30 \u2013 Jan 31 timeline on track if clean-room alignment slips. Be ready to explain the closed-loop value against Amazon Ads for the $1.48M planned budget. Add a calendar checkpoint after the session so the next milestone date is confirmed in writing.",
  "email_subject": "Red Back-To-School Onsite Display FY27: aligning on measurement this week",
  "email_body": "Hi [Contact first name],\n\nThanks again for working with us on the Red Back-To-School Onsite Display FY27 campaign. With the Dec 30 flight start about a month away, I want to keep planning moving so you have everything you need to launch with confidence.\n\nThe main open item is agreeing on the Clean Room Closed-Loop measurement approach. I'll send a one-page summary today covering what we'll measure, the data inputs, and who needs to sign off on each side, so it's easy to review and share internally.\n\nCould we hold a 30-minute working session on Tuesday, Dec 1 to finalize the measurement approach and confirm the remaining planning milestones through the Jan 31 flight end? If another time that day or later in the week suits you better, I'm happy to work around your schedule. It would also help to have whoever approves measurement on your side join us, so we can settle it in one conversation.\n\nDoes Tuesday work for you?\n\nBest,\nJulia King\nNorthPeak Media+",
  "model": "databricks-claude-sonnet-5-5"
}
```
