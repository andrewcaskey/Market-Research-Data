from pydantic import BaseModel
from typing import Optional
from enum import Enum
from datetime import date, datetime


class GeographicLayerOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class MacroMetricOut(BaseModel):
    id: int
    geo_layer_id: int
    metric_name: str
    value: Optional[str] = None
    unit: Optional[str] = None
    year: Optional[int] = None
    source_url: Optional[str] = None
    is_dated: bool

    model_config = {"from_attributes": True}


class IndustrySectorOut(BaseModel):
    id: int
    geo_layer_id: int
    sector_name: str
    market_size: Optional[str] = None
    market_size_unit: Optional[str] = None
    growth_rate: Optional[str] = None
    growth_rate_period: Optional[str] = None
    trend_1: Optional[str] = None
    trend_2: Optional[str] = None
    trend_3: Optional[str] = None
    source_notes: Optional[str] = None

    model_config = {"from_attributes": True}


class MarketDynamicOut(BaseModel):
    id: int
    geo_layer_id: int
    type: str
    description: str
    time_horizon: Optional[str] = None

    model_config = {"from_attributes": True}


class SalesCorridorOut(BaseModel):
    id: int
    corridor_name: str
    dominant_sectors: Optional[list[str]] = None
    competitive_intensity: Optional[str] = None
    entry_tactics: Optional[str] = None
    notes: Optional[str] = None

    model_config = {"from_attributes": True}


class AnchorEmployerOut(BaseModel):
    id: int
    employer_name: str
    industry: Optional[str] = None
    corridor_id: Optional[int] = None
    notes: Optional[str] = None

    model_config = {"from_attributes": True}


class SoWhatInsightOut(BaseModel):
    id: int
    geo_layer_id: int
    insight_text: str
    category: str

    model_config = {"from_attributes": True}


class SourceOut(BaseModel):
    id: int
    title: str
    url: Optional[str] = None
    publisher: Optional[str] = None

    model_config = {"from_attributes": True}


class SearchResult(BaseModel):
    table: str
    id: int
    matched_text: str
    record: dict


# ── Live Intelligence Schemas ──────────────────────────────────────────────

class MarketSignalOut(BaseModel):
    id: int
    source: str
    signal_type: str
    series_id: Optional[str] = None
    sector_tag: Optional[str] = None
    geo_tag: Optional[str] = None
    title: Optional[str] = None
    raw_value: Optional[float] = None
    text_content: Optional[str] = None
    source_url: Optional[str] = None
    observation_date: date
    fetched_at: datetime
    metadata_json: Optional[dict] = None

    model_config = {"from_attributes": True}


class AiInsightOut(BaseModel):
    id: int
    insight_type: str
    sector_tag: Optional[str] = None
    geo_tag: Optional[str] = None
    headline: str
    body: str
    sentiment: Optional[str] = None
    confidence: Optional[str] = None
    model_used: str
    tokens_used: Optional[int] = None
    analysis_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


class OpportunityAlertOut(BaseModel):
    id: int
    alert_type: str
    urgency: str
    title: str
    description: str
    action_recommendation: str
    sector_tag: Optional[str] = None
    geo_tag: Optional[str] = None
    related_insight_id: Optional[int] = None
    related_signal_id: Optional[int] = None
    is_dismissed: bool
    dismissed_at: Optional[datetime] = None
    valid_until: Optional[date] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IntelligenceBriefSummaryOut(BaseModel):
    id: int
    brief_date: date
    title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class IntelligenceBriefOut(BaseModel):
    id: int
    brief_date: date
    title: str
    executive_summary: str
    top_opportunities: list
    macro_summary: str
    sector_highlights: list
    risks_to_watch: str
    model_used: str
    tokens_used: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}
