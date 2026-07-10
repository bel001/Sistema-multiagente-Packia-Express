# Validación 4.3 — IA externa resiliente

## Cambios verificados

- Inicio de sesión sin cuentas operativas visibles ni campos prellenados.
- Motor gratuito `rules` conservado como modo por defecto.
- Gateway para API externa con proveedor primario y secundario.
- Adaptadores: OpenAI-compatible, Anthropic, Gemini, Ollama y JSON personalizado.
- Timeout, reintentos con backoff, circuit breaker y fallback final a reglas.
- La IA interpreta intención; las tools y permisos permanecen deterministas.
- Registro de metadatos en `llm_call_logs` sin guardar prompts ni claves.
- Panel administrativo de seguridad con estado de proveedores y fallos.

## Pruebas

- Backend: 18 pruebas aprobadas.
- TypeScript: aprobado.
- Next.js: build de producción aprobado, 39 rutas.
- Pruebas nuevas: modo rules, fallback al segundo proveedor, caída total con retorno a rules y adaptador JSON personalizado.

## Consideración sobre “cualquier API”

El adaptador `custom_json` permite integrar APIs HTTP POST con entrada y salida JSON configurables. APIs con autenticación o protocolos especiales requieren un adaptador específico, porque no existe un contrato universal entre todos los proveedores.
