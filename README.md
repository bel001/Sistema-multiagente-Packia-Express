# PackIA Express 4.0 Enterprise

**Plataforma web operativa para una empresa de paquetería con automatización multiagente, control de estados, revisión humana, chatbot RAG local, trazabilidad y vistas especializadas por rol.**

PackIA Express digitaliza el ciclo completo de un envío sin convertirlo en una secuencia ficticia. El cliente registra una solicitud; almacén confirma la recepción física y valida medidas; LangGraph coordina agentes especializados; los casos críticos se detienen para revisión humana; un repartidor inicia la ruta y registra cada visita; y el administrador gobierna métricas, usuarios, automatizaciones y auditoría.

## Qué cambió en la versión 4.0

La lógica se revisó como proceso real de negocio y se corrigieron puntos que podían producir estados incoherentes:

- La automatización **no recepciona paquetes automáticamente**: la recepción física pertenece al operador.
- Los agentes solo se ejecutan después de validar peso, dimensiones y contenido.
- La notificación automática deja el paquete **Listo para despacho**, no “En ruta”.
- “En ruta” solo se activa cuando el repartidor confirma el inicio del recorrido.
- La entrega solo puede cerrarse desde “En ruta”.
- Los intentos fallidos se registran en `DeliveryAttempt` y respetan un máximo configurable.
- Un intento fallido no puede saltarse la política: debe usar el endpoint de reintento.
- Al agotar o suspender intentos, operador/admin ejecuta logística inversa y devuelve el paquete a almacén.
- La revisión humana se persiste en `HumanReview`, exige justificación y reanuda desde la etapa correcta sin repetir todo el flujo.
- Cada corrida y checkpoint operativo se persiste en `AutomationRun`.
- La asignación automática de repartidor usa menor carga activa, no “el primer usuario disponible”.
- Cliente, operador, repartidor y administrador tienen menús, colas y acciones distintas.

## Flujo de negocio implementado

```mermaid
stateDiagram-v2
    [*] --> Registrado
    Registrado --> Recibido_en_almacen: operador confirma recepción
    Registrado --> Cancelado: cliente cancela antes de recepción
    Recibido_en_almacen --> Validado: operador verifica medidas
    Validado --> Clasificado: agentes
    Clasificado --> Requiere_revision: riesgo / cumplimiento / error
    Clasificado --> Ruta_asignada: caso normal
    Requiere_revision --> Ruta_asignada: aprobación humana
    Requiere_revision --> Validado: corrección y reevaluación
    Requiere_revision --> Retenido: rechazo
    Ruta_asignada --> Asignado_a_repartidor
    Asignado_a_repartidor --> Listo_para_despacho
    Listo_para_despacho --> En_ruta: repartidor inicia recorrido
    En_ruta --> Entregado: visita exitosa
    En_ruta --> No_entregado: visita fallida
    No_entregado --> En_ruta: reintento autorizado
    No_entregado --> Devuelto_a_almacen: logística inversa
    Devuelto_a_almacen --> Recibido_en_almacen: nueva recepción
```

## Portales por rol

### Cliente

- Dashboard con paquete activo, alertas y accesos rápidos.
- Cotización de envío con peso real/volumétrico, distancia y prioridad.
- Registro de envío por pasos.
- Mis paquetes con filtros, cancelación antes de recepción y detalle.
- Timeline, progreso por etapas e intentos de entrega.
- Notificaciones, reclamos y chatbot limitado a datos propios.

### Operador de almacén

- Cola de recepción física.
- Validación de peso, dimensiones y contenido.
- Ejecución de 11 agentes únicamente para paquetes validados.
- Revisión humana con aprobar, retener o solicitar corrección.
- Incidencias y logística inversa de paquetes no entregados.
- Historial operativo y logs autorizados.

### Repartidor

- Resumen del día y paquetes asignados.
- Inicio de ruta únicamente para paquetes listos para despacho.
- Confirmación de entrega con receptor, observación y evidencia.
- Registro persistente de intentos fallidos.
- Reintento sujeto al máximo configurado.
- Historial personal de entregas.

