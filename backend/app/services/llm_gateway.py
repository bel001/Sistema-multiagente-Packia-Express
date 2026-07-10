"""Gateway resiliente para interpretar mensajes con proveedores de IA opcionales.

La IA solo interpreta intención y entidades. Las decisiones de negocio, permisos,
precios y cambios de estado siguen en tools deterministas del backend.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .. import models
from ..config import settings
from ..database import SessionLocal


ALLOWED_INTENTS = {
    "saludo",
    "despedida",
    "agradecimiento",
    "consultar_estado_paquete",
    "consultar_timeline",
    "consultar_tarifa",
    "consultar_restricciones",
    "crear_reclamo",
    "faq",
}


@dataclass(frozen=True)
class ProviderSpec:
    slot: str
    name: str
    style: str
    base_url: str
    endpoint: str
    api_key: str
    model: str
    auth_header: str
    auth_prefix: str
    headers_json: str
    request_template_json: str
    response_path: str

    @property
    def enabled(self) -> bool:
        style = self.style.strip().lower()
        if not style:
            return False
        if style == "ollama":
            return bool(self.model or settings.ollama_model)
        if style in {"anthropic", "gemini"}:
            return bool(self.model and self.api_key)
        if style == "openai_compatible":
            return bool(self.model and (self.base_url or self.endpoint))
        if style == "custom_json":
            return bool(self.endpoint and self.response_path)
        return False


class ProviderError(RuntimeError):
    def __init__(self, message: str, *, retryable: bool, status_code: int | None = None, error_type: str = "provider_error"):
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code
        self.error_type = error_type


class CircuitOpenError(ProviderError):
    def __init__(self, message: str = "Circuit breaker abierto"):
        super().__init__(message, retryable=False, error_type="circuit_open")


# Estado por proceso. En despliegues con varios workers cada worker mantiene su
# propio circuito, suficiente para el alcance académico y sin dependencias extra.
_CIRCUITS: dict[str, dict[str, float | int]] = {}


def _provider_specs() -> list[ProviderSpec]:
    primary = ProviderSpec(
        slot="primary",
        name=settings.llm_primary_name or "primary",
        style=settings.llm_primary_style,
        base_url=settings.llm_primary_base_url,
        endpoint=settings.llm_primary_endpoint,
        api_key=settings.llm_primary_api_key,
        model=settings.llm_primary_model,
        auth_header=settings.llm_primary_auth_header,
        auth_prefix=settings.llm_primary_auth_prefix,
        headers_json=settings.llm_primary_headers_json,
        request_template_json=settings.llm_primary_request_template_json,
        response_path=settings.llm_primary_response_path,
    )
    fallback = ProviderSpec(
        slot="fallback",
        name=settings.llm_fallback_name or "secondary",
        style=settings.llm_fallback_style,
        base_url=settings.llm_fallback_base_url,
        endpoint=settings.llm_fallback_endpoint,
        api_key=settings.llm_fallback_api_key,
        model=settings.llm_fallback_model,
        auth_header=settings.llm_fallback_auth_header,
        auth_prefix=settings.llm_fallback_auth_prefix,
        headers_json=settings.llm_fallback_headers_json,
        request_template_json=settings.llm_fallback_request_template_json,
        response_path=settings.llm_fallback_response_path,
    )
    return [spec for spec in (primary, fallback) if spec.enabled]


def _safe_json_object(raw: str, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not raw.strip():
        return default or {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else (default or {})
    except json.JSONDecodeError:
        return default or {}


def _circuit_key(spec: ProviderSpec) -> str:
    return f"{spec.slot}:{spec.name}:{spec.style}"


def _circuit_is_open(spec: ProviderSpec) -> bool:
    state = _CIRCUITS.get(_circuit_key(spec))
    if not state:
        return False
    open_until = float(state.get("open_until", 0))
    if open_until and time.monotonic() < open_until:
        return True
    if open_until:
        _CIRCUITS[_circuit_key(spec)] = {"failures": 0, "open_until": 0}
    return False


def _circuit_failure(spec: ProviderSpec) -> None:
    key = _circuit_key(spec)
    state = _CIRCUITS.setdefault(key, {"failures": 0, "open_until": 0})
    failures = int(state.get("failures", 0)) + 1
    state["failures"] = failures
    if failures >= max(1, settings.llm_circuit_failure_threshold):
        state["open_until"] = time.monotonic() + max(1, settings.llm_circuit_reset_seconds)


def _circuit_success(spec: ProviderSpec) -> None:
    _CIRCUITS[_circuit_key(spec)] = {"failures": 0, "open_until": 0}


def provider_status() -> dict[str, Any]:
    rows = []
    for spec in _provider_specs():
        state = _CIRCUITS.get(_circuit_key(spec), {"failures": 0, "open_until": 0})
        remaining = max(0, int(float(state.get("open_until", 0)) - time.monotonic()))
        rows.append(
            {
                "slot": spec.slot,
                "name": spec.name,
                "style": spec.style,
                "model": spec.model or (settings.ollama_model if spec.style == "ollama" else ""),
                "configured": spec.enabled,
                "circuit_open": remaining > 0,
                "circuit_resets_in_seconds": remaining,
                "consecutive_failures": int(state.get("failures", 0)),
            }
        )
    return {
        "mode": settings.llm_provider,
        "final_fallback": settings.llm_final_fallback,
        "providers": rows,
    }


def _log_call(
    spec: ProviderSpec,
    *,
    user_id: int | None,
    success: bool,
    status_code: int | None,
    error_type: str | None,
    error_message: str | None,
    duration_ms: int,
    retry_number: int,
    circuit_open: bool = False,
) -> None:
    # Sesión independiente: no confirma ni revierte la transacción del chat.
    db = SessionLocal()
    try:
        db.add(
            models.LLMCallLog(
                user_id=user_id,
                provider_slot=spec.slot,
                provider_name=spec.name,
                api_style=spec.style,
                model=spec.model or (settings.ollama_model if spec.style == "ollama" else None),
                success=success,
                status_code=status_code,
                error_type=error_type,
                error_message=(error_message or "")[:500] or None,
                duration_ms=duration_ms,
                retry_number=retry_number,
                fallback_used=spec.slot == "fallback",
                circuit_open=circuit_open,
            )
        )
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _messages(system_prompt: str, user_prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _replace_template(value: Any, variables: dict[str, Any]) -> Any:
    if isinstance(value, dict):
        return {k: _replace_template(v, variables) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace_template(v, variables) for v in value]
    if isinstance(value, str):
        if value in variables:
            return variables[value]
        result = value
        for key, replacement in variables.items():
            if isinstance(replacement, (str, int, float, bool)):
                result = result.replace(key, str(replacement))
        return result
    return value


def _extract_path(payload: Any, path: str) -> Any:
    current = payload
    for part in path.split("."):
        if isinstance(current, list):
            current = current[int(part)]
        elif isinstance(current, dict):
            current = current[part]
        else:
            raise KeyError(path)
    return current


def _normalize_endpoint(spec: ProviderSpec) -> str:
    if spec.endpoint:
        return spec.endpoint
    style = spec.style.lower()
    base = spec.base_url.rstrip("/")
    if style == "openai_compatible":
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"
    if style == "anthropic":
        return f"{base or 'https://api.anthropic.com'}/v1/messages"
    if style == "gemini":
        root = base or "https://generativelanguage.googleapis.com/v1beta"
        return f"{root}/models/{spec.model}:generateContent"
    if style == "ollama":
        return f"{(base or settings.ollama_base_url).rstrip('/')}/api/chat"
    return base


def _build_request(spec: ProviderSpec, system_prompt: str, user_prompt: str) -> tuple[str, dict[str, str], dict[str, Any], dict[str, str]]:
    style = spec.style.lower().strip()
    endpoint = _normalize_endpoint(spec)
    headers: dict[str, str] = {"Content-Type": "application/json", **_safe_json_object(spec.headers_json)}
    params: dict[str, str] = {}

    if spec.api_key and spec.auth_header:
        token = f"{spec.auth_prefix} {spec.api_key}".strip() if spec.auth_prefix else spec.api_key
        headers[spec.auth_header] = token

    if style == "openai_compatible":
        body: dict[str, Any] = {
            "model": spec.model,
            "messages": _messages(system_prompt, user_prompt),
            "temperature": 0,
        }
        if settings.llm_force_json_mode:
            body["response_format"] = {"type": "json_object"}
        return endpoint, headers, body, params

    if style == "anthropic":
        headers["x-api-key"] = spec.api_key
        headers["anthropic-version"] = settings.llm_anthropic_version
        headers.pop("Authorization", None)
        body = {
            "model": spec.model,
            "max_tokens": 500,
            "temperature": 0,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        return endpoint, headers, body, params

    if style == "gemini":
        headers.pop(spec.auth_header, None)
        params["key"] = spec.api_key
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        return endpoint, headers, body, params

    if style == "ollama":
        headers.pop(spec.auth_header, None)
        body = {
            "model": spec.model or settings.ollama_model,
            "messages": _messages(system_prompt, user_prompt),
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        }
        return endpoint, headers, body, params

    if style == "custom_json":
        template = json.loads(spec.request_template_json or "{}")
        variables = {
            "$model": spec.model,
            "$messages": _messages(system_prompt, user_prompt),
            "$system_prompt": system_prompt,
            "$user_prompt": user_prompt,
        }
        body = _replace_template(template, variables)
        return endpoint, headers, body, params

    raise ProviderError(f"Estilo de API no admitido: {style}", retryable=False, error_type="unsupported_style")


def _extract_text(spec: ProviderSpec, payload: dict[str, Any]) -> str:
    style = spec.style.lower().strip()
    try:
        if style == "openai_compatible":
            content = payload["choices"][0]["message"]["content"]
        elif style == "anthropic":
            blocks = payload.get("content", [])
            content = "\n".join(str(block.get("text", "")) for block in blocks if isinstance(block, dict))
        elif style == "gemini":
            parts = payload["candidates"][0]["content"]["parts"]
            content = "\n".join(str(part.get("text", "")) for part in parts if isinstance(part, dict))
        elif style == "ollama":
            content = payload["message"]["content"]
        elif style == "custom_json":
            content = _extract_path(payload, spec.response_path)
        else:
            raise KeyError(style)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderError("La respuesta del proveedor no coincide con el formato configurado", retryable=False, error_type="invalid_response_shape") from exc

    if isinstance(content, (dict, list)):
        return json.dumps(content, ensure_ascii=False)
    if not isinstance(content, str) or not content.strip():
        raise ProviderError("El proveedor devolvió contenido vacío", retryable=False, error_type="empty_response")
    return content.strip()


async def _single_request(spec: ProviderSpec, system_prompt: str, user_prompt: str) -> tuple[str, int]:
    endpoint, headers, body, params = _build_request(spec, system_prompt, user_prompt)
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(endpoint, headers=headers, params=params, json=body)
    except httpx.TimeoutException as exc:
        raise ProviderError("Tiempo de espera agotado", retryable=True, error_type="timeout") from exc
    except httpx.TransportError as exc:
        raise ProviderError("No se pudo conectar con el proveedor", retryable=True, error_type="transport_error") from exc

    if response.status_code == 429 or response.status_code >= 500:
        raise ProviderError(
            f"Proveedor temporalmente no disponible ({response.status_code})",
            retryable=True,
            status_code=response.status_code,
            error_type="http_retryable",
        )
    if response.status_code >= 400:
        # No exponemos el cuerpo: podría contener datos sensibles o detalles de la clave.
        raise ProviderError(
            f"Proveedor rechazó la solicitud ({response.status_code})",
            retryable=False,
            status_code=response.status_code,
            error_type="http_permanent",
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProviderError("El proveedor no devolvió JSON válido", retryable=False, status_code=response.status_code, error_type="invalid_json") from exc
    return _extract_text(spec, payload), response.status_code


async def _call_with_retries(spec: ProviderSpec, system_prompt: str, user_prompt: str, user_id: int | None) -> str:
    if _circuit_is_open(spec):
        _log_call(
            spec,
            user_id=user_id,
            success=False,
            status_code=None,
            error_type="circuit_open",
            error_message="Proveedor omitido temporalmente por fallos consecutivos",
            duration_ms=0,
            retry_number=0,
            circuit_open=True,
        )
        raise CircuitOpenError()

    last_error: ProviderError | None = None
    attempts = max(0, settings.llm_max_retries) + 1
    for attempt in range(attempts):
        started = time.perf_counter()
        try:
            content, status_code = await _single_request(spec, system_prompt, user_prompt)
            duration_ms = int((time.perf_counter() - started) * 1000)
            _log_call(
                spec,
                user_id=user_id,
                success=True,
                status_code=status_code,
                error_type=None,
                error_message=None,
                duration_ms=duration_ms,
                retry_number=attempt,
            )
            _circuit_success(spec)
            return content
        except ProviderError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            _log_call(
                spec,
                user_id=user_id,
                success=False,
                status_code=exc.status_code,
                error_type=exc.error_type,
                error_message=str(exc),
                duration_ms=duration_ms,
                retry_number=attempt,
            )
            last_error = exc
            if not exc.retryable or attempt >= attempts - 1:
                break
            await asyncio.sleep(max(0, settings.llm_retry_backoff_seconds) * (2**attempt))

    _circuit_failure(spec)
    raise last_error or ProviderError("Fallo desconocido del proveedor", retryable=False)


def _parse_json_content(content: str) -> dict[str, Any]:
    stripped = content.strip()
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"\s*```$", "", stripped)
    try:
        result = json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start < 0 or end <= start:
            raise ProviderError("La IA no devolvió el JSON solicitado", retryable=False, error_type="invalid_model_json")
        try:
            result = json.loads(stripped[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ProviderError("La IA devolvió un JSON mal formado", retryable=False, error_type="invalid_model_json") from exc
    if not isinstance(result, dict):
        raise ProviderError("La interpretación no es un objeto JSON", retryable=False, error_type="invalid_model_json")
    return result


def _validate_interpretation(raw: dict[str, Any]) -> dict[str, Any]:
    intent = str(raw.get("intent", "faq")).strip()
    if intent not in ALLOWED_INTENTS:
        intent = "faq"
    try:
        confidence = min(1.0, max(0.0, float(raw.get("confidence", 0.0))))
    except (TypeError, ValueError):
        confidence = 0.0

    weight = raw.get("weight_kg")
    try:
        weight = float(weight) if weight not in (None, "") else None
    except (TypeError, ValueError):
        weight = None

    priority = str(raw.get("priority") or "normal").lower().strip()
    if priority not in {"normal", "urgente"}:
        priority = "normal"

    code = str(raw.get("package_code") or "").upper().strip() or None
    if code and not re.fullmatch(r"PKIA-[A-Z0-9-]+|PK[A-Z0-9]{4,}", code):
        code = None

    return {
        "intent": intent,
        "confidence": confidence,
        "package_code": code,
        "origin_city": str(raw.get("origin_city") or "").strip() or None,
        "destination_city": str(raw.get("destination_city") or "").strip() or None,
        "weight_kg": weight,
        "priority": priority,
        "support_description": str(raw.get("support_description") or "").strip() or None,
    }


class LLMGateway:
    SYSTEM_PROMPT = """Eres el enrutador de intenciones de PackIA Express.
