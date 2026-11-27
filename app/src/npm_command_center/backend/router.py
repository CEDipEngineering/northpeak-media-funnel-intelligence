"""NorthPeak Media+ Funnel Command Center API.

Reads   : Lakebase synced tables (schema `lakebase`): sub-10ms operational reads for the cockpit and work queue.
Writes  : Lakebase native table `app.seller_actions`: seller write-back, replicated to the lakehouse.
AI      : Foundation Model API (Claude) for next-step drafting; Genie Conversation API (on behalf of the user,
          so Unity Catalog row filters apply) for natural-language questions.
Access  : every data route takes `ScopeDep` (see scope.py): the caller's regions come from the UC row filter,
          evaluated as the user, and are enforced server-side. The browser's region picker can only narrow it.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from typing import Any

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import ChatMessage, ChatMessageRole
from fastapi import HTTPException, Query
from sqlmodel import Session, col, select, text

from .core import Dependencies, create_router
from .core._config import logger
from .scope import ScopeDep
from .models import (
    BreakdownRow, CampaignDetailOut, DraftOut, FunnelOut, FunnelStage, GenieAnswerOut, GenieAskIn, JbpRow, KpiOut,
    MeOut, QueueItem, QueueOut, RealizationPoint, SellerAction, SellerActionIn, SellerActionOut, SellerOut, VersionOut,
)

router = create_router()
SCHEMA = os.environ.get("LAKEBASE_SERVING_SCHEMA", "lakebase")
LLM_ENDPOINT = os.environ.get("LLM_ENDPOINT", "databricks-claude-sonnet-5-5")
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "")
CURRENT_FY = os.environ.get("CURRENT_FISCAL_YEAR", "FY27")


def rows(session: Session, sql: str, **params) -> list[dict[str, Any]]:
    res = session.connection().execute(text(sql), params)
    return [dict(r._mapping) for r in res]


def region_clause(regions: list[str] | None, col: str = "sales_region") -> tuple[str, dict]:
    """SQL fragment restricting rows to the caller's resolved regions (None = every region)."""
    return (f" AND {col} = ANY(:regions)", {"regions": regions}) if regions is not None else ("", {})


FY_RE = re.compile(r"^FY\d{2}$")


def check_fy(fiscal_year: str) -> str:
    if not FY_RE.match(fiscal_year):
        raise HTTPException(400, "fiscal_year must look like FY27")
    return fiscal_year


# ---------------------------------------------------------------- meta / persona
@router.get("/version", response_model=VersionOut, operation_id="version")
async def version():
    return VersionOut.from_metadata()


@router.get("/me", response_model=MeOut, operation_id="me")
def me(headers: Dependencies.Headers, session: Dependencies.Session, scope: ScopeDep):
    email = (headers.user_email or "").lower() or None
    seller = None
    if email:
        r = rows(session, f"SELECT * FROM {SCHEMA}.seller_directory WHERE seller_email = :e", e=email)
        seller = SellerOut(**r[0]) if r else None
    return MeOut(email=email, display_name=headers.user_name,
                 persona="leadership" if scope.all_regions else "seller", seller=seller,
                 regions=list(scope.regions), all_regions=scope.all_regions)


@router.get("/sellers", response_model=list[SellerOut], operation_id="listSellers")
def list_sellers(session: Dependencies.Session, scope: ScopeDep, region: str | None = None):
    rc, p = region_clause(scope.resolve(region))
    return [SellerOut(**r) for r in rows(session, f"""
        SELECT d.* FROM {SCHEMA}.seller_directory d
        WHERE d.seller_title <> 'Regional Sales Director' {rc}
          AND EXISTS (SELECT 1 FROM {SCHEMA}.seller_work_queue q WHERE q.seller_id = d.seller_id)
        ORDER BY d.sales_region, d.seller_name""", **p)]


