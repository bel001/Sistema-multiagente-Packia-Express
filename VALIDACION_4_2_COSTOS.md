# Validación PackIA Express 4.2 — costos y escenarios

## Implementado

- Cotización preliminar al crear el envío.
- Tarifa final tras validación física.
- Agente de Tarificación dentro de LangGraph.
- Estado de negocio `Pendiente de pago`.
- Pago académico simulado sin dinero real.
- Reanudación automática del flujo tras el pago.
- Costos visibles para cliente y administrador.
- Tarifario configurable por administrador.
- Chatbot consulta cotización, costo de paquete y estado de pago.
- Datos precargados para todos los estados y roles.

## Verificación ejecutada

- Backend: 14 pruebas aprobadas.
- Python: compilación completa sin errores.
- Frontend: TypeScript aprobado.
- Frontend: build Next.js aprobado con 39 rutas.

## Nota de base de datos

Esta versión agrega columnas a `packages` y la tabla `payments`. En local debe iniciarse eliminando el volumen anterior:

```bash
docker compose down -v --remove-orphans
cp .env.example .env
docker compose up --build -d
```
