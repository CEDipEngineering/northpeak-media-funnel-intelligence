# Demo script: set up → tell → show → tell (≈ 15 minutes + Q&A)

**In the room:** SVP & GM NorthPeak Media+ (business persona, funds the decision) · Director, Data & AI Platform (technical persona, has to run it).
**Rule of thumb:** every answer starts at the altitude of the person who asked, then offers the other altitude in one sentence
("Short answer for you, [exec]: … [architect], the detail is …").

**Before the session:** open the app once (Lakebase scales to zero after 10 idle minutes, so the first click can take a few seconds).
Pre-run both Genie questions so the answers are warm. Keep `evidence/07_genie.md` open as a fallback. Have the deck on slide 1.

---

## 0. Set up (45 s): customer, problem, agenda, check-in
> "Thanks for the time. Quick framing. NorthPeak Media+ is NorthPeak Retail's retail media network, the highest-margin line in the
> business. Brands sign annual Joint Business Plans: **$2.05B committed for FY27**. You only earn it when the campaigns under
> those plans go live and spend.
>
> I'll take about 12 minutes: the outcome first, then three screens (the commit cockpit, a seller's work queue, and asking the data
> in plain English), then the value and what we'd need from you. I'll leave the rest for your questions.
>
> Before I start: is the bigger pain today hitting the number, or *knowing* early whether you'll hit it?"

*(Use their answer: "hitting it" → lean on the work queue; "knowing" → lean on the cockpit and forecast.)*

## 1. Tell: the outcome (90 s)
> "Today we forecast that **78.4%** of those commitments turn into delivered media. That's down from 81.5% two years ago, and it
> leaves **$443M of FY27 commitments** forecast not to deliver. The leakage starts in one place: campaigns stalling at proposal and
> measurement, especially clean-room deals, which now make up 37% of campaigns.
>
> What I'll show you flags those campaigns a median **63 days before they're lost**, tells each seller which ones to save this week and
> why, and, if sellers save 15 to 25% of what it flags, adds **$18–30M a year of net new media revenue**. That's after removing
> what already comes back on its own. Right now there's **$54.5M at risk** in open campaigns, and you'll see exactly where."

## 2. Show (9 min), each screen with tell → show → tell

### 2.1 Commit Cockpit: for the exec sponsor (2.5 min)
- **Tell:** "Watch for one number: the gap between committed and forecast delivered."
- **Show:** the KPI strip (committed, delivered, forecast realization −0.9 pts vs FY26, leakage forecast, **$54.5M revenue at risk**).
  Then the three-year realization slide, and the funnel chart (the clean-room conversion gap at C3: **84.5% vs 94.1%**, **31 vs 14 days**).
  Then the breakdown by category and region, and the top JBPs at risk: "these are this week's brand conversations."
- **Tell:** "So you see the leak by brand and region while there's still time to re-plan flights, not at quarter end."

### 2.2 Seller Work Queue: for the VP Ad Sales / RevOps (4 min)
- **Tell:** "Now the same data from a seller's chair: what do I do Monday morning?"
- **Show:** pick an East Account Director. The list is ranked by revenue at risk. Open a high-risk clean-room campaign:
  - **Why the model flags it**: plain-English drivers (for example "N days in C3 Proposal & Measurement", "Clean-room closed-loop measurement not yet agreed").
  - **What the notes say**: Claude read the seller's notes and found the blocker. It is *not tagged in the CRM*.
    There are **211 open campaigns like this**, and **78%** of today's high-risk campaigns are still marked Green.
  - **Recommended action**: the playbook. Click **Draft plan + email with AI**: drafted from governed campaign facts only, the seller edits and sends.
  - **Log next step**: written to Lakebase in real time, shown in the Actions Log, replicated back to the lakehouse.
- **Tell:** "Sellers stop building pipeline spreadsheets, managers see who acted, and RevOps learns which plays actually save campaigns."

### 2.3 Ask NorthPeak (Genie): for both (1.5 min)
- **Tell:** "Leaders always have the next question. Here they ask it directly."
- **Show:** "What is our forecast commit realization for FY27 vs FY26?" Open the SQL: it uses the **same metric view** as the cockpit,
  so the numbers match. Then "Which blockers do seller notes mention most for high-risk open campaigns?"
- **Tell:** "One definition of every KPI, and it runs as *you*: a seller asking the same question only sees their region."

### 2.4 Under the hood: for the technical persona (1 min, expand only if asked)
The Lakeflow job DAG (conditional retrain), the pipeline graph with expectations, UC lineage of `serving.seller_work_queue`,
the model in UC with `@champion`. Then offer: "Happy to go deeper on any layer in Q&A."

## 3. Tell: value and the ask (90 s)
> "Three things change. Leaders get a daily commit forecast instead of a quarter-end surprise. Sellers get a ranked list with the *why* and a
> drafted next step. RevOps gets proof of which interventions work, because every action is captured.
>
> On value: **$18–30M a year net**, plus about 8,600 seller hours a year back to selling. The platform cost is a rounding error
> next to that: the full three-year history, 40,000 AI note reads and model training cost about $21 to run.
>
> The ask: a **12-week East-region pilot** with 38 sellers, against the other regions as a trend-matched control. At week 6 we read
> leading indicators: C3 conversion, days in stage, share of flags actioned. At week 12 we read the save rate and realization,
> and you decide on rollout. I need a RevOps owner for the playbooks."

---

## Q&A bank

