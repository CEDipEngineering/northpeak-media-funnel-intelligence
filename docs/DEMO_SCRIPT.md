# Demo script: NorthPeak Media+ Funnel Command Center

**Format:** one session, 20–30 min. About 15 min of presenting, the rest is Q&A.
**In the room:**
- **Alex** (he), SVP & GM, NorthPeak Media+. Business persona: funds the decision. Cares about realization, the forecast, cost, risk and time to value.
- **Shreya** (she), Director, Data & AI Platform. Technical persona: has to run it. Cares about architecture, data quality, security and integration.

Use their names. Look at Alex for outcomes and the ask; look at Shreya when you go under the hood.
**Shape:** deck slides 1–4 → live app (cockpit, queue, Genie) → slides 5–9 → Q&A. Slide 10 is backup.

**Three rules for the whole session**
1. **Outcome before feature.** Every screen ends with what it means in dollars or time.
2. **Altitude handoff.** Answer the person who asked at their altitude first, then offer the other one in one line:
   *"Alex, short version: … Shreya, I'll give you the detail in a second."* (or the reverse when Shreya asks).
3. **Say a number, then stop.** Don't read the slide; say the one number on it and let it land.

---

## Before you start (T-15 min)

- [ ] Open the app once so Lakebase wakes up (it scales to zero after 10 idle min): https://npm-command-center-7474650286343990.aws.databricksapps.com
- [ ] In **Ask NorthPeak**, run both Genie questions once so the answers are warm (see 2.3).
- [ ] Tabs in this order: deck (`deck/NorthPeak_Media_Funnel_Intelligence.pdf`) · app Cockpit · app Work Queue · app Ask NorthPeak ·
      workspace job run page (DAG) · Catalog Explorer lineage for `serving.seller_work_queue`.
- [ ] Fallbacks if something is slow: `evidence/07_genie.md` (Genie answers + SQL), `evidence/_app_scope_as_seller.md` (seller scope proof).
- [ ] In the app, set the region picker to **All regions**.

## Run of show

| # | Time | On screen | Goal |
|---|---|---|---|
| 1 | 0:00 | Slide 1 · cover | Frame the customer, the agenda, ask the check-in question |
| 2 | 1:00 | Slide 2 · outcome | Lead with $18–30M |
| 3 | 2:30 | Slide 3 · why now | The leak and where it starts |
| 4 | 4:00 | Slide 4 · solution | Three experiences, then go live |
| 5 | 4:30 | App · Cockpit | Alex's view |
| 6 | 6:30 | App · Work Queue | His sellers' view, AI draft, write-back |
| 7 | 10:00 | App · Ask NorthPeak | Genie, same governed KPIs |
| 8 | 11:30 | Slide 5 · how it works | Architecture in 60 s, for Shreya |
| 9 | 12:30 | Slides 6–7 · proof and value | Why the number is defensible |
| 10 | 14:00 | Slide 8 · governance | Only if Shreya hasn't already asked about security |
| 11 | 14:30 | Slide 9 · the ask | Pilot and decision |
| 12 | 15:30 | Q&A | Slide 10 and the bank below |

---

## 1. Set up · Slide 1 (60 s)

> "Alex, Shreya, thanks for the time. NorthPeak Media+ is your retail media network, the highest-margin line in the business. Brands commit
> **$2.05 billion** to you this year through Joint Business Plans, but you only earn it when the campaigns under those plans go live and spend.
>
> I'll take about 15 minutes: the outcome, why it's happening, then the working product: a cockpit for you, Alex, a work queue
> for your sellers, and asking the data in plain English. Shreya, I'll show you what's under the hood and leave room for your questions.
> Then the value and what I'd need from you.
>
> Alex, one question before I start: today, is the bigger pain **hitting** the number, or **knowing early** whether you'll hit it?"

*Alex's answer sets the emphasis. "Hitting it": spend longer in the work queue. "Knowing": spend longer in the cockpit and on the forecast.*

## 2. Tell: the outcome · Slide 2 (90 s)

