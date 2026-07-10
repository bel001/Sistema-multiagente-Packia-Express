# Arquitectura de PackIA Express 4.0

## Vista general

```mermaid
flowchart LR
    U[Visitante / Cliente / Operador / Repartidor / Admin] --> FE[Next.js 16 + React 19]
    FE -->|REST + JWT| API[FastAPI]
    API --> AUTH[Autenticación, RBAC y propiedad]
    API --> LG[Orquestador LangGraph]
    API --> CHAT[Chatbot RAG local]
    API --> DB[(PostgreSQL)]
    LG --> A[11 agentes operativos]
    LG --> RUN[AutomationRun]
    LG --> HR[HumanReview]
    API --> DA[DeliveryAttempt]
    A --> OSRM[OSRM]
    A --> HAV[Haversine fallback]
    A --> DB
    CHAT --> DOCS[Políticas / tarifas / FAQ]
    CHAT --> DB
```

## Decisiones principales

- **Separación de responsabilidades:** la recepción física pertenece a almacén; la salida a ruta pertenece al repartidor; la automatización no suplanta acciones físicas.
- **Máquina de estados central:** todos los endpoints críticos validan la transición antes de modificar un paquete.
- **Frontend por rol:** cada perfil tiene navegación, métricas y colas de trabajo distintas.
- **LangGraph:** coordina 11 nodos operativos y rutas condicionales.
- **Checkpoint operacional:** cada nodo actualiza `AutomationRun` y confirma el estado en PostgreSQL.
- **Human-in-the-loop:** `HumanReview` conserva motivo, etapa, riesgo, revisor, nota y resultado.
- **Reanudación parcial:** la aprobación continúa desde riesgo, ruta, asignación o despacho según el punto de pausa.
- **Trazabilidad múltiple:** `PackageHistory`, `AutomationLog`, `AutomationRun` y `DeliveryAttempt` separan eventos de negocio, evidencia técnica, corridas e intentos.
- **Rutas resilientes:** OSRM es fuente primaria y Haversine el fallback.

## Grafo multiagente

```mermaid
flowchart TD
    S([START]) --> V[Validador]
    V -->|Error| H[HumanReview]
    V -->|Correcto| AT[Atención]
    AT --> CUB[Cubicaje]
    CUB --> CL[Clasificador]
    CL --> CO[Cumplimiento]
    CO --> RI[Riesgo]
    RI -->|Alto| H
    RI -->|Normal / aprobado| RT[Rutas]
    RT --> AS[Asignación por carga]
    AS -->|Sin capacidad| H
    AS --> DP[Preparación despacho]
    DP -->|Bloqueo| H
    DP --> N[Notificación]
    N --> AU[Auditoría]
    AU --> E([Listo para despacho])
    H -->|Corregir| V
    H -->|Aprobar| RES[Reanudar desde etapa posterior]
    H -->|Rechazar| RET[Retenido]
```

## Máquina de estados

- `Registrado → Recibido en almacén`: operador.
- `Recibido en almacén → Validado`: operador.
- `Validado → Clasificado → Ruta asignada → Asignado a repartidor → Listo para despacho`: agentes.
- `Listo para despacho → En ruta`: repartidor.
- `En ruta → Entregado / No entregado`: repartidor.
- `No entregado → En ruta`: endpoint de reintento con límite.
- `No entregado → Devuelto a almacén`: operador/admin.
- `Requiere revisión → Retenido / corrección / reanudación`: operador/admin.

## Persistencia

- `Package`: estado actual y datos consolidados.
- `PackageHistory`: timeline funcional.
- `AutomationRun`: corrida y checkpoint de etapa.
- `HumanReview`: pausa y decisión humana.
- `AutomationLog`: entrada/salida por agente.
- `DeliveryAttempt`: visitas de entrega.
