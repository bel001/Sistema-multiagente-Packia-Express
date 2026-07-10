# IA externa, proveedores y fallback del chatbot

## Objetivo

PackIA puede usar una API de IA para comprender mensajes escritos de forma natural, pero la operación de paquetería no depende de ella. La IA interpreta intención y entidades; las tools internas consultan PostgreSQL y aplican permisos, tarifas, estados y reglas del negocio.

## Modos

### `LLM_PROVIDER=rules`

Modo gratuito por defecto. Usa reglas, expresiones regulares, documentos Markdown y tools internas. No requiere clave ni genera consumo de tokens.

### `LLM_PROVIDER=external`

Activa la cadena:

1. proveedor primario;
2. reintentos con backoff ante timeout, 429 o errores 5xx;
3. proveedor secundario opcional;
4. fallback final a `rules`.

## Estilos admitidos

- `openai_compatible`: proveedores que implementan `/v1/chat/completions`.
- `anthropic`: API Messages.
- `gemini`: API `generateContent`.
- `ollama`: API local `/api/chat`.
- `custom_json`: API HTTP POST JSON configurable mediante plantilla y ruta de respuesta.

No existe una forma universal de integrar literalmente cualquier API sin conocer su contrato. `custom_json` cubre APIs JSON simples con autenticación por cabecera. Proveedores con firma criptográfica, OAuth especial, streaming obligatorio o protocolos no JSON requieren crear un adaptador adicional en `backend/app/services/llm_gateway.py`.

## Configuración primaria y secundaria

Los dos proveedores se configuran en `.env`. Nunca coloques claves en Next.js, `NEXT_PUBLIC_*`, GitHub o archivos versionados.

Ejemplo compatible con OpenAI:

```env
LLM_PROVIDER=external
LLM_PRIMARY_NAME=principal
LLM_PRIMARY_STYLE=openai_compatible
LLM_PRIMARY_BASE_URL=https://api.proveedor.com/v1
LLM_PRIMARY_API_KEY=clave
LLM_PRIMARY_MODEL=modelo

LLM_FALLBACK_NAME=secundario
LLM_FALLBACK_STYLE=openai_compatible
LLM_FALLBACK_BASE_URL=https://api.otro-proveedor.com/v1
LLM_FALLBACK_API_KEY=otra_clave
LLM_FALLBACK_MODEL=otro-modelo
```

## API JSON personalizada

Tokens especiales:

- `$model`
- `$messages`
- `$system_prompt`
- `$user_prompt`

Ejemplo:

```env
LLM_PRIMARY_STYLE=custom_json
LLM_PRIMARY_ENDPOINT=https://api.proveedor.com/generate
LLM_PRIMARY_API_KEY=clave
LLM_PRIMARY_AUTH_HEADER=Authorization
LLM_PRIMARY_AUTH_PREFIX=Bearer
LLM_PRIMARY_HEADERS_JSON={"X-Client":"PackIA"}
LLM_PRIMARY_REQUEST_TEMPLATE_JSON={"model":"$model","messages":"$messages"}
LLM_PRIMARY_RESPONSE_PATH=choices.0.message.content
```

La ruta de respuesta admite objetos y listas por puntos, por ejemplo `data.results.0.text`.

## Resiliencia

- Timeout configurable.
- Reintentos solo para errores temporales.
- Backoff exponencial.
- Fallback a segundo proveedor.
- Circuit breaker después de fallos consecutivos.
- Recuperación automática del circuito después del tiempo configurado.
- Fallback final a reglas.
- Registro en `llm_call_logs` sin almacenar prompts ni claves.

## Seguridad

El guard de prompt injection se ejecuta antes de enviar el mensaje a la API. La IA nunca recibe acceso directo a la base de datos y no puede decidir permisos. La selección de tools se hace en el backend después de validar usuario, rol y propiedad del paquete.

## Dónde está implementado

- Gateway: `backend/app/services/llm_gateway.py`
- Motor y tools del chat: `backend/app/services/chatbot.py`
- Endpoints: `backend/app/routers/chat.py`
- Logs y estado para admin: `backend/app/routers/admin.py`
- Configuración: `backend/app/config.py` y `.env.example`
- Vista administrativa: `frontend/app/admin/seguridad/page.tsx`
