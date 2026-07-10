# Automatización y chatbot — PackIA Express 4.1

## Dónde está implementada la automatización

La automatización de negocio no está en la interfaz. La interfaz únicamente inicia el flujo y presenta su evidencia. La lógica se encuentra en el backend:

- `backend/app/automation/orchestrator.py`: define el grafo LangGraph, los nodos, el orden, las decisiones condicionales y la pausa por revisión humana.
- `backend/app/automation/agents.py`: contiene los once agentes especializados y sus reglas de negocio.
- `backend/app/routers/automation.py`: expone los endpoints para iniciar corridas, consultar logs, revisar casos HITL y reanudar procesos.
- `backend/app/workflow.py`: controla la máquina de estados para evitar saltos inválidos.
- `backend/app/models.py`: persiste corridas, logs, revisiones humanas, historial y estado del paquete.
- `frontend/app/admin/automatizacion/page.tsx`: tablero administrativo de corridas y logs.
- `frontend/components/AutomationDetail.tsx`: vista ejecutiva y vista JSON de cada corrida.

## Por qué se implementó así

La separación evita que una pantalla o un botón contenga reglas críticas. Cada agente tiene una responsabilidad única, el orquestador decide el siguiente nodo y PostgreSQL conserva la evidencia. Esto permite auditar, reanudar y corregir una corrida sin ocultar decisiones dentro del frontend.

## Flujo de agentes

1. **Validador de datos:** verifica campos, ciudades, peso y dimensiones.
2. **Atención al cliente:** registra la confirmación de procesamiento.
3. **Cubicaje y peso volumétrico:** calcula volumen y peso facturable.
4. **Clasificador:** asigna tamaño y canal de despacho.
5. **Cumplimiento:** evalúa artículos restringidos.
6. **Evaluador de riesgo:** determina si se necesita revisión humana.
7. **Optimizador de rutas:** utiliza OSRM y fallback Haversine.
8. **Asignador de repartidor:** selecciona al conductor con menor carga activa.
9. **Preparador de despacho:** valida que el paquete pueda salir.
10. **Notificaciones:** crea la comunicación al cliente.
11. **Auditor de trazabilidad:** comprueba historial, logs y estado final.

## Dónde está implementado el chatbot

- `backend/app/services/chatbot.py`: detección de intención, tools, búsqueda documental, cotización, tracking, timeline y creación real de reclamos.
- `backend/app/routers/chat.py`: endpoints público y autenticado, persistencia de conversación y control de acceso.
- `backend/app/security.py`: rate limiting y bloqueo de prompt injection.
- `backend/app/docs/*.md`: base documental local para RAG determinístico sin API pagada.
- `frontend/components/Chatbot.tsx`: interfaz conversacional, tarjetas de paquete, cotización, timeline, reclamo y estado de conexión.
- `frontend/app/cliente/chatbot/page.tsx`: vista completa del asistente para el cliente.
- `frontend/app/admin/chatbot/page.tsx`: supervisión administrativa de conversaciones, intenciones y tools.

## Capacidades verificadas del chatbot

- Rastreo autorizado de paquetes.
- Vista estructurada del estado.
- Timeline del envío.
- Cotización conversacional por origen, destino y peso.
- Consulta de restricciones y documentos internos.
- Registro real de tickets de soporte.
- Protección de información privada en el chat público.
- Bloqueo de solicitudes de prompt injection.
