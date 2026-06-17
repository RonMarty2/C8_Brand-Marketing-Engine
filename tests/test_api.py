from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def load_example(name: str) -> dict:
    with (ROOT / "examples" / name).open(encoding="utf-8") as handle:
        return json.load(handle)


class BrandMarketingEngineTests(unittest.TestCase):
    def test_health(self) -> None:
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["service"], "brand-marketing-engine")

    def test_openapi_contains_required_endpoints(self) -> None:
        response = client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        for path in [
            "/v1/brand/name-options",
            "/v1/brand/identity-brief",
            "/v1/brand/logo-briefs",
            "/v1/marketing/mix",
            "/v1/marketing/channel-plan",
            "/v1/marketing/promo-budget",
            "/v1/marketing/financial-handoff",
            "/v1/marketing/audit",
        ]:
            self.assertIn(path, paths)

    def test_product_mix_uses_4p(self) -> None:
        payload = load_example("product-context.json")
        response = client.post("/v1/marketing/mix", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["offering_type"], "product")
        self.assertEqual(body["mix_model"], "4P")
        self.assertEqual([item["p"] for item in body["mix"]], ["Product", "Price", "Place", "Promotion"])

    def test_service_mix_uses_7p(self) -> None:
        payload = load_example("service-context.json")
        response = client.post("/v1/marketing/mix", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["offering_type"], "service")
        self.assertEqual(body["mix_model"], "7P")
        self.assertIn("People", [item["p"] for item in body["mix"]])
        self.assertIn("Process", [item["p"] for item in body["mix"]])
        self.assertIn("Physical Evidence", [item["p"] for item in body["mix"]])

    def test_logo_briefs_do_not_generate_images_without_adapter(self) -> None:
        payload = load_example("product-context.json")
        response = client.post("/v1/brand/logo-briefs", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["image_generation_executed"])
        self.assertFalse(body["adapter_enabled"])
        self.assertEqual(body["adapter_payloads"], [])

    def test_logo_briefs_create_adapter_payload_when_explicit(self) -> None:
        payload = load_example("product-context.json")
        payload["adapter_request"] = {"enabled": True, "provider": "ideogram", "model": "ideogram-v3"}
        response = client.post("/v1/brand/logo-briefs", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["image_generation_executed"])
        self.assertTrue(body["adapter_enabled"])
        self.assertEqual(body["adapter_payloads"][0]["provider"], "ideogram")

    def test_promo_budget_feeds_simuladorpro(self) -> None:
        payload = load_example("promo-budget-request.json")
        response = client.post("/v1/marketing/promo-budget", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["simuladorpro_handoff_preview"]["destination_engine"], "simuladorPRO")
        self.assertEqual(body["total_budget"], "12000.00")
        self.assertGreater(len(body["simuladorpro_handoff_preview"]["budget_lines"]), 0)

    def test_financial_handoff_targets_simuladorpro(self) -> None:
        payload = load_example("promo-budget-request.json")
        response = client.post("/v1/marketing/financial-handoff", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["destination_engine"], "simuladorPRO")
        self.assertEqual(body["payload_type"], "marketing_budget")
        self.assertTrue(all(line["destination_engine"] == "simuladorPRO" for line in body["lines"]))

    def test_missing_mie_evidence_is_rejected(self) -> None:
        payload = copy.deepcopy(load_example("product-context.json"))
        payload["mie"]["target_segments"][0]["evidence_ids"] = ["MIE-EV-DOES-NOT-EXIST"]
        response = client.post("/v1/brand/name-options", json=payload)
        self.assertEqual(response.status_code, 422)

    def test_audit_warns_without_budget(self) -> None:
        payload = load_example("product-context.json")
        response = client.post("/v1/marketing/audit", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "warn")
        self.assertIn("simuladorPRO", body["feeds"])


if __name__ == "__main__":
    unittest.main()