# ---------------------------------------------------------------- exec cockpit
@router.get("/exec/kpis", response_model=KpiOut, operation_id="execKpis")
def exec_kpis(session: Dependencies.Session, scope: ScopeDep, fiscal_year: str = CURRENT_FY,
              region: str | None = None):
    check_fy(fiscal_year)
    rc, p = region_clause(scope.resolve(region))
    r = rows(session, f"""
        SELECT coalesce(sum(committed_amount),0) committed, coalesce(sum(delivered_spend),0) delivered,
               coalesce(sum(forecast_delivered),0) forecast_delivered, coalesce(sum(leakage_forecast),0) leakage_forecast,
               coalesce(sum(revenue_at_risk_open),0) revenue_at_risk_open,
               coalesce(sum(unplanned_commitment),0) unplanned_commitment, coalesce(sum(open_campaigns),0) open_campaigns,
               coalesce(sum(high_risk_campaigns),0) high_risk_campaigns, count(*) jbps,
               coalesce(sum(committed_amount * commitment_elapsed_pct) / nullif(sum(committed_amount),0),0) elapsed,
               max(as_of) as_of
        FROM {SCHEMA}.jbp_commit_forecast WHERE fiscal_year = :fy {rc}""", fy=fiscal_year, **p)[0]
    prior_fy = f"FY{int(fiscal_year[2:]) - 1}"
    pr = rows(session, f"""SELECT sum(delivered_spend) / nullif(sum(committed_amount),0) r
                           FROM {SCHEMA}.jbp_commit_forecast WHERE fiscal_year = :fy {rc}""", fy=prior_fy, **p)[0]["r"]
    c = float(r["committed"]) or 1.0
    return KpiOut(fiscal_year=fiscal_year, region=region, committed=r["committed"], delivered=r["delivered"],
                  forecast_delivered=r["forecast_delivered"], realization_to_date=float(r["delivered"]) / c,
                  forecast_realization=float(r["forecast_delivered"]) / c,
                  prior_year_realization=float(pr) if pr is not None else None,
                  leakage_forecast=r["leakage_forecast"], revenue_at_risk_open=r["revenue_at_risk_open"],
                  unplanned_commitment=r["unplanned_commitment"], open_campaigns=r["open_campaigns"],
                  high_risk_campaigns=r["high_risk_campaigns"], jbps=r["jbps"],
                  commitment_elapsed_pct=float(r["elapsed"]), as_of=r["as_of"])


@router.get("/exec/realization-trend", response_model=list[RealizationPoint], operation_id="execRealizationTrend")
def realization_trend(session: Dependencies.Session, scope: ScopeDep, region: str | None = None):
    rc, p = region_clause(scope.resolve(region))
    out = []
    for r in rows(session, f"""
        SELECT fiscal_year, sum(committed_amount) c, sum(delivered_spend) d, sum(forecast_delivered) f,
               bool_and(commitment_closed) closed
        FROM {SCHEMA}.jbp_commit_forecast WHERE true {rc} GROUP BY 1 ORDER BY 1""", **p):
        c = float(r["c"]) or 1.0
        out.append(RealizationPoint(fiscal_year=r["fiscal_year"], committed=r["c"], delivered=r["d"],
                                    forecast_delivered=r["f"], realization=float(r["d"]) / c,
                                    forecast_realization=float(r["f"]) / c, is_forecast=not r["closed"]))
    return out


@router.get("/exec/breakdown", response_model=list[BreakdownRow], operation_id="execBreakdown")
def breakdown(session: Dependencies.Session, scope: ScopeDep, by: str = "category", fiscal_year: str = CURRENT_FY,
              region: str | None = None):
    if by not in {"category", "sales_region", "advertiser_tier", "seller_name"}:
        raise HTTPException(400, "unsupported dimension")
    check_fy(fiscal_year)
    rc, p = region_clause(scope.resolve(region))
    return [BreakdownRow(**r) for r in rows(session, f"""
        SELECT {by} AS dimension, sum(committed_amount) committed,
               sum(forecast_delivered) / nullif(sum(committed_amount),0) forecast_realization,
               sum(leakage_forecast) leakage_forecast, sum(revenue_at_risk_open) revenue_at_risk_open,
               sum(high_risk_campaigns)::int high_risk_campaigns
        FROM {SCHEMA}.jbp_commit_forecast WHERE fiscal_year = :fy {rc}
        GROUP BY 1 ORDER BY revenue_at_risk_open DESC LIMIT 15""", fy=fiscal_year, **p)]