### Administrador

- KPIs de paquetes, automatizaciones, revisiones e intentos.
- Gestión global de paquetes, usuarios y roles.
- Centro de automatización con corridas, checkpoints y logs JSON.
- Gobierno de revisiones humanas.
- Conversaciones del chatbot, auditoría, seguridad, configuración y ROI.

## Arquitectura

```mermaid
flowchart LR
  FE[Next.js 16 / React 19] -->|REST + JWT| API[FastAPI]
  API --> AUTH[RBAC y propiedad de datos]
  API --> DB[(PostgreSQL)]
  API --> GRAPH[LangGraph]
  GRAPH --> AGENTS[11 agentes operativos]
  GRAPH --> RUNS[AutomationRun / checkpoints]
  GRAPH --> HITL[HumanReview]
  API --> DEL[DeliveryAttempt]
  API --> CHAT[Chatbot RAG local]
  AGENTS --> OSRM[OSRM / Haversine]
  AGENTS --> DB
  CHAT --> DOCS[Políticas / tarifas / FAQ]
  CHAT --> DB
```

## Agentes operativos

1. Validador de datos.
2. Atención al cliente.
3. Cubicaje y peso volumétrico.
4. Clasificador.
5. Cumplimiento y restricciones.
6. Evaluador de riesgo y HITL.
7. Optimizador de rutas.
8. Asignador de repartidor por carga.
9. Preparador de despacho.
10. Notificaciones.
11. Auditor de trazabilidad.
12. Chatbot/RAG como agente conversacional complementario.

## Persistencia y human-in-the-loop

El grafo usa LangGraph para nodos y decisiones. La aplicación añade persistencia operacional en PostgreSQL:

- `AutomationRun`: corrida, `thread_id`, etapa guardada, estado y resultados.
- `HumanReview`: etapa, motivo, nivel de riesgo, decisión, revisor y nota.
- `AutomationLog`: entrada, salida, duración y resultado de cada agente.
- `PackageHistory`: eventos funcionales visibles en el timeline.
- `DeliveryAttempt`: número de visita, resultado, receptor/motivo y evidencia.

Cuando una revisión se aprueba, el sistema reanuda desde la etapa posterior correcta. Cuando solicita corrección, vuelve a validación; cuando rechaza, retiene el paquete.

## Inicio local con Docker

> Si vienes de una versión anterior, elimina el volumen porque la versión 4.0 agrega tablas y datos seed nuevos.

```bash
cp .env.example .env

# Solo si ejecutaste una entrega anterior que usaba nombres fijos de contenedor:
./scripts/cleanup_legacy_containers.sh

docker compose down -v --remove-orphans
docker compose build --no-cache
docker compose up -d
docker compose ps
python3 scripts/smoke_test.py
```

Abrir:

- Web: `http://localhost:3000`
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Readiness: `http://localhost:8000/ready`

Perfiles opcionales:

```bash
docker compose --profile tools up -d   # Adminer
docker compose --profile ai up -d      # Ollama local
```

## Cuentas operativas

Por seguridad, la pantalla de inicio de sesión no muestra ni autocompleta cuentas de prueba. Las credenciales se entregan por un canal separado al equipo evaluador y deben cambiarse antes de publicar el sistema.

## Validación ejecutada

Backend:

```bash
cd backend
python -m pip install -r requirements.txt
pytest -q
```

Resultado de esta entrega: **18 pruebas aprobadas**. Incluyen autenticación, RBAC, cotización, automatización multiagente, máquina de estados, entrega, gateway de IA, segundo proveedor y fallback final a reglas.

Frontend:

```bash
cd frontend
npm ci --legacy-peer-deps
npm run build
```

Resultado de esta entrega: **build de producción aprobado y 39 rutas generadas**.

## Chatbot con API opcional y fallback automático

La configuración por defecto no genera costo:

```env
LLM_PROVIDER=rules
```

