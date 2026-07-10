# Flujos por rol

## Visitante

- Conoce servicios y beneficios.
- Cotiza y rastrea con información pública limitada.
- Usa el chatbot para consultas generales.
- Se registra o inicia sesión.

## Cliente

1. Cotiza origen, destino, dimensiones, peso y prioridad.
2. Registra el envío por pasos y obtiene un código.
3. Puede cancelar solo mientras el estado sea `Registrado`.
4. Lleva el paquete al almacén; no puede marcarlo como recibido.
5. Consulta progreso, timeline, ruta, notificaciones e intentos.
6. Crea reclamos y usa el chatbot sobre datos propios.

## Operador de almacén

1. Confirma recepción física.
2. Valida/corrige peso, medidas y contenido.
3. Ejecuta el flujo multiagente solo desde `Validado`.
4. Resuelve revisiones humanas con justificación.
5. Corrige casos de validación/cumplimiento/riesgo y los reenvía al flujo.
6. Gestiona incidencias y logística inversa de paquetes no entregados.
7. Consulta historial y logs técnicos autorizados.

## Repartidor

1. Consulta únicamente sus paquetes asignados.
2. Inicia ruta solo desde `Listo para despacho`.
3. Cierra visitas únicamente desde `En ruta`.
4. Registra receptor, motivo fallido, observación y referencia de evidencia.
5. Reprograma un intento mediante el endpoint específico, sujeto al máximo configurado.
6. Consulta intentos anteriores e historial personal.

## Administrador

- Supervisa KPIs, paquetes, usuarios, corridas, revisiones e intentos.
- Gestiona roles y cuentas activas.
- Resuelve HITL y observa la etapa de reanudación.
- Configura límites de peso, volumen, recargo, intentos y notificaciones.
- Consulta chatbot, seguridad, auditoría y ROI.
- Puede intervenir en estados mediante endpoints gobernados por la máquina de estados.

## Tarifa y pago por rol

- **Cliente:** ve cotización preliminar, tarifa final, estado de pago y paga en modo simulado.
- **Operador:** valida mediciones y dispara el recálculo de tarifa; no cobra ni modifica pagos.
- **Agente de Tarificación:** calcula y persiste el importe final; pausa el flujo si el cliente aún no pagó.
- **Repartidor:** solo recibe paquetes pagados y preparados para despacho.
- **Administrador:** configura el tarifario, consulta pagos, corridas y auditoría.
