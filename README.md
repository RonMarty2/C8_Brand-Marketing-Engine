# brand-marketing-engine

Servicio REST independiente para branding, posicionamiento comercial y plan de marketing.

No reemplaza a `market-intelligence-engine`: MIE dice que mercado existe; este servicio decide como comunicar, vender y posicionar usando esa evidencia.

## Responsabilidades

- Nombre de marca.
- Plataforma de marca.
- Propuesta de valor comercial.
- Posicionamiento y personalidad.
- Paleta y lineamientos visuales.
- Briefs de logo.
- 4P para productos.
- 7P para servicios.
- Canales, promocion, presupuesto y calendario.
- Handoff financiero del presupuesto promocional hacia `simuladorPRO`.

## Dependencias de dominio

Consume:

- `market-intelligence-engine`
- `strategy-business-engine`
- `operations-feasibility-engine`

Alimenta:

- `simuladorPRO`
- `academic-document-engine`
- `defense-qa-engine`

## Reglas implementadas

- No inventa mercado: los inputs de MIE exigen evidencia y todas las respuestas incluyen `market_basis.evidence_ids`.
- No genera imagenes directamente: `/v1/brand/logo-briefs` devuelve briefs escritos y, solo si se pide explicitamente, payloads para un adapter externo.
- Providers como Gemini Imagen o Ideogram quedan detras de `app/adapters/image_provider.py`.
- El presupuesto promocional devuelve `simuladorpro_handoff_preview`.
- `/v1/marketing/mix` distingue `product` con 4P y `service` con 7P.

## Endpoints

- `POST /v1/brand/name-options`
- `POST /v1/brand/identity-brief`
- `POST /v1/brand/logo-briefs`
- `POST /v1/marketing/mix`
- `POST /v1/marketing/channel-plan`
- `POST /v1/marketing/promo-budget`
- `POST /v1/marketing/financial-handoff`
- `POST /v1/marketing/audit`

FastAPI tambien expone:

- `GET /health`
- `GET /openapi.json`
- `GET /docs`

## Ejecutar localmente

```bash
python -m pip install -e .
uvicorn app.main:app --reload --port 8080
```

Abrir:

- <http://127.0.0.1:8080/docs>
- <http://127.0.0.1:8080/openapi.json>

## Tests

Los tests usan `unittest` para evitar una dependencia obligatoria de pytest.

```bash
python -m unittest discover -s tests
```

## Ejemplos

Producto:

```bash
curl -X POST http://127.0.0.1:8080/v1/marketing/mix \
  -H "Content-Type: application/json" \
  --data @examples/product-context.json
```

Servicio:

```bash
curl -X POST http://127.0.0.1:8080/v1/marketing/mix \
  -H "Content-Type: application/json" \
  --data @examples/service-context.json
```

Presupuesto promocional para `simuladorPRO`:

```bash
curl -X POST http://127.0.0.1:8080/v1/marketing/promo-budget \
  -H "Content-Type: application/json" \
  --data @examples/promo-budget-request.json
```

Adapter explicito de imagen, sin generar imagen directamente:

```json
{
  "adapter_request": {
    "enabled": true,
    "provider": "ideogram",
    "model": "ideogram-v3"
  }
}
```

Ese bloque se agrega al payload base y produce `adapter_payloads`; el servicio mantiene `image_generation_executed: false`.

