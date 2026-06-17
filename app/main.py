from __future__ import annotations

from fastapi import FastAPI

from app.schemas import (
    AuditResponse,
    BrandMarketingRequest,
    BudgetedMarketingRequest,
    ChannelPlanResponse,
    FinancialHandoffResponse,
    IdentityBriefResponse,
    LogoBriefsResponse,
    MarketingAuditRequest,
    MarketingMixResponse,
    NameOptionsResponse,
    PromoBudgetResponse,
)
from app.services import BrandMarketingEngine


app = FastAPI(
    title="brand-marketing-engine",
    version="0.1.0",
    description=(
        "Independent branding, commercial positioning and marketing planning service. "
        "It consumes MIE, strategy-business-engine and operations-feasibility-engine, "
        "and feeds simuladorPRO, academic-document-engine and defense-qa-engine."
    ),
    contact={"name": "C8 Brand Marketing Engine"},
)

engine = BrandMarketingEngine()


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "brand-marketing-engine"}


@app.post("/v1/brand/name-options", response_model=NameOptionsResponse, tags=["brand"])
def name_options(payload: BrandMarketingRequest) -> NameOptionsResponse:
    return engine.build_name_options(payload)


@app.post("/v1/brand/identity-brief", response_model=IdentityBriefResponse, tags=["brand"])
def identity_brief(payload: BrandMarketingRequest) -> IdentityBriefResponse:
    return engine.build_identity_brief(payload)


@app.post("/v1/brand/logo-briefs", response_model=LogoBriefsResponse, tags=["brand"])
def logo_briefs(payload: BrandMarketingRequest) -> LogoBriefsResponse:
    return engine.build_logo_briefs(payload)


@app.post("/v1/marketing/mix", response_model=MarketingMixResponse, tags=["marketing"])
def marketing_mix(payload: BrandMarketingRequest) -> MarketingMixResponse:
    return engine.build_marketing_mix(payload)


@app.post("/v1/marketing/channel-plan", response_model=ChannelPlanResponse, tags=["marketing"])
def channel_plan(payload: BrandMarketingRequest) -> ChannelPlanResponse:
    return engine.build_channel_plan(payload)


@app.post("/v1/marketing/promo-budget", response_model=PromoBudgetResponse, tags=["marketing"])
def promo_budget(payload: BudgetedMarketingRequest) -> PromoBudgetResponse:
    return engine.build_promo_budget(payload)


@app.post("/v1/marketing/financial-handoff", response_model=FinancialHandoffResponse, tags=["marketing"])
def financial_handoff(payload: BudgetedMarketingRequest) -> FinancialHandoffResponse:
    return engine.build_financial_handoff(payload)


@app.post("/v1/marketing/audit", response_model=AuditResponse, tags=["marketing"])
def audit(payload: MarketingAuditRequest) -> AuditResponse:
    return engine.audit(payload)