@router.get("/exec/funnel", response_model=list[FunnelOut], operation_id="execFunnel")
def funnel(session: Dependencies.Session, scope: ScopeDep, fiscal_year: str = CURRENT_FY, region: str | None = None):
    check_fy(fiscal_year)
    rc, p = region_clause(scope.resolve(region))
    data = rows(session, f"""
        SELECT measurement_path, stage, stage_order, sum(stage_entries)::int entries, sum(advanced)::int advanced,
               sum(lost)::int lost, sum(budget_lost) budget_lost,
               sum(median_days_in_stage * (advanced + lost)) / nullif(sum(advanced + lost),0) median_days
        FROM {SCHEMA}.funnel_summary WHERE fiscal_year = :fy {rc} GROUP BY GROUPING SETS ((stage, stage_order), (measurement_path, stage, stage_order))
        ORDER BY stage_order""", fy=fiscal_year, **p)
    groups: dict[str | None, list[FunnelStage]] = {}
    for r in data:
        closed = r["advanced"] + r["lost"]
        groups.setdefault(r["measurement_path"], []).append(FunnelStage(
            stage=r["stage"], stage_order=r["stage_order"], entries=r["entries"], advanced=r["advanced"], lost=r["lost"],
            conversion_rate=(r["advanced"] / closed) if closed else None,
            median_days=float(r["median_days"]) if r["median_days"] is not None else None, budget_lost=r["budget_lost"]))
    return [FunnelOut(fiscal_year=fiscal_year, measurement_path=k, stages=v) for k, v in groups.items()]


@router.get("/exec/top-jbps", response_model=list[JbpRow], operation_id="execTopJbps")
def top_jbps(session: Dependencies.Session, scope: ScopeDep, fiscal_year: str = CURRENT_FY, region: str | None = None,
             limit: int = Query(12, ge=1, le=100)):
    check_fy(fiscal_year)
    rc, p = region_clause(scope.resolve(region))
    return [JbpRow(**r) for r in rows(session, f"""
        SELECT jbp_id, jbp_name, advertiser_name, category, sales_region, seller_name, committed_amount, delivered_spend,
               forecast_realization, leakage_forecast, revenue_at_risk_open, high_risk_campaigns
        FROM {SCHEMA}.jbp_commit_forecast WHERE fiscal_year = :fy {rc}
        ORDER BY revenue_at_risk_open DESC LIMIT :lim""", fy=fiscal_year, lim=limit, **p)]


# ---------------------------------------------------------------- seller work queue
QUEUE_SQL = f"""
  SELECT q.*, a.action_type AS last_action, a.created_at AS last_action_at
  FROM {SCHEMA}.seller_work_queue q
  LEFT JOIN LATERAL (SELECT action_type, created_at FROM app.seller_actions s
                     WHERE s.campaign_id = q.campaign_id ORDER BY created_at DESC LIMIT 1) a ON true
"""


