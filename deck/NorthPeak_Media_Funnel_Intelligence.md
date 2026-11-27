# NorthPeak Media+: Funnel Command Center (business deck)

## 1. Turning committed ad dollars into delivered revenue

_NorthPeak Retail · Retail Media_

NorthPeak Media+ · Funnel Command Center
 An AI-ranked, governed view of every Joint Business Plan commitment and the campaigns that must deliver it, from Salesforce raw data to a seller's next action.
 **$50.3M** recoverable media revenue / year
 **+2.5 pts** commit realization
 **63 days** early warning before a campaign is lost

 Prepared for: SVP & GM, NorthPeak Media+ (executive sponsor) · VP Ad Sales & Revenue Operations (domain owner)

## 2. The outcome: recover ≈$50M a year of high-margin media revenue

_Lead with value_

| KPI (buyer's terms) | Today | With Funnel Command Center |
|---|---|---|
| Commit realization (delivered ÷ committed) | 79.3% FY26 · 78.4% FY27 forecast | +2.5 pts → 80.8% |
| Media revenue recovered | - | **$50.3M / yr**  (≈ $37.7M contribution at 75% margin) |
| Revenue at risk visible today | Found at quarter end | $55.4M across 1,364 open campaigns, ranked |
| Early warning on lost campaigns | None | 49% of lost $ flagged, median 63 days ahead |
| Seller time on pipeline prep | ~3 h / week | ~17,280 hours / yr returned to selling (120 sellers) |
 Recovery assumes sellers rescue 1 in 4 flagged campaigns (conservative). Annualized from the model back-test on held-out data (2026-01-05 to 2026-09-28).

## 3. The problem: commit leakage is growing as the network scales

_Why now_

- Brands committed **$2.05B**  for FY27 (from $1.39B in FY25).
- Realization slid from **81.5%**  (FY25) to **79.3%**  (FY26). FY27 is forecast at **78.4%** .
- That leaves **$443.6M**  of FY27 commitments forecast not to deliver. Unspent budget returns to brands or moves to Amazon Ads and Walmart Connect.
- Leakage is found in Q4, when it is too late to re-plan flights.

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

- Trained on 105,945 weekly point-in-time snapshots. Features use only what a seller knew at that moment.
- Top drivers (SHAP): funnel stage and time open, clean-room measurement path, category, brand sentiment and blockers read from notes by AI, competing networks, seller activity.
- Every score explains itself ("Clean-room closed-loop measurement not yet agreed", "Notes flag blocker: Measurement / Clean Room").

## 7. Value math (conservative, transparent)

_Quantified impact_

| Driver | Assumption | Annual value |
|---|---|---|
| Lost campaigns flagged early by the model (back-test) | $146.6M flagged of $297.7M lost in 9 months | - |
| Sellers rescue 1 in 4 flagged campaigns | 25% save rate | **$50.3M**  media revenue |
| Contribution margin on media revenue | 75% | $37.7M |
| Seller time returned (pipeline prep) | 120 sellers × 3 h/wk × 48 wks × $95/h | $1.6M capacity |
| Forecast confidence for the Street | commitment forecast refreshed daily | qualitative |
 Every number is reproducible from the lakehouse (gold.jbp_commit_forecast, ml.backtest_results). At a 15% save rate the case is still $30.2M / yr.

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
| 2–6 | Pilot with the East region (38 sellers) vs control regions | Stage conversion and realization uplift vs control |
| 6–10 | Deal Desk and Insights playbooks tied to blockers. Clean-room starter template | C3 cycle time for clean-room campaigns down 20% |
| 10–13 | Roll out to all regions. Executive commit forecast in QBRs | Forecast error ±5% at quarter end |
 **Decision today:**  approve the East-region pilot and name a RevOps owner for the playbooks.