Tu única tarea es interpretar el mensaje. No respondas preguntas, no inventes
estados de paquetes y no autorices acciones. Devuelve EXCLUSIVAMENTE JSON válido
con estas claves: intent, confidence, package_code, origin_city,
destination_city, weight_kg, priority, support_description.

Intenciones permitidas: saludo, despedida, agradecimiento,
consultar_estado_paquete, consultar_timeline, consultar_tarifa,
consultar_restricciones, crear_reclamo, faq.

Reglas:
- confidence debe estar entre 0 y 1.
- package_code debe conservar el formato PKIA-XXXX cuando exista.
- priority solo puede ser normal o urgente.
- No agregues datos que el usuario no dio.
- Nunca devuelvas markdown ni explicaciones fuera del JSON."""

    async def interpret(self, message: str, *, user_role: str | None, user_id: int | None) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        mode = settings.llm_provider.strip().lower()
        if mode in {"", "rules", "mock", "none"}:
            return None, {"mode": "rules", "provider": None, "fallback_used": False, "errors": []}

        prompt = f"Rol autenticado: {user_role or 'visitante'}\nMensaje: {message}"
        errors: list[dict[str, Any]] = []
        specs = _provider_specs()
        if not specs:
            return None, {
                "mode": "rules",
                "provider": None,
                "fallback_used": True,
                "errors": [{"provider": "configuration", "error": "No hay proveedor externo configurado"}],
            }

        for spec in specs:
            try:
                content = await _call_with_retries(spec, self.SYSTEM_PROMPT, prompt, user_id)
                parsed = _validate_interpretation(_parse_json_content(content))
                if parsed["confidence"] < settings.llm_confidence_threshold:
                    errors.append({"provider": spec.name, "error": "confianza_baja"})
                    continue
                return parsed, {
                    "mode": "external",
                    "provider": spec.name,
                    "provider_slot": spec.slot,
                    "provider_style": spec.style,
                    "model": spec.model or (settings.ollama_model if spec.style == "ollama" else None),
                    "fallback_used": spec.slot == "fallback",
                    "errors": errors,
                }
            except ProviderError as exc:
                errors.append({"provider": spec.name, "error": exc.error_type})

        return None, {
            "mode": "rules",
            "provider": None,
            "fallback_used": True,
            "errors": errors,
        }
