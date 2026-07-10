# Seguridad y privacidad

## Controles implementados

- OAuth2/JWT con expiración y verificación de usuario activo.
- Contraseñas con bcrypt compatible.
- Control de acceso por rol en frontend y backend.
- Cliente limitado a paquetes propios.
- Repartidor limitado a paquetes asignados.
- Tracking público con campos mínimos.
- Máquina de estados para impedir cambios arbitrarios.
- Validación Pydantic de rangos y longitudes.
- Tools del chatbot validadas contra usuario y sesión.
- Bloqueo de patrones de prompt injection.
- Rate limit del chatbot.
- CORS por entorno y secretos fuera del repositorio.
- Contenedores con usuario no privilegiado.
- Auditoría mediante historial, corridas, revisiones, intentos y logs.

## Matriz de acceso resumida

| Recurso | Cliente | Operador | Repartidor | Admin |
|---|---:|---:|---:|---:|
| Crear envío | Sí | No | No | No |
| Ver paquetes | Propios | Operación | Asignados | Todos |
| Recepción física | No | Sí | No | Sí |
| Validar medidas | No | Sí | No | Sí |
| Ejecutar agentes | No | Sí | No | Sí |
| Resolver HITL | No | Sí | No | Sí |
| Iniciar ruta | No | No | Asignados | Sí |
| Confirmar visita | No | No | Asignados | Sí |
| Retorno a almacén | No | Sí | No | Sí |
| Usuarios y roles | No | No | No | Sí |
| Auditoría global | No | Parcial | No | Sí |

## Reglas de integridad de negocio

- La automatización no crea una recepción física.
- La notificación automática no cambia el paquete a `En ruta`.
- Un paquete no puede entregarse antes de iniciar ruta.
- Un `No entregado` no puede reiniciar ruta sin pasar por la política de reintento.
- El cambio de medidas no resuelve revisiones de asignación o despacho.
- La aprobación humana reanuda desde la etapa posterior, no repite todo el flujo.