> "Alex, here's where we land. If your sellers save just 15 to 25% of the campaigns this flags, you add **$18 to 30 million a year of net new
> media revenue**. That's about 1.4 points of commit realization.
>
> Two things make that real. It warns a median **63 days** before a campaign is lost, early enough to re-plan a flight. And right now,
> today, there's **$54.5 million at risk** across 1,364 open campaigns, ranked for each seller.
>
> That number is net: I've already taken out what comes back on its own through replacement campaigns."

## 3. Why now · Slide 3 (90 s)

> "Realization has slid three years in a row: 81.5, 79.3, and FY27 is forecast at **78.4%**. That's **$443 million** of FY27 commitments
> that won't deliver. It goes back to the brand, or to Amazon Ads and Walmart Connect.
>
> It starts in one place: proposal and measurement. Clean-room deals convert 84.5% vs 94% and take more than twice as long. They've
> grown from 17% to 37% of your campaigns, so this gets worse as you grow."

*Point at the dark box:*
> "And your CRM can't see it. **78%** of today's high-risk campaigns are still marked Green. The real blocker sits in the seller's notes."

## 4. The solution · Slide 4 (30 s), then go live

> "So we built three things on one governed platform: a cockpit for you, Alex, a work queue for your 120 account directors, and a way to
> just ask the data. Let me show you instead of telling you."

*Switch to the app.*

## 5. Live: Commit Cockpit (2 min)

- **Tell:** "Alex, watch one gap: committed versus forecast delivered."
- **Show:**
  - KPI strip: $2.05B committed, forecast realization, **$443M leakage forecast**, **$54.5M at risk now**.
  - Realization trend: three years of slide.
  - Funnel by measurement path: point at the clean-room gap at C3.
  - Breakdown by category or region, then **top JBPs at risk**: *"these are this week's brand conversations."*
- **Land:** "You see the leak by brand and region while there's still time to re-plan flights, not at quarter end."

## 6. Live: Seller Work Queue (3.5 min)

- **Tell:** "Now the same data from one of your sellers' chairs, Alex. It's Monday morning: what do they work on?"
- **Show:**
  1. Pick an **East account director** in the seller picker. The list is ranked by revenue at risk.
  2. Open a **high-risk clean-room campaign**:
     - **Why it's flagged:** plain-English drivers, for example "N days in C3 Proposal & Measurement" or "Clean-room closed-loop measurement not yet agreed".
     - **What the notes say:** "Claude read this seller's notes and found the blocker. It's not tagged in the CRM. There are 211 campaigns like this."
     - **Recommended action:** the playbook step.
  3. Click **Draft plan + email with AI**. *"Drafted only from governed campaign facts. The seller edits it and sends it, never the AI."*
  4. Click **Log next step**. Open **Actions Log**: *"Written to Lakebase in real time, and it flows back into the lakehouse."*
- **Land:** "Sellers stop building pipeline spreadsheets, managers see who acted, and RevOps learns which plays actually save campaigns."

*Altitude switch, one line to Shreya:* "Shreya, that write went to Postgres in Lakebase and replicates to Delta by change data feed, no custom ETL."

## 7. Live: Ask NorthPeak, Genie (1.5 min)

- **Tell:** "Alex, you'll always have the next question. Here you just ask it."
- **Show:**
  1. *"What is our forecast commit realization for FY27 vs FY26?"* → 78.4% vs 79.3%. Open the SQL: *"It uses the same metric view as
     the cockpit, so the numbers always match."*
  2. *"Which blockers do seller notes mention most for high-risk open campaigns?"*
  3. Point at the badge: **ran as you**.
- **Land:** "One definition of every KPI, and it runs as the person asking. Shreya, that means a seller asking the same question only sees their own region."

*Switch back to the deck.*

## 8. How it works · Slide 5 (60 s, to Shreya)

> "Shreya, under the hood it's one platform, left to right. Salesforce and ad-platform data land daily. Lakeflow ingests with CDC and
> data-quality rules. Unity Catalog governs it: region filters, PII masks, lineage, and the metric views you just saw. Claude reads the notes,
> and a model scores every campaign. Lakebase serves the app. One bundle deploys it all, one job refreshes it nightly."

