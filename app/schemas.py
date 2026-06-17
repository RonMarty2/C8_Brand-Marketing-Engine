from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OfferingType(str, Enum):
    product = "product"
    service = "service"


class Evidence(StrictBaseModel):
    id: str = Field(min_length=1, examples=["MIE-EV-001"])
    source: str = Field(min_length=1, examples=["interviews:segment-a"])
    summary: str = Field(min_length=1)


class EvidenceClaim(StrictBaseModel):
    text: str = Field(min_length=1)
    evidence_ids: list[str] = Field(min_length=1)


class MarketSegment(StrictBaseModel):
    name: str = Field(min_length=1)
    needs: list[str] = Field(min_length=1)
    evidence_ids: list[str] = Field(min_length=1)


class Competitor(StrictBaseModel):
    name: str = Field(min_length=1)
    positioning: str = Field(min_length=1)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(min_length=1)


class ChannelObservation(StrictBaseModel):
    name: str = Field(min_length=1, examples=["Instagram"])
    role: str = Field(min_length=1, examples=["discovery"])
    evidence_ids: list[str] = Field(min_length=1)


class MIEContext(StrictBaseModel):
    source_engine: Literal["market-intelligence-engine"] = "market-intelligence-engine"
    market_summary: str = Field(min_length=1)
    geography: str = Field(min_length=1)
    target_segments: list[MarketSegment] = Field(min_length=1)
    customer_pains: list[EvidenceClaim] = Field(min_length=1)
    competitors: list[Competitor] = Field(default_factory=list)
    channels_observed: list[ChannelObservation] = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_evidence_refs(self) -> "MIEContext":
        known = {item.id for item in self.evidence}
        referenced: set[str] = set()
        for segment in self.target_segments:
            referenced.update(segment.evidence_ids)
        for pain in self.customer_pains:
            referenced.update(pain.evidence_ids)
        for competitor in self.competitors:
            referenced.update(competitor.evidence_ids)
        for channel in self.channels_observed:
            referenced.update(channel.evidence_ids)

        missing = sorted(referenced - known)
        if missing:
            raise ValueError(f"MIE evidence_ids not found in evidence catalog: {', '.join(missing)}")
        return self


class StrategyContext(StrictBaseModel):
    source_engine: Literal["strategy-business-engine"] = "strategy-business-engine"
    business_model: str = Field(min_length=1)
    strategic_objectives: list[str] = Field(min_length=1)
    differentiators: list[str] = Field(min_length=1)
    constraints: list[str] = Field(default_factory=list)
    growth_thesis: str = Field(min_length=1)


class OperationsContext(StrictBaseModel):
    source_engine: Literal["operations-feasibility-engine"] = "operations-feasibility-engine"
    delivery_model: str = Field(min_length=1)
    capacity: str = Field(min_length=1)
    geographic_scope: str = Field(min_length=1)
    operational_constraints: list[str] = Field(default_factory=list)


class Offering(StrictBaseModel):
    type: OfferingType
    name: str | None = None
    description: str = Field(min_length=1)
    price_band: str | None = None
    lifecycle_stage: str = Field(default="launch")


class BrandPreferences(StrictBaseModel):
    language: str = Field(default="es")
    forbidden_terms: list[str] = Field(default_factory=list)
    tone_keywords: list[str] = Field(default_factory=list)
    visual_preferences: list[str] = Field(default_factory=list)


class AdapterRequest(StrictBaseModel):
    enabled: bool = False
    provider: str | None = Field(default=None, examples=["ideogram"])
    model: str | None = Field(default=None, examples=["ideogram-v3"])

    @model_validator(mode="after")
    def validate_provider_when_enabled(self) -> "AdapterRequest":
        if self.enabled and not self.provider:
            raise ValueError("provider is required when adapter_request.enabled is true")
        return self


class BrandMarketingRequest(StrictBaseModel):
    project_id: str = Field(min_length=1)
    offering: Offering
    mie: MIEContext
    strategy: StrategyContext
    operations: OperationsContext
    brand_preferences: BrandPreferences = Field(default_factory=BrandPreferences)
    adapter_request: AdapterRequest = Field(default_factory=AdapterRequest)


