import json

import pytest

from app.config import settings
from app.services import llm_gateway as gateway


@pytest.mark.asyncio
async def test_rules_mode_does_not_call_external_provider(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "rules")
    result, meta = await gateway.LLMGateway().interpret(
        "¿Dónde está PKIA-1002?", user_role="cliente", user_id=1
    )
    assert result is None
    assert meta["mode"] == "rules"
    assert meta["fallback_used"] is False


@pytest.mark.asyncio
async def test_secondary_provider_is_used_when_primary_fails(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "external")
    monkeypatch.setattr(settings, "llm_primary_name", "principal")
    monkeypatch.setattr(settings, "llm_primary_style", "openai_compatible")
    monkeypatch.setattr(settings, "llm_primary_base_url", "https://primary.invalid/v1")
    monkeypatch.setattr(settings, "llm_primary_model", "model-a")
    monkeypatch.setattr(settings, "llm_fallback_name", "respaldo")
    monkeypatch.setattr(settings, "llm_fallback_style", "openai_compatible")
    monkeypatch.setattr(settings, "llm_fallback_base_url", "https://fallback.invalid/v1")
    monkeypatch.setattr(settings, "llm_fallback_model", "model-b")
    monkeypatch.setattr(settings, "llm_max_retries", 0)
    gateway._CIRCUITS.clear()
    monkeypatch.setattr(gateway, "_log_call", lambda *args, **kwargs: None)

    async def fake_call(spec, system_prompt, user_prompt):
        if spec.slot == "primary":
            raise gateway.ProviderError("caído", retryable=False, error_type="test_failure")
        return json.dumps(
            {
                "intent": "consultar_estado_paquete",
                "confidence": 0.97,
                "package_code": "PKIA-1002",
                "origin_city": None,
                "destination_city": None,
                "weight_kg": None,
                "priority": "normal",
                "support_description": None,
            }
        ), 200

    monkeypatch.setattr(gateway, "_single_request", fake_call)
    result, meta = await gateway.LLMGateway().interpret(
        "Revisa mi envío PKIA-1002", user_role="cliente", user_id=1
    )
    assert result["intent"] == "consultar_estado_paquete"
    assert result["package_code"] == "PKIA-1002"
    assert meta["provider"] == "respaldo"
    assert meta["fallback_used"] is True


@pytest.mark.asyncio
async def test_all_external_providers_fail_and_rules_remains_available(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "external")
    monkeypatch.setattr(settings, "llm_primary_style", "openai_compatible")
    monkeypatch.setattr(settings, "llm_primary_base_url", "https://primary.invalid/v1")
    monkeypatch.setattr(settings, "llm_primary_model", "model-a")
    monkeypatch.setattr(settings, "llm_fallback_style", "")
    monkeypatch.setattr(settings, "llm_max_retries", 0)
    gateway._CIRCUITS.clear()
    monkeypatch.setattr(gateway, "_log_call", lambda *args, **kwargs: None)

    async def always_fail(spec, system_prompt, user_prompt):
        raise gateway.ProviderError("sin servicio", retryable=False, error_type="test_failure")

    monkeypatch.setattr(gateway, "_single_request", always_fail)
    result, meta = await gateway.LLMGateway().interpret(
        "Cotiza Lima a Trujillo, 2 kg", user_role=None, user_id=None
    )
    assert result is None
    assert meta["mode"] == "rules"
    assert meta["fallback_used"] is True


def test_custom_json_adapter_supports_template_and_response_path():
    spec = gateway.ProviderSpec(
        slot="primary",
        name="custom",
        style="custom_json",
        base_url="",
        endpoint="https://provider.invalid/generate",
        api_key="secret",
        model="custom-model",
        auth_header="X-API-Key",
        auth_prefix="",
        headers_json='{"X-Client":"PackIA"}',
        request_template_json='{"model":"$model","conversation":"$messages","instruction":"$system_prompt"}',
        response_path="result.text",
    )
    endpoint, headers, body, params = gateway._build_request(spec, "system", "user")
    assert endpoint.endswith("/generate")
    assert headers["X-API-Key"] == "secret"
    assert headers["X-Client"] == "PackIA"
    assert body["model"] == "custom-model"
    assert body["conversation"][1]["content"] == "user"
    assert gateway._extract_text(spec, {"result": {"text": "ok"}}) == "ok"
