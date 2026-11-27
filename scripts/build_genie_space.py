"""Generate the Genie space definition (serialized_space v2) for the NorthPeak Media+ ad sales funnel.

Writes resources/genie/ad_sales_funnel.geniespace.json, deployed by the bundle (resources/genie.yml).
    python scripts/build_genie_space.py --catalog cedip_febar_catalog
"""
import argparse
import hashlib
import json
from pathlib import Path


def gid(seed: str) -> str:
    return hashlib.md5(seed.encode()).hexdigest()


def lines(sql: str) -> list[str]:
    parts = sql.strip().split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def build(c: str) -> dict:
    g = f"{c}.gold"
    tables = {
        f"{g}.mv_commit_realization": "Metric view. Use for ALL commit realization, committed $, delivered $, forecast and leakage KPIs (one row = one JBP commitment).",
        f"{g}.mv_campaign_funnel": "Metric view. Use for stage conversion rates, losses and median days in stage (one row = campaign x stage visited).",
        f"{g}.campaign_360": "One row per media campaign with stage, budget, delivery, AI note insight (blocker, sentiment, summary), model risk score, drivers, revenue at risk and recommended action.",
        f"{g}.jbp_commit_forecast": "One row per won JBP commitment with committed / delivered / forecast / leakage and revenue at risk in open campaigns.",
        f"{g}.note_insights": "Seller call notes enriched by AI: blocker_category, sentiment, competitor_mentioned, summary (one row = one note).",
    }
    text = (
        "You answer questions for NorthPeak Media+ (the retail media network of NorthPeak Retail) sales leaders and sellers "
        "about the ad sales funnel: JBP commitments from CPG brands, the media campaigns that realize them, and delivered spend.\n"
        "Glossary: JBP = Joint Business Plan, an annual ad spend commitment by a brand (Salesforce Opportunity). "
        "Campaign stages: C1 Brief Received, C2 Planning, C3 Proposal & Measurement, C4 IO Negotiation, C5 IO Signed, C6 Live, then Completed or Lost. "
        "Open = C1..C5. IO = insertion order (signed contract for a campaign).\n"
        "Fiscal year runs February to January and is named by the year it ends: FY27 = Feb 2026 - Jan 2027 (current year), FY26 = Feb 2025 - Jan 2026. "
        "Always filter fiscal_year with values like 'FY27'. 'This year' means FY27, 'last year' means FY26.\n"
        "Commit realization = delivered spend / committed amount. Forecast realization adds live remaining spend and probability-weighted open campaigns. "
        "Leakage = committed dollars not delivered. Revenue at risk = open campaign budget x model risk_score (the recoverable part).\n"
        "Prefer the metric views (MEASURE(...) syntax) for KPI rollups; use campaign_360 for campaign-level lists and drivers; use note_insights for blocker and sentiment questions. "
        "risk_tier is High / Medium / Low. Show money in $M with one decimal and rates as percentages. "
        "When listing campaigns or JBPs, include advertiser_name and seller_name and sort by revenue_at_risk descending unless asked otherwise.\n"
        "Amounts are US dollars. Committed totals per fiscal year are in the billions (e.g. 2050012000 = $2.05B): format large numbers as $B or $M correctly.\n"
        "'Right now', 'currently', 'open' and 'at risk' refer to the latest data snapshot: use status = 'Open' in campaign_360 or fiscal_year = 'FY27' in jbp_commit_forecast. Do not ask for a time period.\n"
        "Unplanned commitment = the unplanned_commitment column / measure (committed dollars minus budget planned in active, non-lost campaigns). Do not recompute it from planned_budget_total."
    )
    examples = [
        ("What is our forecast commit realization for FY27 by category?", f"""
SELECT category, MEASURE(committed_amount) AS committed, MEASURE(forecast_realization) AS forecast_realization,
       MEASURE(leakage_forecast) AS leakage_forecast
FROM {g}.mv_commit_realization
WHERE fiscal_year = 'FY27'
GROUP BY category
ORDER BY leakage_forecast DESC"""),
        ("How has commit realization trended by fiscal year?", f"""
SELECT fiscal_year, MEASURE(committed_amount) AS committed, MEASURE(delivered_spend) AS delivered,
       MEASURE(commit_realization) AS realization_to_date, MEASURE(forecast_realization) AS forecast_realization
FROM {g}.mv_commit_realization
GROUP BY fiscal_year
ORDER BY fiscal_year"""),
        ("Compare C3 stage conversion between clean room and standard measurement", f"""
SELECT fiscal_year, measurement_path, MEASURE(stage_conversion_rate) AS conversion_rate,
       MEASURE(median_days_in_stage) AS median_days, MEASURE(budget_lost_in_stage) AS budget_lost
FROM {g}.mv_campaign_funnel
WHERE stage = 'C3 - Proposal & Measurement'
GROUP BY fiscal_year, measurement_path
ORDER BY fiscal_year, measurement_path"""),
        ("Top 10 open campaigns by revenue at risk", f"""
SELECT advertiser_name, campaign_name, seller_name, sales_region, stage, planned_budget, risk_score, revenue_at_risk,
       ai_blocker, driver_1, recommended_action
FROM {g}.campaign_360
WHERE status = 'Open'
ORDER BY revenue_at_risk DESC
LIMIT 10"""),
        ("Which 10 JBPs have the most revenue at risk right now?", f"""
SELECT advertiser_name, jbp_name, seller_name, sales_region, committed_amount, forecast_realization,
       revenue_at_risk_open, high_risk_campaigns
FROM {g}.jbp_commit_forecast
WHERE fiscal_year = 'FY27'
ORDER BY revenue_at_risk_open DESC
LIMIT 10"""),
        ("How much FY27 committed money is not yet planned into any active campaign?", f"""
SELECT MEASURE(unplanned_commitment) AS unplanned_commitment, MEASURE(committed_amount) AS committed_amount
FROM {g}.mv_commit_realization
WHERE fiscal_year = 'FY27'"""),
        ("Which blockers show up most in notes for high-risk open campaigns?", f"""
SELECT ai_blocker, count(*) AS campaigns, sum(revenue_at_risk) AS revenue_at_risk
FROM {g}.campaign_360
WHERE status = 'Open' AND risk_tier = 'High' AND ai_blocker IS NOT NULL
GROUP BY ai_blocker
ORDER BY revenue_at_risk DESC"""),
    ]
    samples = [
        "What is our forecast commit realization for FY27 vs FY26?",
        "Which 10 JBPs have the most revenue at risk right now?",
        "Does clean-room measurement slow campaigns down at the proposal stage?",
        "Which sellers have the most high-risk open campaigns?",
        "What blockers do seller notes mention most this quarter?",
    ]
    benchmarks = examples[:3] + [
        ("How many open campaigns are high risk and how much revenue is at risk?", f"""
SELECT count(*) AS high_risk_campaigns, sum(revenue_at_risk) AS revenue_at_risk
FROM {g}.campaign_360 WHERE status = 'Open' AND risk_tier = 'High'"""),
        ("What share of open campaigns with an AI-detected blocker have no blocker tagged in Salesforce?", f"""
SELECT avg(CASE WHEN seller_tagged_blocker IS NULL THEN 1.0 ELSE 0.0 END) AS share_untagged
FROM {g}.campaign_360 WHERE status = 'Open' AND ai_blocker IS NOT NULL"""),
    ]
    return {
        "version": 2,
        "config": {"sample_questions": sorted(
            [{"id": gid("sq" + q), "question": [q]} for q in samples], key=lambda x: x["id"])},
        "data_sources": {"tables": sorted(
            [{"identifier": t, "description": [d]} for t, d in tables.items()], key=lambda x: x["identifier"])},
        "instructions": {
            "text_instructions": [{"id": gid("instructions"), "content": [text]}],
            "example_question_sqls": sorted(
                [{"id": gid("ex" + q), "question": [q], "sql": lines(s)} for q, s in examples], key=lambda x: x["id"]),
        },
        "benchmarks": {"questions": sorted(
            [{"id": gid("bm" + q), "question": [q], "answer": [{"format": "SQL", "content": lines(s)}]}
             for q, s in benchmarks], key=lambda x: x["id"])},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="cedip_febar_catalog")
    a = ap.parse_args()
    out = Path(__file__).resolve().parents[1] / "resources" / "genie" / "ad_sales_funnel.geniespace.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build(a.catalog), indent=2))
    print(f"wrote {out}")