class BudgetedMarketingRequest(BrandMarketingRequest):
    total_budget: Decimal = Field(gt=0, examples=["12000.00"])
    currency: str = Field(default="USD", min_length=3, max_length=3)
    start_period: str = Field(default="2026-07", pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    periods: int = Field(default=3, ge=1, le=24)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()


class MarketingAuditRequest(BrandMarketingRequest):
    total_budget: Decimal | None = Field(default=None, gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()


class MarketBasis(StrictBaseModel):
    source_engines: list[str]
    evidence_ids: list[str]
    market_summary: str


class NameOption(StrictBaseModel):
    name: str
    rationale: str
    positioning_angle: str
    evidence_ids: list[str]
    risk_notes: list[str]


class NameOptionsResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    market_basis: MarketBasis
    options: list[NameOption]


class ValueProposition(StrictBaseModel):
    target_segment: str
    customer_problem: str
    commercial_promise: str
    proof_points: list[str]


class BrandPlatform(StrictBaseModel):
    purpose: str
    promise: str
    positioning: str
    personality_traits: list[str]
    tone_of_voice: list[str]


class VisualGuidelines(StrictBaseModel):
    palette: dict[str, str]
    typography_direction: str
    imagery_direction: str
    accessibility_notes: list[str]


class IdentityBriefResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    value_proposition: ValueProposition
    brand_platform: BrandPlatform
    visual_guidelines: VisualGuidelines
    market_basis: MarketBasis


class LogoBrief(StrictBaseModel):
    concept: str
    symbol_direction: str
    typography: str
    color_use: str
    usage_notes: list[str]
    do_not_use: list[str]
    evidence_ids: list[str]


class AdapterPayload(StrictBaseModel):
    provider: str
    model: str | None
    prompt: str
    constraints: list[str]
    metadata: dict[str, str]


class LogoBriefsResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    image_generation_executed: Literal[False] = False
    adapter_enabled: bool
    briefs: list[LogoBrief]
    adapter_payloads: list[AdapterPayload]
    market_basis: MarketBasis


class MarketingMixElement(StrictBaseModel):
    p: str
    decision: str
    rationale: str
    evidence_ids: list[str]


class MarketingMixResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    offering_type: OfferingType
    mix_model: Literal["4P", "7P"]
    mix: list[MarketingMixElement]
    market_basis: MarketBasis


class ChannelPlanItem(StrictBaseModel):
    channel: str
    role: str
    objective: str
    message_angle: str
    cadence: str
    kpis: list[str]
    evidence_ids: list[str]


class ChannelPlanResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    channels: list[ChannelPlanItem]
    calendar_actions: list[dict[str, str]]
    market_basis: MarketBasis


class BudgetAllocation(StrictBaseModel):
    category: str
    channel: str | None
    amount: Decimal
    percent: Decimal
    rationale: str
    evidence_ids: list[str]


class BudgetCalendarItem(StrictBaseModel):
    period: str
    action: str
    amount: Decimal
    channel: str | None


class SimuladorProBudgetPreview(StrictBaseModel):
    destination_engine: Literal["simuladorPRO"] = "simuladorPRO"
    source_engine: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    currency: str
    total_budget: Decimal
    budget_lines: list[dict[str, str]]


class PromoBudgetResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    currency: str
    total_budget: Decimal
    allocations: list[BudgetAllocation]
    calendar: list[BudgetCalendarItem]
    simuladorpro_handoff_preview: SimuladorProBudgetPreview
    market_basis: MarketBasis


class FinancialHandoffResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    destination_engine: Literal["simuladorPRO"] = "simuladorPRO"
    payload_type: Literal["marketing_budget"] = "marketing_budget"
    currency: str
    total_budget: Decimal
    lines: list[dict[str, str]]
    assumptions: list[str]
    market_basis: MarketBasis


class AuditCheck(StrictBaseModel):
    code: str
    status: Literal["pass", "warn", "fail"]
    message: str


class AuditResponse(StrictBaseModel):
    service: Literal["brand-marketing-engine"] = "brand-marketing-engine"
    project_id: str
    status: Literal["pass", "warn", "fail"]
    checks: list[AuditCheck]
    feeds: list[str]
    consumes: list[str]
    market_basis: MarketBasis