@router.get("/queue", response_model=QueueOut, operation_id="workQueue")
def work_queue(session: Dependencies.Session, scope: ScopeDep, seller_id: str | None = None,
               region: str | None = None, risk_tier: str | None = None, limit: int = Query(50, ge=1, le=500)):
    where, p = ["true"], {}
    regions = scope.resolve(region)
    if regions is not None:
        where.append("q.sales_region = ANY(:regions)"); p["regions"] = regions
    if seller_id:
        where.append("q.seller_id = :sid"); p["sid"] = seller_id
    if risk_tier:
        where.append("q.risk_tier = :tier"); p["tier"] = risk_tier
    w = " AND ".join(where)
    agg = rows(session, f"""SELECT count(*) n, coalesce(sum(revenue_at_risk),0) rar, count(*) FILTER (WHERE risk_tier='High') hi
                            FROM {SCHEMA}.seller_work_queue q WHERE {w}""", **p)[0]
    items = rows(session, QUEUE_SQL + f" WHERE {w} ORDER BY q.revenue_at_risk DESC LIMIT :lim", lim=limit, **p)
    label = f"seller {seller_id}" if seller_id else (f"region {region}" if region else
                                                     ("all regions" if regions is None else "region " + ", ".join(regions)))
    return QueueOut(scope=label, total_open=agg["n"], total_revenue_at_risk=agg["rar"], high_risk=agg["hi"],
                    items=[QueueItem(**i) for i in items])


def _campaign(session: Session, campaign_id: str, scope) -> dict:
    rc, p = region_clause(scope.resolve(None), "q.sales_region")
    r = rows(session, QUEUE_SQL + f" WHERE q.campaign_id = :cid {rc}", cid=campaign_id, **p)
    if not r:  # same answer for "does not exist" and "outside your region": no information leak
        raise HTTPException(404, "campaign not in your open work queue")
    return r[0]


@router.get("/campaigns/{campaign_id}", response_model=CampaignDetailOut, operation_id="getCampaign")
def get_campaign(campaign_id: str, session: Dependencies.Session, scope: ScopeDep):
    item = _campaign(session, campaign_id, scope)
    acts = session.exec(select(SellerAction).where(SellerAction.campaign_id == campaign_id)
                        .order_by(col(SellerAction.created_at).desc())).all()
    return CampaignDetailOut(item=QueueItem(**item), actions=[SellerActionOut(**a.model_dump()) for a in acts])


@router.post("/campaigns/{campaign_id}/actions", response_model=SellerActionOut, operation_id="logAction")
def log_action(campaign_id: str, body: SellerActionIn, session: Dependencies.Session, scope: ScopeDep):
    c = _campaign(session, campaign_id, scope)
    a = SellerAction(campaign_id=campaign_id, campaign_name=c["campaign_name"], advertiser_name=c["advertiser_name"],
                     seller_id=c["seller_id"], actor_email=scope.email, action_type=body.action_type,
                     note=body.note, ai_recommendation=c["recommended_action"], ai_draft_used=body.ai_draft_used,
                     risk_score_at_action=c["risk_score"], revenue_at_risk_at_action=c["revenue_at_risk"])
    session.add(a)
    session.commit()
    session.refresh(a)
    logger.info(f"seller action {a.action_type} on {campaign_id} by {a.actor_email}")
    return SellerActionOut(**a.model_dump())


@router.get("/actions/recent", response_model=list[SellerActionOut], operation_id="recentActions")
def recent_actions(session: Dependencies.Session, scope: ScopeDep, limit: int = Query(20, ge=1, le=200)):
    q = select(SellerAction)
    regions = scope.resolve(None)
    if regions is not None:
        ids = [r["seller_id"] for r in rows(
            session, f"SELECT seller_id FROM {SCHEMA}.seller_directory WHERE sales_region = ANY(:regions)", regions=regions)]
        q = q.where(col(SellerAction.seller_id).in_(ids))
    acts = session.exec(q.order_by(col(SellerAction.created_at).desc()).limit(limit)).all()
    return [SellerActionOut(**a.model_dump()) for a in acts]


