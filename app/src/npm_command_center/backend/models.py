from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel
from sqlmodel import Field, SQLModel

from .. import __version__


class VersionOut(BaseModel):
    version: str

    @classmethod
    def from_metadata(cls):
        return cls(version=__version__)


# ---------------------------------------------------------------- Lakebase write-back (OLTP)
class SellerAction(SQLModel, table=True):
    """Actions sellers take on AI-flagged campaigns. Native Lakebase table, replicated back to the lakehouse."""

    __tablename__ = "seller_actions"
    __table_args__ = {"schema": "app"}

    action_id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_id: str = Field(index=True)
    campaign_name: str | None = None
    advertiser_name: str | None = None
    seller_id: str | None = None
    actor_email: str | None = None
    action_type: str  # acknowledged | next_step_logged | escalated | dismissed
    note: str | None = None
    ai_recommendation: str | None = None
    ai_draft_used: bool = False
    risk_score_at_action: float | None = None
    revenue_at_risk_at_action: float | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SellerActionIn(BaseModel):
    action_type: Literal["acknowledged", "next_step_logged", "escalated", "dismissed"]
    note: str | None = None
    ai_draft_used: bool = False


class SellerActionOut(BaseModel):
    action_id: str
    campaign_id: str
    campaign_name: str | None
    advertiser_name: str | None
    actor_email: str | None
    action_type: str
    note: str | None
    ai_draft_used: bool
    risk_score_at_action: float | None
    revenue_at_risk_at_action: float | None
    created_at: datetime


# ---------------------------------------------------------------- Personas
class SellerOut(BaseModel):
    seller_id: str
    seller_name: str
    seller_email: str
    seller_title: str | None
    sales_region: str
    manager_name: str | None


class MeOut(BaseModel):
    email: str | None
    display_name: str | None
    persona: Literal["leadership", "seller"]
    seller: SellerOut | None = None
    regions: list[str] = []
    all_regions: bool = False


# ---------------------------------------------------------------- Exec cockpit
class KpiOut(BaseModel):
    fiscal_year: str
    region: str | None
    committed: float
    delivered: float
    forecast_delivered: float
    realization_to_date: float
    forecast_realization: float
    prior_year_realization: float | None
    leakage_forecast: float
    revenue_at_risk_open: float
    unplanned_commitment: float
    open_campaigns: int
    high_risk_campaigns: int
    jbps: int
    commitment_elapsed_pct: float
    as_of: datetime | None


class RealizationPoint(BaseModel):
    fiscal_year: str
    committed: float
    delivered: float
    forecast_delivered: float
    realization: float
    forecast_realization: float
    is_forecast: bool


class BreakdownRow(BaseModel):
    dimension: str
    committed: float
    forecast_realization: float
    leakage_forecast: float
    revenue_at_risk_open: float
    high_risk_campaigns: int


class FunnelStage(BaseModel):
    stage: str
    stage_order: int
    entries: int
    advanced: int
    lost: int
    conversion_rate: float | None
    median_days: float | None
    budget_lost: float


class FunnelOut(BaseModel):
    fiscal_year: str
    measurement_path: str | None
    stages: list[FunnelStage]


class JbpRow(BaseModel):
    jbp_id: str
    jbp_name: str
    advertiser_name: str
    category: str
    sales_region: str
    seller_name: str
    committed_amount: float
    delivered_spend: float
    forecast_realization: float
    leakage_forecast: float
    revenue_at_risk_open: float
    high_risk_campaigns: int


# ---------------------------------------------------------------- Seller queue
class QueueItem(BaseModel):
    campaign_id: str
    campaign_name: str
    jbp_name: str
    advertiser_name: str
    category: str
    advertiser_tier: str
    sales_region: str
    seller_id: str
    seller_name: str
    stage: str
    days_in_current_stage: float | None
    ad_product: str
    measurement_path: str
    primary_competitor: str
    planned_budget: float
    flight_start: date | None
    flight_end: date | None
    seller_health: str | None
    seller_tagged_blocker: str | None
    days_since_last_activity: float | None
    activities_14d: int | None
    ai_blocker: str | None
    latest_note_summary: str | None
    latest_note_sentiment: str | None
    p_advance: float | None
    risk_score: float | None
    risk_tier: str | None
    driver_1: str | None
    driver_2: str | None
    driver_3: str | None
    protective_factor: str | None
    revenue_at_risk: float
    recommended_action: str | None
    seller_priority_rank: int
    last_action: str | None = None
    last_action_at: datetime | None = None


class QueueOut(BaseModel):
    scope: str
    total_open: int
    total_revenue_at_risk: float
    high_risk: int
    items: list[QueueItem]


class CampaignDetailOut(BaseModel):
    item: QueueItem
    actions: list[SellerActionOut]


class DraftOut(BaseModel):
    campaign_id: str
    plan: str
    email_subject: str
    email_body: str
    model: str


# ---------------------------------------------------------------- Genie
class GenieAskIn(BaseModel):
    question: str
    conversation_id: str | None = None


class GenieAnswerOut(BaseModel):
    conversation_id: str
    message_id: str
    status: str
    text: str | None = None
    sql: str | None = None
    sql_description: str | None = None
    columns: list[str] = []
    rows: list[list[Any]] = []
    suggested_questions: list[str] = []
    identity: str
