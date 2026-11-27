# NorthPeak Media+: Funnel Command Center (business deck)

## 1. Turning committed ad dollars into delivered revenue

_NorthPeak Retail · Retail Media_

NorthPeak Media+ · Funnel Command Center
 An AI-ranked, governed view of every Joint Business Plan commitment and the campaigns that must deliver it, from Salesforce raw data to a seller's next action.
 **$18M–$30M** net new media revenue / year (15–25% of flagged campaigns saved)
 **+1.4 pts** commit realization at a 25% save rate
 **63 days** early warning before a campaign is lost

 Prepared for: SVP & GM, NorthPeak Media+ (executive sponsor) · VP Ad Sales & Revenue Operations (domain owner)

## 2. The outcome: $18M–$30M a year of net new, high-margin media revenue

_Lead with value_

| KPI (buyer's terms) | Today | With Funnel Command Center |
|---|---|---|
| Commit realization (delivered ÷ committed) | 79.3% FY26 · 78.4% FY27 forecast | +1.4 pts → 79.9% |
| Net new media revenue | - | **$18M–$30M / yr**  (≈ $22.2M contribution at 25% save, 75% margin) |
| Revenue at risk visible today | Found at quarter end | $54.5M across 1,364 open campaigns, ranked |
| Early warning on lost campaigns | None | 49% of lost $ flagged, median 63 days ahead |
| Seller time on pipeline prep | ~3 h / week | ~8,640 hours / yr returned to selling if prep halves (120 sellers) |
 From the model back-test on held-out data (2026-01-05 to 2026-09-28), net of budget that already comes back through replacement campaigns (23%) and normal under-delivery. The save rate is the one assumption; the pilot measures it.

## 3. The problem: commit leakage is growing as the network scales

_Why now_

- Brands committed **$2.05B**  for FY27 (from $1.39B in FY25).
- Realization slid from **81.5%**  (FY25) to **79.3%**  (FY26). FY27 is forecast at **78.4%** .
- That leaves **$442.7M**  of FY27 commitments forecast not to deliver. Unspent budget returns to brands or moves to Amazon Ads and Walmart Connect.
- Leakage is found at quarter end, when it is too late to re-plan flights.

- **Proposal & Measurement**  is where campaigns die: clean-room closed-loop campaigns convert **84.5%**  vs **94.1%**  for standard reporting, and take 31 vs 14 days.
- Clean-room demand is rising fast: 17% → 37% of campaigns.
- **211**  open campaigns have a blocker that appears only in seller notes, never in the CRM blocker field.
- 78% of today's high-risk campaigns are still marked **Green**  by their seller.

## 4. What we built: three experiences on one governed platform

_The solution_

### Commit-to-Spend Cockpit
For the SVP & GM: committed vs delivered vs forecast, leakage by category and region, funnel conversion by measurement path, JBPs with the most revenue at risk.

### Seller Work Queue
For 120 Account Directors: open campaigns ranked by revenue at risk, plain-English "why", the blocker read from their own notes, the playbook action, an AI-drafted plan and email. One click logs the action.

### Ask NorthPeak (Genie)
For leaders and RevOps: questions in plain English over the same governed KPIs. Sellers only ever see their own region.

## 5. How it works: from Salesforce raw data to a seller's next action

_Integrated journey_

**Salesforce + ad platform** JBPs, campaigns, stage history, activities, notes, daily delivery
 **Lakeflow** Auto Loader, AUTO CDC (SCD1/SCD2), data-quality expectations
 **Unity Catalog** row filters by region, PII masks, tags, lineage, metric views
 **AI** Claude reads 40k notes into blockers · LightGBM risk model + SHAP drivers
 **Lakebase** ms serving for the app + transactional write-back of seller actions
 **App + Genie** cockpit, work queue, natural-language Q&A

 One Declarative Automation Bundle deploys it all. One Lakeflow job refreshes it daily. Seller actions flow back to the lakehouse to measure which interventions save campaigns.

## 6. Proof: the model sees losses coming

_Trust the signal_

**0.76** ROC AUC on unseen future data (vs 0.75 baseline)
 **2.4×** stall rate in the top-risk decile vs average
 **49%** of eventually-lost budget flagged in time
 **63 days** median warning before loss

- Same-size weekly lists, back-tested: biggest budgets flag 29% of lost $ at 15% precision; the model list flags 49% at **22%** , so fewer wasted check-ins, and each flag comes with its why.
- Trained on 105,945 weekly snapshots; stage, activity and note features are rebuilt as of each snapshot. Time-based split, no random shuffling.
- Top drivers (SHAP): funnel stage and time open, clean-room measurement path, category, brand sentiment and blockers read from notes by AI, competing networks, seller activity.
- Every score explains itself ("Clean-room closed-loop measurement not yet agreed", "Notes flag blocker: Measurement / Clean Room").

## 7. Value math (conservative, transparent)

_Quantified impact_

| Driver | Assumption | Annual value |
|---|---|---|
| Lost budget flagged early by the model (back-test) | $146.6M flagged of $297.7M lost over 11 months | $164.1M / yr flagged |
| Sellers rescue 1 in 4 flagged campaigns | 25% save rate (assumption) | $41.0M budget rescued |
| Minus budget that comes back anyway, minus normal under-delivery | 23% re-planned · 93% delivered | **$29.6M**  net media revenue |
| Contribution margin on media revenue | 75% | $22.2M |
| Seller time returned (pipeline prep halves) | 120 sellers × 1.5 h/wk × 48 wks × $95/h | $0.8M capacity |
| Platform run cost | serverless, scale-to-zero, nightly batch | ≈ $21 at list price for the full 3-year history, 40k AI note reads and training |
 Every number is reproducible from the lakehouse (gold.jbp_commit_forecast, ml.backtest_results). At a 15% save rate: $17.7M / yr net.

## 8. Built to be trusted by sales, finance and security

_Governance_

- **Least privilege by default:**  sellers see only their region (Unity Catalog row filters), and the same policy applies in Genie and SQL.
- **Brand data protected:**  contact email and phone masked for everyone outside leadership and data engineering. Tagged as PII.
- **Human in the loop:**  AI drafts plans and emails from governed facts. The seller edits and sends. Every action is logged.
- **One source of truth:**  commit realization and funnel conversion are defined once (metric views) and reused everywhere.
- **Auditable:**  lineage from Salesforce extract to app table. Model versions and back-tests tracked in MLflow and Unity Catalog.

## 9. 90-day plan

_Next steps_

| Weeks | Milestone | Success measure |
|---|---|---|
| 0–2 | Switch landing to Lakeflow Connect for Salesforce. Daily refresh in production | Data freshness < 24 h |
| 2–6 | Pilot with the East region (38 sellers) vs the other regions, trend-matched | Week 6: C3 conversion, days in stage, share of flags actioned |
| 6–12 | Deal Desk and Insights playbooks tied to blockers. Clean-room starter template | Week 12: save rate and realization vs control (the model warns ~60 days ahead) |
| 12–13 | Go / no-go, roll out to all regions. Commit forecast in QBRs | Forecast tracked against actuals every month |
 **Decision today:**  approve the East-region pilot and name a RevOps owner for the playbooks.

## 10. Risks and what is not built yet

_Backup_

| Risk / gap | Mitigation |
|---|---|
| Save rate is an assumption | Value shown as a range (15–25%). The pilot measures it against control regions before rollout. |
| Adoption: sellers ignore another list | Regional directors review the queue weekly; actions are logged, so adoption is visible per seller. Embed in Salesforce in phase 2. |
| Model drift as the network changes | Champion gate on every retrain today. Next: Lakehouse Monitoring on scores, rolling back-test, seller actions as feedback labels. |
| Salesforce integration in production | Swap the extract landing for Lakeflow Connect; the silver contract (Ids, SystemModstamp, deletes) stays. |
| Data quality | Pipeline expectations drop bad records today; add a quarantine table and alerting in production. |