# ---------------------------------------------------------------- GenAI: next-step draft
@router.post("/campaigns/{campaign_id}/draft", response_model=DraftOut, operation_id="draftNextStep")
def draft_next_step(campaign_id: str, session: Dependencies.Session, ws: Dependencies.Client, scope: ScopeDep):
    c = _campaign(session, campaign_id, scope)
    facts = {k: (str(v) if isinstance(v, (datetime,)) else v) for k, v in c.items()
             if k in ("campaign_name", "advertiser_name", "category", "stage", "days_in_current_stage", "ad_product",
                      "measurement_path", "primary_competitor", "planned_budget", "flight_start", "flight_end",
                      "days_since_last_activity", "ai_blocker", "latest_note_summary", "latest_note_sentiment",
                      "risk_score", "driver_1", "driver_2", "driver_3", "recommended_action", "seller_name")}
    prompt = (
        "You are a senior retail media sales coach at NorthPeak Media+ (the retail media network of NorthPeak Retail). "
        "A seller's campaign with a CPG advertiser is at risk of stalling. Using ONLY the facts below, write:\n"
        "1) PLAN: 3 short, concrete next steps for this week (bullets).\n"
        "2) EMAIL: a concise, friendly email from the seller to the brand contact that addresses the blocker and proposes "
        "a specific next meeting. No placeholders other than [Contact first name].\n"
        'Respond as JSON: {"plan": "...", "email_subject": "...", "email_body": "..."}\n\n'
        f"FACTS: {json.dumps(facts, default=str)}")
    try:
        resp = ws.serving_endpoints.query(name=LLM_ENDPOINT, max_tokens=1500,
                                          messages=[ChatMessage(role=ChatMessageRole.USER, content=prompt)])
    except Exception as e:  # endpoint throttled / unavailable: tell the UI, don't 500
        logger.warning(f"draft failed for {campaign_id}: {type(e).__name__}: {str(e)[:200]}")
        raise HTTPException(503, "the drafting model is unavailable right now, try again in a minute")
    content: Any = resp.choices[0].message.content if resp.choices and resp.choices[0].message else ""
    if isinstance(content, list):  # some models return content blocks
        content = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    m = re.search(r"\{.*\}", content or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    return DraftOut(campaign_id=campaign_id, plan=str(d.get("plan") or content or ""),
                    email_subject=str(d.get("email_subject") or ""), email_body=str(d.get("email_body") or ""),
                    model=LLM_ENDPOINT)


# ---------------------------------------------------------------- Genie (on behalf of user)
@router.post("/genie/ask", response_model=GenieAnswerOut, operation_id="askGenie")
def ask_genie(body: GenieAskIn, headers: Dependencies.Headers, ws: Dependencies.Client):
    if not GENIE_SPACE_ID:
        raise HTTPException(503, "GENIE_SPACE_ID not configured")
    if not headers.token:  # never fall back to the app's own identity: Genie must run as the user so row filters apply
        raise HTTPException(401, "Genie needs your identity; no user token on the request")
    g = WorkspaceClient(host=ws.config.host, token=headers.token.get_secret_value(), auth_type="pat")
    identity = f"user:{headers.user_email}"
    if body.conversation_id:
        msg = g.genie.create_message_and_wait(GENIE_SPACE_ID, body.conversation_id, body.question)
    else:
        msg = g.genie.start_conversation_and_wait(GENIE_SPACE_ID, body.question)
    out = GenieAnswerOut(conversation_id=msg.conversation_id, message_id=msg.id or msg.message_id,
                         status=str(msg.status.value if msg.status else ""), identity=identity)
    for att in msg.attachments or []:
        if att.text and att.text.content:
            out.text = (out.text + "\n\n" if out.text else "") + att.text.content
        if att.suggested_questions and att.suggested_questions.questions:
            out.suggested_questions = list(att.suggested_questions.questions)
        if att.query and att.attachment_id:
            out.sql, out.sql_description = att.query.query, att.query.description
            res = g.genie.get_message_attachment_query_result(GENIE_SPACE_ID, msg.conversation_id, out.message_id,
                                                              att.attachment_id)
            sr = res.statement_response
            if sr and sr.manifest and sr.manifest.schema and sr.manifest.schema.columns:
                out.columns = [c.name or "" for c in sr.manifest.schema.columns]
            if sr and sr.result and sr.result.data_array:
                out.rows = sr.result.data_array[:200]
    return out
