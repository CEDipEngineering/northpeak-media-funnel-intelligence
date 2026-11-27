# Demo script: tell → show → tell (≈ 12 minutes + Q&A)

**Audience:** SVP & GM NorthPeak Media+ (business persona) · Director, Data & AI Platform (technical persona)

## 1. Tell: the outcome (90 s)
> "Brands committed **$2.05B** to NorthPeak Media+ this year. Today we forecast only **78.4%** of that turns into delivered media.
> That's down from 81.5% two years ago, and it leaves **$444M** on the table. The leakage starts in one place: campaigns stalling at
> proposal and measurement, especially clean-room deals. Your teams find out in Q4. What I'll show you finds it **63 days earlier**,
> tells each seller which campaigns to save this week and why, and on a conservative 1-in-4 save rate recovers **≈ $50M of
> media revenue a year**."

## 2. Show (8 min)
1. **Commit Cockpit** (exec view, 2 min)
   - KPI strip: committed, delivered, forecast realization (−0.9 pts vs FY26), leakage forecast, **$55M revenue at risk right now**.
   - Realization chart: three years of slide. Funnel chart: clean-room conversion gap at C3.
   - Breakdown: where the recoverable money is (category / region / tier). Top JBPs at risk, "these are this week's brand conversations".
2. **Seller Work Queue** (domain owner, 3 min)
   - Switch to a seller (for example an East Account Director). The ranked list by revenue at risk.
   - Open a high-risk clean-room campaign. **Why the model flags it** (plain-English SHAP drivers). **What the notes say** (Claude read the notes, and the blocker is *not tagged in the CRM*). **Recommended action** (playbook).
   - Click **Draft plan + email with AI**. The draft comes from governed campaign facts only.
   - **Log next step**. The action is written to Lakebase in real time and shows in the Actions Log, then flows back to the lakehouse.
3. **Ask NorthPeak (Genie)** (1.5 min)
   - "What is our forecast commit realization for FY27 vs FY26?" Show the SQL: it uses the **same metric view** as the cockpit.
   - "Which blockers do seller notes mention most for high-risk open campaigns?"
   - Point out the badge: *ran as you: Unity Catalog row filters applied*.
4. **Under the hood** (technical persona, 1.5 min). Open the Lakeflow job DAG and pipeline graph, the Unity Catalog lineage of `serving.seller_work_queue`, and the model in UC with `@champion`.

## 3. Tell: value and next step (90 s)
> "Three things change: leaders get a daily commit forecast instead of a Q4 surprise, sellers get a ranked list with the *why* and a
> drafted next step, and RevOps gets proof of which interventions work, because every action is captured. The ask: a **6-week
> East-region pilot** (38 sellers) against the other regions as control, measured on stage conversion and realization."

---

## Objection handling

### Business persona (SVP & GM / VP Ad Sales)
| Objection | Answer |
|---|---|
| "Is $50M real?" | It's from a back-test on held-out data: 49% of the budget that was eventually lost would have been flagged, a median 63 days ahead. We only assume 1 in 4 is saved. At 15% it's still ~$30M. The pilot measures it against a control region. |
| "My sellers won't use another tool." | It cuts their work. Today's pipeline prep (~3 h/week) is replaced by a ranked list with drafted next steps. It can also be embedded in Salesforce later. |
| "Sellers already mark health in the CRM." | Most high-risk campaigns are still marked Green, and most blockers only appear in notes, never in the CRM field. The model reads both. |
| "What if the model is wrong?" | Every score shows its drivers. Sellers acknowledge or dismiss, and that feedback is captured and used to evaluate the model. Humans send every email. |
| "Clean rooms are strategic, we can't slow down on them." | Agreed. The insight is to fix the clean-room motion (starter template, measurement design session), not avoid it. That's the playbook the queue recommends. |

### Technical persona (Data & AI Platform)
| Objection | Answer |
|---|---|
| "How does data get here from Salesforce?" | Bulk-API-shaped extracts land in a UC volume, then Auto Loader. Production swaps in the **Lakeflow Connect Salesforce connector**. Bronze keeps SFDC field names, so nothing downstream changes. |
| "Incremental and deletes?" | `AUTO CDC` keyed on `Id`, sequenced by `SystemModstamp`, with `IsDeleted` applied as deletes. Opportunities are SCD2 for stage and amount history. |
| "Data leakage in the model?" | Features are rebuilt as of each weekly snapshot from the stage history and timestamps. The split is by time, and the baseline is reported alongside. |
| "Security: sellers seeing other regions or brand PII?" | UC row filter (mapping table) and column masks declared in the pipeline. Genie runs on behalf of the user. Lakebase serving copies are only readable by the app SP, which scopes by the user's region. |
| "Why Lakebase and not just the warehouse?" | ms reads for 120 concurrent sellers plus transactional writes for actions. The warehouse stays for analytics and Genie. Synced tables mean no custom ETL. |
| "Cost?" | Serverless and scale-to-zero throughout: Lakebase autoscaling, no always-on model endpoint, nightly batch. `ai_query` runs only on new notes. |
| "LLM hallucination in drafts?" | The prompt is restricted to governed campaign facts. Output is a draft for a human. Extraction uses the small model, drafting the larger model. |
| "How do we operate it?" | One Declarative Automation Bundle and one Lakeflow job with a conditional retrain branch. Evidence scripts regenerate audit artifacts. |
