# How AI was used to build this (AI as a force multiplier)

The build was pair-programmed end to end with **Claude Code** (Claude Opus 5.5) in the terminal, with access to the
Databricks CLI / SDK (workspace + account profiles), Glean, read-only Salesforce, and Chrome DevTools.
I owned the problem framing, architecture decisions, review and acceptance. The AI did research, scaffolding,
code, debugging and evidence collection, and verified each step against the live workspace.

## Workflow

| Phase | What the AI did | How I steered / verified |
|---|---|---|
| Discovery | Read FE Bar rubric + FY27 Industry Outcome Maps via Glean, and read our Salesforce **schema read-only** (`Opportunity`, `UseCase__c` U1–U6 stage model, days-in-stage, health, eval path, blockers) to borrow a realistic funnel structure | Chose retail media (Commerce Media Networks) and the NorthPeak persona. Read-only rule for SFDC |
| Architecture | Drafted `docs/architecture.html` (diagram, layer table, trade-offs, plan) for review before any build | Approved with changes: Salesforce-shaped raw data, apx React/FastAPI app, CEDipEngineering repo |
| Source extracts | Wrote the extract notebook (Salesforce Bulk API shape, incremental `SystemModstamp` semantics, ad-platform delivery feed) and **validated volumes and KPI ranges locally** before running it on Databricks | Reviewed that the numbers are credible for a $2B commitment book |
| Pipeline | Lakeflow declarative pipeline (Auto Loader, AUTO CDC SCD1/SCD2, expectations, gold MVs with row filters / masks) | First deploy succeeded; checked gold KPIs with SQL |
| GenAI | Benchmarked `ai_query` options live: found `responseFormat` unsupported for Claude Haiku 5.5, that `temperature` is rejected, and that adaptive thinking needs `max_tokens ≥ 1000`. Switched to JSON-in-text + `from_json`. Tightened the prompt after seeing routine "IO redlines" misread as legal blockers | Accepted after a 2k-note throughput test (0 errors) |
| ML | Point-in-time feature snapshots, LightGBM vs LR baseline, UC registry, SHAP → plain-English drivers, back-test | Required time-based split and leakage guard |
| Serving / App | Discovered that Lakebase Autoscaling, synced tables, Genie spaces and apps are all bundle resources, so the whole solution deploys from one bundle. Adapted the apx Lakebase module from provisioned instances to Autoscaling endpoints | UX review of cockpit / queue / Genie pages |
| Governance blockers | Found no `CREATE CATALOG` on the shared metastore, so used **Lakebase change data feed → Delta** for write-back instead of a Lakebase UC catalog. Prefixed all account-level objects (`cedip_npm_*`) because the account is shared | Approved approach |
| Security test | Ran the same SQL as an East-seller service principal. Masks worked, but the **row filter let the seller see every region**: inside the policy function, `m.sales_region = sales_region` bound to the mapping table's own column (parameter shadowing). Renamed the parameter to `row_region` and re-proved it: the seller now sees East only | Testing with a real non-admin principal, not just admin queries, is what caught it |
| Independent review | A second model (Claude Fable 5.2, read-only, fresh context) reviewed the whole repo and live workspace against the rubric. It found: the app trusted the browser's region parameter; some gold tables (seller notes, open negotiations) were readable by sellers without a row filter; the value claim ignored a budget-only baseline, annualized over too short a window and didn't net out replacement campaigns; a fiscal-quarter label bug; tags failing silently; no job schedule. All were fixed and re-proved: the app now resolves each caller's regions from the UC row filter (`backend/scope.py`), sellers get table-level grants only, and the value is a net range ($18–30M) with the baseline shown | Asking for an adversarial review by a model that hadn't seen the build conversation caught what self-review missed |
| Evidence | Wrote `scripts/export_run_notebooks.py` (decodes job-run exports into `.ipynb` + `.md` **with real outputs**) and `scripts/collect_evidence.py` (queries the live system into `evidence/*.md`) | Evaluators read text only, so every claim has text evidence |

## Prompt patterns that worked

- **"Design first, show me, then build"**: an HTML architecture review gate before writing code.
- **Validate locally before scaling**: run the extract logic on a laptop, check volumes and KPI ranges, then deploy.
- **Probe before committing**: tiny live experiments (200–2,000 rows) to pick model, parameters and throughput before scaling.
- **Guardrails stated up front**: Salesforce read-only. Additive-only changes on the shared account. No customer data. Confirm before outward-facing actions (GitHub push).

## Conversation ID

Claude Code session ID: _(added to the FE Bar submission form)_.