Para usar una API externa, configura `LLM_PROVIDER=external` y un proveedor primario. El gateway admite APIs compatibles con OpenAI, Gemini, Anthropic, Ollama y APIs JSON personalizadas. También puede configurarse un proveedor secundario.

Flujo de resiliencia:

```text
Proveedor primario → reintentos → proveedor secundario → motor gratuito por reglas
```

La IA solo interpreta la intención y extrae datos. Los permisos, precios, estados, pagos y tools permanecen en el backend determinista. Consulta `docs/IA_PROVEEDORES_Y_FALLBACK.md`.

## Seguridad

- OAuth2/JWT y expiración.
- Hash bcrypt compatible.
- RBAC en backend y frontend.
- Cliente limitado a sus paquetes.
- Repartidor limitado a sus asignaciones.
- Tracking público con datos mínimos.
- Máquina de estados para impedir saltos.
- Validación Pydantic.
- Restricción de tools por sesión y rol.
- Protección básica contra prompt injection.
- Rate limit del chatbot.
- Secretos por variables de entorno.
- Auditoría en historial, corridas, revisiones, intentos y logs.

## Documentación

- [Arquitectura](docs/ARCHITECTURE.md)
- [Flujos por rol](docs/ROLE_FLOWS.md)
- [Seguridad](docs/SECURITY.md)
- [Ejecución y despliegue](docs/DEPLOYMENT.md)
- Documento Word final en `documentacion/`.


## Correcciones del build Docker

Esta entrega corrige tres causas diferentes:

1. `tsc: not found`: se instalan explícitamente las dependencias de compilación y se invocan los binarios desde `node_modules`.
2. Error de prerender `Cannot read properties of null (reading useContext)`: la etapa `builder` ejecuta `next build` con `NODE_ENV=production`. No se fuerza `development` durante una compilación de producción.
3. Conflicto `container name /packia-postgres is already in use`: se eliminaron los `container_name` fijos. Docker Compose genera nombres aislados bajo el proyecto `packia-enterprise`.

Reconstrucción limpia:

```bash
./scripts/cleanup_legacy_containers.sh   # solo para contenedores de versiones anteriores
docker compose down -v --remove-orphans
docker compose build --no-cache
docker compose up -d
docker compose ps
python3 scripts/smoke_test.py
```

Si la terminal ya está dentro de la carpeta del proyecto, no vuelvas a ejecutar `cd` con el mismo nombre.

## Mejoras 4.1 — Centro de automatización y chatbot

La versión 4.1 reemplaza el modal de JSON crudo por una vista operativa con:

- resumen de la corrida;
- secuencia visual de agentes;
- resultados humanos por etapa;
- estado de cada nodo;
- pestaña JSON técnico para auditoría;
- copia de evidencia técnica.

El chatbot ahora devuelve tarjetas estructuradas y ejecuta tools reales para rastreo, timeline, cotización y registro de reclamos. Consulta `docs/AUTOMATIZACION_Y_CHATBOT.md` para ver la ubicación exacta de cada componente.

## Costos, pagos simulados y escenarios

Esta versión incluye cotización preliminar, tarifa final después de validar el paquete, estado de pago y reanudación automática del flujo tras un pago simulado. Consulta `docs/COSTOS_PAGOS_Y_ESCENARIOS.md` para probar los escenarios por rol.

Como se agregaron columnas y la tabla `payments`, inicia esta versión con una base limpia:

```bash
docker compose down -v --remove-orphans
cp .env.example .env
docker compose up --build -d
```

---

## Despliegue gratuito con un Blueprint

Esta edición incluye:

- `render.yaml`: frontend + backend + PostgreSQL gratuito de Render en una sola operación.
- `render-neon.yaml`: frontend + backend en Render usando una base gratuita de Neon.
- `DEPLOY_GRATIS_RENDER.md`: instrucciones paso a paso.

Para una exposición próxima, usa `render.yaml`. Para conservar la base por más de 30 días, usa `render-neon.yaml`.