*If Shreya leans in: show the job DAG tab (conditional retrain) and lineage. Otherwise: "Happy to go deeper in Q&A."*

## 9. Proof and value · Slides 6–7 (90 s)

*Slide 6:*
> "Alex, why trust it? On data it never saw, the weekly risk list caught **49% of the budget that was later lost**, 63 days ahead. Compare that
> with the obvious alternative, chasing the biggest budgets: same list size, **29%**, and fewer real hits. And every flag says why."

*Slide 7, walk the waterfall left to right:*
> "Here's the math, no magic. Sellers save one in four flagged campaigns: $41 million of budget. Take out what comes back anyway
> through replacement campaigns and normal under-delivery: **$29.6 million net**. At 15%, $17.7 million. The save rate is the only
> assumption, and the pilot measures it. Running all of this so far cost about $21."

## 10. Governance · Slide 8 (30 s, skip if already covered)

> "Shreya, your brand data is contractually sensitive, so we tested it as a real seller, not as an admin. An East seller sees East only, in SQL,
> in Genie and in the app; other regions are refused, and contact details are masked."

## 11. The ask · Slide 9 (60 s)

> "Alex, three things change: you get a daily commit forecast instead of a quarter-end surprise, sellers get a ranked list with the why and a
> drafted next step, and RevOps learns which plays work.
>
> What I'm asking for: a **12-week pilot with the 38 East sellers**, against the other regions as a trend-matched control. At week 6 we
> read the leading indicators: conversion at C3, days in stage, how many flags get actioned. At week 12, the save rate and realization,
> and you make the rollout call. I need one thing from you today: **approval, and a RevOps owner for the playbooks**."

*Then stop and ask:* "Alex, what would you need to see at week 6 to feel this is working? Shreya, what would you need from us to run it?"

---

## Q&A bank

**How to answer:** lead with the **bold line** (about 10 seconds), then the detail only if they want it. If Alex asks a technical question, give him the bold line and offer: "Shreya, want the detail?" If Shreya's answer gets deep, close it for Alex in one sentence: "Alex, what that means for you is …"

### Alex (SVP & GM, business): cost, risk, time to value

| Alex asks | Bold line first | Detail if he wants it |
|---|---|---|
| "Is $18–30M real?" | **"The early warning is measured; the save rate is the one assumption, so it's a range and the pilot measures it."** | 49% of later-lost budget flagged on held-out data, 63 days ahead. Net of the 23% that comes back through replacements and of normal under-delivery. |
| "What does it cost? Payback?" | **"Run cost is a rounding error, about $21 so far. One saved campaign pays for the year."** | The average lost campaign is ~$245k. Steady state is a nightly serverless job, a small app and scale-to-zero Lakebase. The real cost is the pilot team's time. |
| "How fast?" | **"Production feed in 2 weeks, first read at week 6, decision at week 12."** | Lakeflow Connect for Salesforce weeks 0–2, pilot from week 2. |
| "Most flags are false alarms?" | **"A flag costs a 15-minute check-in; a miss costs about $245k."** | Model flags are 22% precise vs 15% for "biggest budgets first", and each one says why. |
| "My sellers won't use another tool." | **"It replaces work they already do: about 3 hours a week of pipeline prep."** | Regional directors review it weekly, action rates per seller are visible, and phase 2 embeds it in Salesforce. |
| "Sellers already mark health in the CRM." | **"78% of today's high-risk campaigns are marked Green."** | 211 open campaigns have a blocker that only appears in notes. The model reads both. |
| "What if the model is wrong?" | **"Every score shows its reasons, and a human makes every call."** | Sellers act or dismiss and that's logged. Retraining only promotes a model that holds its accuracy. |
| "Is East vs the rest fair?" | **"We compare against each region's own trend, and we can randomize by seller if you want stronger proof."** | Difference-in-differences against pre-pilot trends. |
| "What if we do nothing?" | **"81.5 → 79.3 → 78.4, while clean-room share doubled. It gets worse as you grow."** | |
| "We can't slow down on clean rooms." | **"Agreed. The fix is the clean-room motion, not avoiding clean rooms."** | Starter template and a measurement design session: that's the playbook the queue recommends. |
| "What's next after the pilot?" | **"Two things: the playbook learns from outcomes, and you get your weekly QBR narrative written for you."** | Every seller action already lands in the lakehouse, so we score which actions actually save campaigns and re-rank the playbook. The same governed tables feed an AI-drafted weekly commit narrative for your QBR, logged like the note enrichment. |

