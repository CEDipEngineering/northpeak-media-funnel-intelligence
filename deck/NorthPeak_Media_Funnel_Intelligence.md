# NorthPeak Media+: Funnel Command Center (business deck)

## 1. Turning committed ad dollars into delivered revenue

_NorthPeak Retail · Retail media_

An AI-ranked, governed view of every Joint Business Plan and the campaigns that must deliver it, from Salesforce raw data to your sellers' next action.

- **$18M–$30M** net new media revenue a year
- **63 days** early warning before a campaign is lost
- **$54.5M** revenue at risk today, ranked per seller

_Prepared for the SVP & GM, NorthPeak Media+ and the VP Ad Sales & Revenue Operations._

## 2. You can add $18M–$30M a year of net new, high-margin media revenue

_Lead with value_

| KPI | Today | With the Funnel Command Center |
|---|---|---|
| Commit realization (delivered ÷ committed) | 79.3% FY26 · 78.4% FY27 forecast | +1.4 pts → 79.9% at a 25% save rate |
| Net new media revenue | - | $18M–$30M a year (≈ $22.2M contribution at 25%, 75% margin) |
| Revenue at risk you can see today | Found at quarter end | $54.5M across 1,364 open campaigns, ranked |
| Early warning on lost campaigns | None | 49% of lost $ flagged, median 63 days ahead |
| Seller time on pipeline prep | ~3 h / week | ~8,640 hours a year back to selling if prep halves |

## 3. Commit leakage grew to $443M as the network scaled, and it starts at proposal & measurement

_Why now_

- Commit realization: 81.5% (FY25) → 79.3% (FY26) → 78.4% FY27 forecast on $2.05B committed; $442.7M of FY27 commitments forecast not to deliver.
- Clean-room campaigns convert 84.5% vs 94.1% at proposal & measurement and take 31 vs 14 days; their share rose 17% → 37%.
- 211 open campaigns have a blocker that appears only in seller notes.
- **So what:** 78% of today's high-risk campaigns are still marked Green; the leak is found at quarter end.

## 4. Three experiences on one governed platform, one for each person who moves the number

_The solution_

### Commit-to-spend cockpit
_SVP & GM_. Committed vs delivered vs forecast, leakage by category and region, funnel conversion by measurement path, and the JBPs with the most revenue at risk. **78.4%** FY27 forecast realization, refreshed nightly.

### Seller work queue
_120 Account Directors_. Open campaigns ranked by revenue at risk, the plain-English why, the blocker read from their own notes, the playbook action and an AI-drafted plan and email. One click logs the action. **$54.5M** at risk across 1,364 open campaigns, ranked.

### Ask NorthPeak (Genie)
_Leaders and RevOps_. Questions in plain English over the same governed KPIs. It runs as you, so a seller only ever sees their own region. **One** definition of every KPI, shared with the cockpit.


## 5. From Salesforce raw data to a seller's next action, on one platform

_Integrated journey_

1. **Salesforce + ad platform**: JBPs, campaigns, stage history, activities, notes and daily delivery, landed daily.
2. **Lakeflow**: Auto Loader, AUTO CDC (SCD1 / SCD2) and data-quality expectations, in one job.
3. **Unity Catalog**: Region row filters, PII masks, governed tags, lineage and metric views.
4. **AI**: Claude reads 40k notes into blockers; a LightGBM risk model explains each score.
5. **Lakebase**: Millisecond serving for the app and transactional write-back of seller actions.
6. **App + Genie**: Cockpit, work queue and natural-language Q&A, scoped to each user.

One Declarative Automation Bundle deploys it all. One Lakeflow job refreshes it nightly. Seller actions flow back to the lakehouse.

## 6. The weekly risk list flags 49% of lost budget a median 63 days ahead

_Trust the signal_

- **0.76** ROC AUC on unseen future data (baseline 0.75)
- **2.4×** stall rate in the top-risk decile vs average
- **49%** of eventually-lost budget flagged in time
- **63 days** median warning before the loss

Same-size weekly lists, back-tested: biggest budgets flag 29% of lost $ (15% precision); model risk only 35%; revenue at risk (model) **49%** (22% precision).

- Trained on 105,945 weekly snapshots; features rebuilt as of each week; time-based split.
- Every score explains itself (plain-English drivers).

## 7. At a 25% save rate you net $29.6M a year after removing what comes back anyway

_Quantified impact_

| Step | Annual value |
|---|---|
| Budget rescued (25% of flagged) | $41.0M |
| Minus budget that comes back through replacements (23%) | −$9.3M |
| Minus normal under-delivery (93% delivered) | −$2.1M |
| **Net new media revenue** | **$29.6M** |

- Lost $ flagged early (11-month back-test): $146.6M of $297.7M
- Net at a 15% save rate: $17.7M a year
- Contribution at 25% (75% margin): $22.2M
- Seller time back (prep halves): 8,640 h ≈ $0.8M
- Platform run cost to date: ≈ $21 at list price

## 8. Built to be trusted by sales, finance and security

_Governance_

- **Least privilege by default:** Sellers see only their region in SQL, Genie and the app. The app asks Unity Catalog, as you, which regions you can see.
- **Brand data protected:** Contact email and phone are masked outside leadership and data engineering, and tagged with the account's PII taxonomy.
- **Human in the loop:** AI drafts plans and emails from governed facts only. The seller edits and sends, and every action is logged.
- **One source of truth:** Commit realization and funnel conversion are defined once, in metric views, and reused by the cockpit, Genie and the deck.
- **Auditable end to end:** Lineage from Salesforce extract to app table. Model versions and back-tests are tracked in MLflow and Unity Catalog.

Proven with a real East-region seller identity: same SQL and app calls return East only.

## 9. A 12-week East pilot shows the save rate before you scale

_Next steps_

| Weeks | Milestone | Success measure |
|---|---|---|
| 0–2 | Production Salesforce feed (Lakeflow Connect), nightly refresh | Freshness < 24 h |
| 2–12 | East pilot (38 sellers) vs trend-matched control regions | Week 6: C3 conversion, days in stage, share of flags actioned |
| 4–12 | Playbooks tied to blockers; clean-room starter template | Week 12: save rate and realization vs control |
| 12–13 | Go / no-go, roll out to all regions; commit forecast in QBRs | Forecast tracked against actuals monthly |

**Decision today:** approve the East-region pilot and name a RevOps owner for the playbooks.

## 10. Risks and what is not built yet

_Backup_

| Risk or gap | Mitigation |
|---|---|
| Save rate is an assumption | Value is shown as a range (15–25%). The pilot measures it against control regions before rollout. |
| Adoption: sellers ignore another list | Regional directors review the queue weekly. Actions are logged, so adoption is visible per seller. Embed in Salesforce in phase 2. |
| Model drift as the network changes | Champion gate on every retrain today. Next: monitoring on scores, a rolling back-test, seller actions as feedback labels. |
| Salesforce integration in production | Swap the extract landing for Lakeflow Connect. The silver contract (Ids, SystemModstamp, deletes) stays. |
| Data quality | Pipeline expectations drop bad records today. Add a quarantine table and alerting in production. |