### Business persona (SVP & GM / VP Ad Sales): cost, risk, time to value
| Question | Answer (exec altitude first) |
|---|---|
| "Is $18–30M real? What's the save rate based on?" | "The flag rate is measured; the save rate is the one assumption, which is why it's a range and why the pilot exists." On held-out data the model flagged 49% of the budget that was later lost, 63 days ahead. We subtract the 23% that comes back through replacement campaigns and normal under-delivery. 15% save → $18M, 25% → $30M. |
| "What does it cost? When does it pay back?" | Run cost so far: ≈ $21 at list price for the whole history, 40k AI note reads and training. Steady state is a nightly serverless job plus a small always-on app and scale-to-zero Lakebase. The real cost is the pilot team's time. One saved mid-size campaign (~$245k average) pays for the year. |
| "Time to value?" | Production Salesforce feed in 2 weeks (Lakeflow Connect), pilot from week 2, leading indicators at week 6, realization at week 12. |
| "Four out of five flags are false alarms?" | A flag costs a 15-minute check-in. A miss costs ~$245k. The model's flags are 22% precise vs 15% for "chase the biggest budgets", so fewer wasted calls, and each flag says why. |
| "My sellers won't use another tool." | It replaces work: the ~3 h/week of pipeline prep becomes a ranked list with drafted next steps. Regional directors review it weekly, and action rates per seller are visible. Phase 2 embeds it in Salesforce. |
| "Sellers already mark health in the CRM." | 78% of today's high-risk campaigns are marked Green, and 211 open campaigns have a blocker that only appears in notes. The model reads both. |
| "What if the model is wrong?" | Every score shows its drivers. Sellers act or dismiss, and that is logged. Humans send every email. Retraining only promotes a model that holds its accuracy. |
| "Is East vs the rest a fair test?" | Not randomized, so we compare against pre-pilot trends in the control regions (difference-in-differences). If you want stronger proof, randomize by seller within East. |
| "What happens if we do nothing?" | Realization went 81.5% → 79.3% → 78.4% while clean-room share went 17% → 37%. The trend gets worse as the network grows. |
| "Clean rooms are strategic, we can't slow down on them." | Agreed. The fix is the clean-room motion (starter template, measurement design session), not avoiding it. That's the playbook the queue recommends. |

### Technical persona (Data & AI Platform): architecture, data quality, security, integration
| Question | Answer (architect altitude) |
|---|---|
| "How does Salesforce data get here? What changes with Lakeflow Connect?" | Today, Bulk-API-shaped extracts land in a UC volume, then Auto Loader. In production the Lakeflow Connect Salesforce connector lands typed Delta, so the bronze readers and casts change. The silver contract (Ids, `SystemModstamp`, `IsDeleted`, `__History`) stays, and everything from silver down is unchanged. |
| "Incremental and deletes?" | `AUTO CDC` keyed on `Id`, sequenced by `SystemModstamp`, `IsDeleted` applied as deletes. Opportunities are SCD2 for stage and amount history. |
| "Data quality?" | Pipeline expectations on budgets, stage values and orphans: 9 negative-budget and 5 orphan records dropped per pass, visible in the event log. In production: a quarantine table and alerting on expectation failure rates. |
| "Can a seller see another region? In the app? In Genie?" | No, at every layer. UC row filter (data-driven mapping table) on every seller-readable fact table, declared inside each `CREATE`. Sellers get table-level grants on governed objects only. Genie runs as the user. The app reads Lakebase as its own principal, so per request it asks UC, *as the user*, which regions they can see and enforces that server-side. No token, no data. Proven with an East-seller principal (`evidence/03`, `evidence/_app_scope_as_seller.md`): 491 campaigns, East only, 403 on West. |
| "Leakage in the model? What's the baseline?" | Stage, activity and note features are rebuilt as of each weekly snapshot, with a time-based split. A logistic baseline gets AUC 0.75 vs 0.76, so we keep LightGBM for the SHAP drivers, not for accuracy. On value, a budget-only list catches most of the dollars at an equal flag count; the model adds precision (22% vs 15%) and the reason. |
| "Drift and monitoring?" | Today: champion gate on every retrain, plus a conditional retrain branch in the job. Next: Lakehouse Monitoring on `gold.campaign_risk_score`, a rolling monthly back-test, and seller actions as feedback labels. |
| "Freshness SLA? Failure handling?" | Nightly job, under 24 h freshness. Schedule, failure e-mail and run-duration health rule are in the bundle. In production it runs as the pipeline service principal. Repair runs re-execute only failed tasks. |
| "Why Lakebase and not just the warehouse?" | Transactional write-back of seller actions and millisecond reads without a warm warehouse. At today's 2k rows the warehouse could serve reads too; the write path and concurrency are why. Synced tables and CDF mean no custom ETL. |
| "Scaling to 120 sellers?" | Reads are small indexed Postgres queries. The scope lookup is cached per user for 15 min. Genie has per-workspace rate limits; heavy Genie use moves to the metric views directly. |
| "LLM accuracy and hallucination?" | Extraction uses Claude Haiku with a fixed taxonomy; we measured agreement against CRM-tagged blockers (`evidence/05_genai.md`), retried 4 unparseable notes, and tightened the prompt when routine IO redlines were misread as blockers. Drafts use only governed campaign facts, and a human sends. |
| "How do we operate and deploy it?" | One Declarative Automation Bundle: schemas, pipeline, job, Lakebase, synced tables, Genie space and app. `bundle deploy` rebuilds it from git. |
