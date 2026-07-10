# Costos, pagos y escenarios precargados

## Lógica de costos

El cliente ve una **cotización preliminar** al registrar el envío. Esta cotización usa los datos declarados: origen, destino, peso, dimensiones, prioridad y tipo de contenido.

Cuando el operador recibe y mide físicamente el paquete, el sistema recalcula la **tarifa final**. La fórmula configurable es:

`cargo base + peso facturable + distancia + manejo especial + recargo urgente`

El peso facturable es el mayor valor entre el peso físico y el peso volumétrico.

El proyecto usa pagos simulados (`tarjeta_prueba`, `yape_simulado` o `efectivo_agencia`). No procesa dinero real ni guarda datos bancarios.

## Flujo con pago

1. Cliente registra solicitud y ve cotización preliminar.
2. Operador recibe y valida mediciones.
3. Automatización calcula ruta y tarifa final.
4. Si el pago está pendiente, la corrida queda en `waiting_payment` y el paquete en `Pendiente de pago`.
5. Cliente paga desde el detalle del paquete.
6. El orquestador reanuda desde asignación de repartidor.
7. Paquete queda listo para despacho.

## Escenarios para probar cada rol

| Código | Estado inicial | Qué permite demostrar |
|---|---|---|
| PKIA-1001 | Registrado | Cliente ve cotización preliminar; operador confirma recepción |
| PKIA-1002 | Listo para despacho / pagado | Repartidor inicia ruta; cliente ve costo y pago aprobado |
| PKIA-1003 | Entregado / pagado | Historial completo, intento exitoso y auditoría |
| PKIA-1004 | Validado / pago pendiente | Operador ejecuta automatización; flujo se detiene en pago; cliente paga y se reanuda |
| PKIA-1005 | Recibido en almacén | Operador corrige peso y dimensiones antes de automatizar |
| PKIA-1006 | Requiere revisión | HITL por peso, urgencia y contenido frágil |
| PKIA-1007 | En ruta / pagado | Vista de repartidor y seguimiento del cliente |
| PKIA-1008 | Registrado, cliente empresa | Separación de datos entre clientes |
| PKIA-1009 | Pendiente de pago | Cliente empresa puede completar pago y reanudar flujo |
| PKIA-1010 | No entregado / pagado | Reintento o devolución a almacén |
| PKIA-1011 | Asignado a repartidor / pagado | Preparación de despacho y reparto |

## Cuentas operativas

Las credenciales no se muestran en la interfaz ni en esta documentación pública. Se entregan por separado al equipo de evaluación.

## Ruta recomendada de exposición

1. Cliente abre PKIA-1004 y observa tarifa final/pago pendiente después de la automatización.
2. Operador procesa PKIA-1004 desde Clasificación automática.
3. Cliente paga con tarjeta de prueba.
4. Sistema reanuda automáticamente asignación, despacho, notificación y auditoría.
5. Admin revisa las dos corridas: una en espera de pago y otra completada.
6. Repartidor inicia la ruta desde un paquete pagado y listo para despacho.
