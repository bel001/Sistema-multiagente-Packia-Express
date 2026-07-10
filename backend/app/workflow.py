"""Reglas centrales del ciclo de vida de un envío.

El objetivo es evitar saltos de estado inválidos y separar claramente las
responsabilidades de cliente, almacén, automatización y reparto.
"""
from __future__ import annotations

from fastapi import HTTPException

REGISTERED = "Registrado"
RECEIVED = "Recibido en almacén"
VALIDATED = "Validado"
CLASSIFIED = "Clasificado"
REVIEW = "Requiere revisión"
ROUTE_ASSIGNED = "Ruta asignada"
PENDING_PAYMENT = "Pendiente de pago"
DRIVER_ASSIGNED = "Asignado a repartidor"
READY_FOR_DISPATCH = "Listo para despacho"
IN_ROUTE = "En ruta"
DELIVERED = "Entregado"
NOT_DELIVERED = "No entregado"
RETURNED = "Devuelto a almacén"
RETAINED = "Retenido"
CANCELLED = "Cancelado"

ALL_STATUSES = {
    REGISTERED, RECEIVED, VALIDATED, CLASSIFIED, REVIEW, ROUTE_ASSIGNED,
    PENDING_PAYMENT, DRIVER_ASSIGNED, READY_FOR_DISPATCH, IN_ROUTE, DELIVERED,
    NOT_DELIVERED, RETURNED, RETAINED, CANCELLED,
}

TERMINAL_STATUSES = {DELIVERED, CANCELLED}
ACTIVE_DELIVERY_STATUSES = {DRIVER_ASSIGNED, READY_FOR_DISPATCH, IN_ROUTE, NOT_DELIVERED}

# Transiciones válidas de negocio. La autorización por rol se aplica aparte.
TRANSITIONS: dict[str, set[str]] = {
    REGISTERED: {RECEIVED, CANCELLED},
    RECEIVED: {VALIDATED, REVIEW, CANCELLED},
    VALIDATED: {CLASSIFIED, REVIEW, CANCELLED},
    CLASSIFIED: {ROUTE_ASSIGNED, REVIEW, CANCELLED},
    REVIEW: {VALIDATED, ROUTE_ASSIGNED, DRIVER_ASSIGNED, RETAINED, CANCELLED},
    ROUTE_ASSIGNED: {PENDING_PAYMENT, DRIVER_ASSIGNED, REVIEW, CANCELLED},
    PENDING_PAYMENT: {DRIVER_ASSIGNED, CANCELLED},
    DRIVER_ASSIGNED: {READY_FOR_DISPATCH, REVIEW, CANCELLED},
    READY_FOR_DISPATCH: {IN_ROUTE, REVIEW, CANCELLED},
    IN_ROUTE: {DELIVERED, NOT_DELIVERED},
    NOT_DELIVERED: {IN_ROUTE, RETURNED},
    RETURNED: {RECEIVED, CANCELLED},
    RETAINED: {REVIEW, CANCELLED},
    DELIVERED: set(),
    CANCELLED: set(),
}

ROLE_TARGETS: dict[str, set[str]] = {
    "cliente": {CANCELLED},
    "operador": {RECEIVED, VALIDATED, REVIEW, ROUTE_ASSIGNED, PENDING_PAYMENT, DRIVER_ASSIGNED, READY_FOR_DISPATCH, RETAINED, RETURNED, CANCELLED},
    "repartidor": {IN_ROUTE, DELIVERED, NOT_DELIVERED},
    "admin": ALL_STATUSES,
    "agente": ALL_STATUSES,
}


def can_transition(current: str, target: str, role: str) -> bool:
    return target in TRANSITIONS.get(current, set()) and target in ROLE_TARGETS.get(role, set())


def assert_transition(current: str, target: str, role: str) -> None:
    if target not in ALL_STATUSES:
        raise HTTPException(status_code=400, detail=f"Estado no reconocido: {target}")
    if not can_transition(current, target, role):
        allowed = sorted(TRANSITIONS.get(current, set()) & ROLE_TARGETS.get(role, set()))
        suffix = f" Estados permitidos: {', '.join(allowed)}." if allowed else " No existen transiciones disponibles para tu rol."
        raise HTTPException(
            status_code=409,
            detail=f"Transición inválida de '{current}' a '{target}' para el rol {role}.{suffix}",
        )
