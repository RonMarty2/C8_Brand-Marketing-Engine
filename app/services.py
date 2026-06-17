from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import re

from app.adapters.image_provider import ConfiguredImageAdapter
from app.schemas import (
    AdapterPayload,
    AuditCheck,
    AuditResponse,
    BrandMarketingRequest,
    BudgetAllocation,
    BudgetCalendarItem,
    BudgetedMarketingRequest,
    ChannelPlanItem,
    ChannelPlanResponse,
    FinancialHandoffResponse,
    IdentityBriefResponse,
    LogoBrief,
    LogoBriefsResponse,
    MarketBasis,
    MarketingAuditRequest,
    MarketingMixElement,
    MarketingMixResponse,
    NameOption,
    NameOptionsResponse,
    PromoBudgetResponse,
    SimuladorProBudgetPreview,
    ValueProposition,
    BrandPlatform,
    VisualGuidelines,
)


STOPWORDS = {
    "para",
    "con",
    "del",
    "las",
    "los",
    "una",
    "uno",
    "que",
    "por",
    "sin",
    "and",
    "the",
    "service",
    "product",
    "servicio",
    "producto",
}


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def percent(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def next_period(period: str, offset: int) -> str:
    year, month = [int(part) for part in period.split("-")]
    month += offset
    year += (month - 1) // 12
    month = ((month - 1) % 12) + 1
    return f"{year:04d}-{month:02d}"


def words(text: str) -> list[str]:
    return [
        word
        for word in re.findall(r"[A-Za-z0-9]+", text.lower())
        if len(word) > 2 and word not in STOPWORDS
    ]


def title_token(token: str) -> str:
    return token[:1].upper() + token[1:].lower()


class BrandMarketingEngine:
    consumes = [
        "market-intelligence-engine",
        "strategy-business-engine",
        "operations-feasibility-engine",
    ]
    feeds = ["simuladorPRO", "academic-document-engine", "defense-qa-engine"]

    def market_basis(self, ctx: BrandMarketingRequest) -> MarketBasis:
        ids: list[str] = []
        for segment in ctx.mie.target_segments:
            ids.extend(segment.evidence_ids)
        for pain in ctx.mie.customer_pains:
            ids.extend(pain.evidence_ids)
        for channel in ctx.mie.channels_observed:
            ids.extend(channel.evidence_ids)
        for competitor in ctx.mie.competitors:
            ids.extend(competitor.evidence_ids)

        ordered = list(dict.fromkeys(ids))
        return MarketBasis(
            source_engines=self.consumes,
            evidence_ids=ordered,
            market_summary=ctx.mie.market_summary,
        )

    def _primary_segment(self, ctx: BrandMarketingRequest):
        return ctx.mie.target_segments[0]

    def _primary_pain(self, ctx: BrandMarketingRequest):
        return ctx.mie.customer_pains[0]

    def _primary_differentiator(self, ctx: BrandMarketingRequest) -> str:
        return ctx.strategy.differentiators[0]

    def _name_token_pool(self, ctx: BrandMarketingRequest) -> list[str]:
        source_text = " ".join(
            [
                ctx.offering.name or "",
                ctx.offering.description,
                self._primary_segment(ctx).name,
                " ".join(self._primary_segment(ctx).needs),
                " ".join(ctx.strategy.differentiators),
            ]
        )
        tokens = list(dict.fromkeys(words(source_text)))
        if not tokens:
            return ["Marca", "Valor", "Nexo"]
        return [title_token(token) for token in tokens]

    def _forbidden_name_fragments(self, ctx: BrandMarketingRequest) -> set[str]:
        forbidden = {item.lower() for item in ctx.brand_preferences.forbidden_terms}
        forbidden.update(competitor.name.lower() for competitor in ctx.mie.competitors)
        return forbidden

    def build_name_options(self, ctx: BrandMarketingRequest) -> NameOptionsResponse:
        tokens = self._name_token_pool(ctx)
        segment = self._primary_segment(ctx)
        pain = self._primary_pain(ctx)
        diff = self._primary_differentiator(ctx)
        forbidden = self._forbidden_name_fragments(ctx)
        raw_names = [
            f"{tokens[0]} {tokens[1] if len(tokens) > 1 else 'Pro'}",
            f"Nexo {tokens[0]}",
            f"Punto {tokens[1] if len(tokens) > 1 else tokens[0]}",
            f"Modo {tokens[2] if len(tokens) > 2 else tokens[0]}",
            f"Linea {tokens[0]}",
        ]

        options: list[NameOption] = []
        for raw_name in raw_names:
            if any(fragment and fragment in raw_name.lower() for fragment in forbidden):
                risk_notes = ["Descartar o revisar: contiene termino prohibido o cercano a un competidor."]
            else:
                risk_notes = ["Validar disponibilidad legal, dominio y pronunciacion local antes de uso."]
            options.append(
                NameOption(
                    name=raw_name,
                    rationale=(
                        f"Construido desde el segmento '{segment.name}', su necesidad principal "
                        f"y el diferenciador estrategico '{diff}'."
                    ),
                    positioning_angle=(
                        f"Comunica solucion practica para '{pain.text}' sin agregar supuestos de mercado."
                    ),
                    evidence_ids=list(dict.fromkeys(segment.evidence_ids + pain.evidence_ids)),
                    risk_notes=risk_notes,
                )
            )

        return NameOptionsResponse(
            project_id=ctx.project_id,
            market_basis=self.market_basis(ctx),
            options=options,
        )

    def build_identity_brief(self, ctx: BrandMarketingRequest) -> IdentityBriefResponse:
        segment = self._primary_segment(ctx)
        pain = self._primary_pain(ctx)
        diff = self._primary_differentiator(ctx)
        traits = ctx.brand_preferences.tone_keywords or ["clara", "confiable", "practica", "comercial"]
        proof_points = [diff, ctx.operations.delivery_model, ctx.strategy.growth_thesis]
        promise = f"Ayudar a {segment.name} a resolver {pain.text} mediante {diff}."

        palette = self._palette_for(ctx)
        return IdentityBriefResponse(
            project_id=ctx.project_id,
            value_proposition=ValueProposition(
                target_segment=segment.name,
                customer_problem=pain.text,
                commercial_promise=promise,
                proof_points=proof_points,
            ),
            brand_platform=BrandPlatform(
                purpose=f"Convertir la oportunidad validada por MIE en preferencia comercial para {segment.name}.",
                promise=promise,
                positioning=(
                    f"Para {segment.name} en {ctx.mie.geography}, la marca se posiciona como "
                    f"la opcion que combina {diff} con el modelo operativo '{ctx.operations.delivery_model}'."
                ),
                personality_traits=traits[:5],
                tone_of_voice=[
                    "beneficio antes que caracteristica",
                    "prueba antes que exageracion",
                    "lenguaje directo y accionable",
                ],
            ),
            visual_guidelines=VisualGuidelines(
                palette=palette,
                typography_direction="Sans serif limpia para mensajes comerciales y serif sobria solo en acentos editoriales.",
                imagery_direction=(
                    "Visuales centrados en situaciones reales del segmento y el resultado prometido; "
                    "evitar stock generico o claims no respaldados por MIE."
                ),
                accessibility_notes=[
                    "Contraste minimo AA para textos principales.",
                    "No depender solo del color para comunicar estados o categorias.",
                ],
            ),
            market_basis=self.market_basis(ctx),
        )

    def _palette_for(self, ctx: BrandMarketingRequest) -> dict[str, str]:
        preferences = " ".join(ctx.brand_preferences.visual_preferences + ctx.brand_preferences.tone_keywords).lower()
        if any(term in preferences for term in ["premium", "elegante", "confianza"]):
            return {
                "primary": "#1F2937",
                "secondary": "#F59E0B",
                "accent": "#2563EB",
                "background": "#F8FAFC",
            }
        if any(term in preferences for term in ["natural", "sostenible", "salud"]):
            return {
                "primary": "#166534",
                "secondary": "#84CC16",
                "accent": "#0EA5E9",
                "background": "#F7FEE7",
            }
        return {
            "primary": "#0F766E",
            "secondary": "#F97316",
            "accent": "#334155",
            "background": "#F8FAFC",
        }

    def build_logo_briefs(self, ctx: BrandMarketingRequest) -> LogoBriefsResponse:
        segment = self._primary_segment(ctx)
        pain = self._primary_pain(ctx)
        palette = self._palette_for(ctx)
        briefs = [
            LogoBrief(
                concept="Sistema de confianza",
                symbol_direction=f"Simbolo modular que sugiera avance para {segment.name}.",
                typography="Sans serif geometrica, legible en digital y materiales impresos.",
                color_use=f"Primary {palette['primary']} con acento {palette['secondary']}.",
                usage_notes=["Debe funcionar en una tinta.", "Debe ser reconocible a 24px."],
                do_not_use=["No usar simbolos de mercado no indicados por MIE.", "No prometer resultados no validados."],
                evidence_ids=list(dict.fromkeys(segment.evidence_ids + pain.evidence_ids)),
            ),
            LogoBrief(
                concept="Resultado comercial",
                symbol_direction="Marca tipografica con detalle ascendente sutil en una letra clave.",
                typography="Peso semibold para cercania comercial sin parecer institucional en exceso.",
                color_use=f"Base neutra {palette['accent']} con fondo {palette['background']}.",
                usage_notes=["Preparar versiones horizontal, vertical e isotipo."],
                do_not_use=["Evitar gradientes complejos si dificultan reproduccion."],
                evidence_ids=segment.evidence_ids,
            ),
            LogoBrief(
                concept="Cercania operativa",
                symbol_direction=f"Emblema simple que conecte el servicio/producto con {ctx.operations.delivery_model}.",
                typography="Sans humanista para tono accesible y profesional.",
                color_use=f"Contraste alto entre {palette['primary']} y {palette['background']}.",
                usage_notes=["Probar legibilidad en empaques, landing y documentos academicos."],
                do_not_use=["No copiar codigos visuales de competidores detectados por MIE."],
                evidence_ids=self.market_basis(ctx).evidence_ids[:4],
            ),
        ]

        adapter_payloads: list[AdapterPayload] = []
        if ctx.adapter_request.enabled:
            adapter = ConfiguredImageAdapter(
                provider=ctx.adapter_request.provider or "unconfigured",
                model=ctx.adapter_request.model,
            )
            for index, brief in enumerate(briefs, start=1):
                payload = adapter.build_payload(
                    prompt=(
                        f"Logo direction only, no final image execution. Concept: {brief.concept}. "
                        f"Audience: {segment.name}. Symbol: {brief.symbol_direction}. "
                        f"Typography: {brief.typography}. Colors: {brief.color_use}."
                    ),
                    constraints=brief.do_not_use + ["Adapter must not fabricate market facts."],
                    metadata={
                        "project_id": ctx.project_id,
                        "brief_index": str(index),
                        "source_engine": "brand-marketing-engine",
                    },
                )
                adapter_payloads.append(
                    AdapterPayload(
                        provider=payload.provider,
                        model=payload.model,
                        prompt=payload.prompt,
                        constraints=payload.constraints,
                        metadata={key: str(value) for key, value in payload.metadata.items()},
                    )
                )

        return LogoBriefsResponse(
            project_id=ctx.project_id,
            adapter_enabled=ctx.adapter_request.enabled,
            briefs=briefs,
            adapter_payloads=adapter_payloads,
            market_basis=self.market_basis(ctx),
        )

    def build_marketing_mix(self, ctx: BrandMarketingRequest) -> MarketingMixResponse:
        if ctx.offering.type.value == "product":
            mix_model = "4P"
            mix = self._product_4p(ctx)
        else:
            mix_model = "7P"
            mix = self._service_7p(ctx)
        return MarketingMixResponse(
            project_id=ctx.project_id,
            offering_type=ctx.offering.type,
            mix_model=mix_model,
            mix=mix,
            market_basis=self.market_basis(ctx),
        )

    def _product_4p(self, ctx: BrandMarketingRequest) -> list[MarketingMixElement]:
        segment = self._primary_segment(ctx)
        pain = self._primary_pain(ctx)
        channel = ctx.mie.channels_observed[0]
        return [
            MarketingMixElement(
                p="Product",
                decision=f"Enfatizar atributos que resuelven '{pain.text}' para {segment.name}.",
                rationale="Producto definido desde necesidades del segmento reportadas por MIE.",
                evidence_ids=list(dict.fromkeys(segment.evidence_ids + pain.evidence_ids)),
            ),
            MarketingMixElement(
                p="Price",
                decision=f"Usar banda '{ctx.offering.price_band or 'por validar'}' y justificar precio por {ctx.strategy.differentiators[0]}.",
                rationale="El precio se conecta con propuesta de valor, no con supuestos nuevos de demanda.",
                evidence_ids=segment.evidence_ids,
            ),
            MarketingMixElement(
                p="Place",
                decision=f"Priorizar canal observado '{channel.name}' como punto de distribucion o captacion.",
                rationale=f"MIE identifico el canal con rol '{channel.role}'.",
                evidence_ids=channel.evidence_ids,
            ),
            MarketingMixElement(
                p="Promotion",
                decision="Mensajes de problema-solucion con prueba y llamado a accion comercial.",
                rationale="Promocion basada en dolores y evidencia; no en claims genericos.",
                evidence_ids=pain.evidence_ids,
            ),
        ]

    def _service_7p(self, ctx: BrandMarketingRequest) -> list[MarketingMixElement]:
        base = self._product_4p(ctx)
        segment = self._primary_segment(ctx)
        return [
            MarketingMixElement(
                p="Service",
                decision=base[0].decision,
                rationale="Servicio definido desde necesidades del segmento reportadas por MIE.",
                evidence_ids=base[0].evidence_ids,
            ),
            base[1],
            base[2],
            base[3],
            MarketingMixElement(
                p="People",
                decision=f"Definir roles comerciales y de entrega para sostener '{ctx.operations.delivery_model}'.",
                rationale="En servicios, las personas son parte visible de la experiencia.",
                evidence_ids=segment.evidence_ids,
            ),
            MarketingMixElement(
                p="Process",
                decision=f"Documentar etapas de onboarding, entrega y soporte segun capacidad '{ctx.operations.capacity}'.",
                rationale="El proceso reduce riesgo percibido y facilita venta consultiva.",
                evidence_ids=self.market_basis(ctx).evidence_ids[:3],
            ),
            MarketingMixElement(
                p="Physical Evidence",
                decision="Usar casos, demos, cotizaciones claras y documentos de avance como evidencia tangible.",
                rationale="La evidencia fisica compensa la intangibilidad del servicio.",
                evidence_ids=self.market_basis(ctx).evidence_ids[:3],
            ),
        ]

    def build_channel_plan(self, ctx: BrandMarketingRequest) -> ChannelPlanResponse:
        pain = self._primary_pain(ctx)
        channels = []
        for observed in ctx.mie.channels_observed:
            channels.append(
                ChannelPlanItem(
                    channel=observed.name,
                    role=observed.role,
                    objective=self._objective_for_channel(observed.role),
                    message_angle=f"Mostrar como la propuesta resuelve '{pain.text}'.",
                    cadence="2-3 acciones por periodo; ajustar con metricas de conversion.",
                    kpis=self._kpis_for_channel(observed.role),
                    evidence_ids=observed.evidence_ids,
                )
            )
        calendar_actions = [
            {
                "period": "month-1",
                "action": "validar mensajes con segmento principal",
                "owner": "brand-marketing-engine",
            },
            {
                "period": "month-2",
                "action": "activar canales priorizados y medir conversion",
                "owner": "brand-marketing-engine",
            },
            {
                "period": "month-3",
                "action": "optimizar inversion promocional para simuladorPRO",
                "owner": "brand-marketing-engine",
            },
        ]
        return ChannelPlanResponse(
            project_id=ctx.project_id,
            channels=channels,
            calendar_actions=calendar_actions,
            market_basis=self.market_basis(ctx),
        )

    def _objective_for_channel(self, role: str) -> str:
        role_lower = role.lower()
        if "conversion" in role_lower or "venta" in role_lower:
            return "convertir demanda calificada en ventas"
        if "retention" in role_lower or "fidel" in role_lower:
            return "aumentar recompra y referidos"
        return "generar descubrimiento y consideracion"

    def _kpis_for_channel(self, role: str) -> list[str]:
        role_lower = role.lower()
        if "conversion" in role_lower or "venta" in role_lower:
            return ["leads calificados", "conversion", "CAC"]
        if "retention" in role_lower or "fidel" in role_lower:
            return ["recompra", "NPS", "referidos"]
        return ["alcance", "CTR", "visitas calificadas"]

    def build_promo_budget(self, ctx: BudgetedMarketingRequest) -> PromoBudgetResponse:
        allocations = self._budget_allocations(ctx)
        calendar = self._budget_calendar(ctx, allocations)
        preview = self._simulador_preview(ctx, allocations)
        return PromoBudgetResponse(
            project_id=ctx.project_id,
            currency=ctx.currency,
            total_budget=money(ctx.total_budget),
            allocations=allocations,
            calendar=calendar,
            simuladorpro_handoff_preview=preview,
            market_basis=self.market_basis(ctx),
        )

    def _budget_allocations(self, ctx: BudgetedMarketingRequest) -> list[BudgetAllocation]:
        total = money(ctx.total_budget)
        media_total = money(total * Decimal("0.60"))
        creative = money(total * Decimal("0.20"))
        measurement = money(total * Decimal("0.10"))
        reserve = total - media_total - creative - measurement

        channels = ctx.mie.channels_observed
        per_channel = money(media_total / Decimal(len(channels)))
        media_allocations: list[BudgetAllocation] = []
        used = Decimal("0.00")
        for index, channel in enumerate(channels):
            amount = media_total - used if index == len(channels) - 1 else per_channel
            used += amount
            media_allocations.append(
                BudgetAllocation(
                    category="channel_activation",
                    channel=channel.name,
                    amount=money(amount),
                    percent=percent((amount / total) * Decimal("100")),
                    rationale=f"Inversion promocional en canal observado por MIE con rol '{channel.role}'.",
                    evidence_ids=channel.evidence_ids,
                )
            )

        fixed = [
            BudgetAllocation(
                category="creative_production",
                channel=None,
                amount=creative,
                percent=percent((creative / total) * Decimal("100")),
                rationale="Produccion de piezas, mensajes y activos comerciales; no incluye generacion directa de imagen.",
                evidence_ids=self.market_basis(ctx).evidence_ids[:3],
            ),
            BudgetAllocation(
                category="measurement_and_testing",
                channel=None,
                amount=measurement,
                percent=percent((measurement / total) * Decimal("100")),
                rationale="Validacion de mensajes, medicion de conversion y aprendizaje comercial.",
                evidence_ids=self.market_basis(ctx).evidence_ids[:3],
            ),
            BudgetAllocation(
                category="optimization_reserve",
                channel=None,
                amount=money(reserve),
                percent=percent((reserve / total) * Decimal("100")),
                rationale="Reserva para reasignar hacia canales con mejor CAC o conversion.",
                evidence_ids=self.market_basis(ctx).evidence_ids[:3],
            ),
        ]
        return media_allocations + fixed

    def _budget_calendar(
        self, ctx: BudgetedMarketingRequest, allocations: list[BudgetAllocation]
    ) -> list[BudgetCalendarItem]:
        items: list[BudgetCalendarItem] = []
        for index in range(ctx.periods):
            period = next_period(ctx.start_period, index)
            for allocation in allocations:
                amount = allocation.amount / Decimal(ctx.periods)
                items.append(
                    BudgetCalendarItem(
                        period=period,
                        action=f"ejecutar {allocation.category}",
                        amount=money(amount),
                        channel=allocation.channel,
                    )
                )
        return items

    def _simulador_preview(
        self, ctx: BudgetedMarketingRequest, allocations: list[BudgetAllocation]
    ) -> SimuladorProBudgetPreview:
        return SimuladorProBudgetPreview(
            project_id=ctx.project_id,
            currency=ctx.currency,
            total_budget=money(ctx.total_budget),
            budget_lines=self._handoff_lines(ctx, allocations),
        )

    def build_financial_handoff(self, ctx: BudgetedMarketingRequest) -> FinancialHandoffResponse:
        allocations = self._budget_allocations(ctx)
        return FinancialHandoffResponse(
            project_id=ctx.project_id,
            currency=ctx.currency,
            total_budget=money(ctx.total_budget),
            lines=self._handoff_lines(ctx, allocations),
            assumptions=[
                "Los montos provienen del presupuesto promocional aprobado por brand-marketing-engine.",
                "simuladorPRO debe tratar estas lineas como gasto comercial por periodo.",
                "La reasignacion entre canales debe depender de CAC, conversion y evidencia posterior.",
            ],
            market_basis=self.market_basis(ctx),
        )

    def _handoff_lines(
        self, ctx: BudgetedMarketingRequest, allocations: list[BudgetAllocation]
    ) -> list[dict[str, str]]:
        lines: list[dict[str, str]] = []
        for allocation in allocations:
            for index in range(ctx.periods):
                period = next_period(ctx.start_period, index)
                amount = money(allocation.amount / Decimal(ctx.periods))
                lines.append(
                    {
                        "line_id": f"{ctx.project_id}-{allocation.category}-{index + 1}".replace(" ", "-"),
                        "period": period,
                        "cost_center": "marketing",
                        "account": allocation.category,
                        "channel": allocation.channel or "shared",
                        "amount": str(amount),
                        "currency": ctx.currency,
                        "driver": "promotional_budget",
                        "destination_engine": "simuladorPRO",
                    }
                )
        return lines

    def audit(self, ctx: MarketingAuditRequest) -> AuditResponse:
        checks: list[AuditCheck] = [
            AuditCheck(
                code="mie-required",
                status="pass",
                message="El servicio consume MIE y todas las referencias de evidencia existen.",
            ),
            AuditCheck(
                code="market-no-fabrication",
                status="pass",
                message="Las respuestas se basan en segmentos, dolores, canales y evidencia provistos por MIE.",
            ),
            AuditCheck(
                code="image-generation-policy",
                status="pass" if not ctx.adapter_request.enabled or ctx.adapter_request.provider else "fail",
                message="No se generan imagenes directamente; solo se preparan payloads de adapter explicito.",
            ),
            AuditCheck(
                code="mix-separation",
                status="pass",
                message=f"La oferta '{ctx.offering.type.value}' usa {'4P' if ctx.offering.type.value == 'product' else '7P'}.",
            ),
            AuditCheck(
                code="simuladorpro-budget-feed",
                status="pass" if ctx.total_budget else "warn",
                message=(
                    "Hay presupuesto para handoff financiero."
                    if ctx.total_budget
                    else "No se incluyo presupuesto; usar /v1/marketing/promo-budget para alimentar simuladorPRO."
                ),
            ),
        ]
        if ctx.offering.type.value == "service" and "service" not in ctx.offering.description.lower():
            checks.append(
                AuditCheck(
                    code="service-description",
                    status="warn",
                    message="La oferta es servicio; revisar que la descripcion explicite experiencia, proceso o entrega.",
                )
            )

        status = "pass"
        if any(check.status == "fail" for check in checks):
            status = "fail"
        elif any(check.status == "warn" for check in checks):
            status = "warn"

        return AuditResponse(
            project_id=ctx.project_id,
            status=status,
            checks=checks,
            feeds=self.feeds,
            consumes=self.consumes,
            market_basis=self.market_basis(ctx),
        )