### Shreya (Data & AI Platform, technical): architecture, data quality, security, integration

| Shreya asks | Bold line first | Detail if she wants it |
|---|---|---|
| "How does Salesforce get here? Lakeflow Connect?" | **"Production swaps the landing for Lakeflow Connect; from silver down nothing changes."** | Today, Bulk-API-shaped extracts go into a UC volume, then Auto Loader. Connect lands typed Delta, so the bronze readers and casts change; the silver contract (Ids, `SystemModstamp`, `IsDeleted`, `__History`) stays. |
| "Incremental? Deletes?" | **"AUTO CDC on Id, sequenced by SystemModstamp, deletes applied."** | Opportunities are SCD2, for stage and amount history. |
| "Data quality?" | **"Expectations in the pipeline, with pass/fail counts in the event log."** | 9 negative-budget and 5 orphan records dropped per pass. Production adds a quarantine table and alerting. |
| "Can a seller see another region?" | **"No, at every layer, and we proved it as a real seller, not an admin."** | UC row filter (data-driven mapping table) on every seller-readable table, plus table-level grants only. Genie runs as the user. The app asks UC, as the user, which regions they can see and enforces that server-side; no token, no data. East seller: 491 campaigns, East only, 403 on West. Testing that way caught two real bugs, both fixed. |
| "Label leakage? Baseline?" | **"Features are rebuilt as of each week; the split is by time."** | Logistic baseline AUC 0.75 vs 0.76, so LightGBM is kept for its plain-English reasons, not accuracy. Against "biggest budgets", the model's edge is precision and the why. |
| "Drift, especially as clean rooms grow?" | **"Today a champion gate on every retrain; next, monitoring on the scores and a rolling back-test."** | Lakehouse Monitoring on `gold.campaign_risk_score`, sliced by measurement path so clean-room drift shows first. A monthly rolling back-test. Seller actions as feedback labels. |
| "Freshness? Failures?" | **"Nightly, under 24 hours, with alerts."** | Schedule, failure e-mail and duration health rule are in the bundle. Repair runs re-run only failed tasks. Production run-as is the pipeline service principal. |
| "Why Lakebase, not the warehouse?" | **"Because sellers write back, and the app needs millisecond reads without a warm warehouse."** | At today's volume the warehouse could serve reads; the write path and concurrency are why. Synced tables and change data feed mean no custom ETL. |
| "Scaling to 120 sellers?" | **"Small indexed Postgres reads; each user's scope is cached for 15 minutes."** | Genie has per-workspace rate limits; heavy use moves to the metric views directly. |
| "LLM accuracy, hallucination?" | **"Fixed taxonomy for extraction, governed facts only for drafts, and a human sends."** | Agreement is measured against CRM-tagged blockers (`evidence/05_genai.md`). The prompt was tightened after routine IO redlines were misread as blockers. |
| "How was it built? How do you know it's right?" | **"Built with Claude Code, then a second model reviewed it cold, and we tested as a real seller."** | The independent review found the app trusting a browser parameter and two gold tables without a filter; both were fixed and re-proven. |
| "How do we deploy and run it?" | **"One bundle, one job."** | `bundle deploy` stands up schemas, pipeline, job, Lakebase, synced tables, Genie space and app from git. |

### If something breaks live
- **App slow on first click:** "Shreya will like this one: Lakebase scales to zero overnight to save cost. This is the wake-up." Keep talking through the slide.
- **Genie slow or odd:** open `evidence/07_genie.md`: "Here's the same question with its SQL and result."
- **Asked for proof of seller scope:** open `evidence/_app_scope_as_seller.md`.
