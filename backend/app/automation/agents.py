from __future__ import annotations

import time
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models
from ..config import settings
from ..security import is_restricted_content
from ..services.routing import calculate_route
from ..services.pricing import calculate_shipping_price
from ..workflow import (
    CLASSIFIED,
    DRIVER_ASSIGNED,
    PENDING_PAYMENT,
    READY_FOR_DISPATCH,
    RECEIVED,
    REVIEW,
    ROUTE_ASSIGNED,
    VALIDATED,
)


DEFAULT_OPERATION_SETTINGS = {
    "max_weight_kg": settings.max_package_weight_kg,
    "small_volume_cm3": 5000.0,
    "medium_volume_cm3": 20000.0,
    "urgent_surcharge_percent": 35.0,
    "volumetric_divisor": 5000.0,
    "base_fee_pen": 8.50,
    "per_billable_kg_pen": 2.20,
    "per_km_pen": 0.045,
    "fragile_handling_pen": 8.00,
    "technology_handling_pen": 5.00,
    "human_review_enabled": settings.enable_human_review,
    "automatic_notifications_enabled": True,
    "max_delivery_attempts": 3,
}


def get_operation_settings(db: Session) -> dict[str, Any]:
    """Obtiene reglas operativas persistidas con fallback seguro."""
    try:
        row = db.query(models.SystemSetting).filter(models.SystemSetting.key == "operation").first()
        if row and isinstance(row.value_json, dict):
            return {**DEFAULT_OPERATION_SETTINGS, **row.value_json}
    except Exception:
        # Permite pruebas unitarias con dobles mínimos de sesión.
        pass
    return DEFAULT_OPERATION_SETTINGS.copy()


def add_history(
    db: Session,
    package: models.Package,
    status: str,
    action: str,
    agent_name: str,
    description: str,
    metadata: dict[str, Any] | None = None,
):
    db.add(
        models.PackageHistory(
            package_id=package.id,
            status=status,
            action=action,
            agent_name=agent_name,
            description=description,
            metadata_json=metadata or {},
        )
    )


def log_agent(
    db: Session,
    package: models.Package,
    name: str,
    input_json: dict,
    output_json: dict,
    status: str = "success",
    start: float | None = None,
    run_id: int | None = None,
):
    duration = int((time.time() - start) * 1000) if start else 0
    enriched_input = {**input_json, "automation_run_id": run_id} if run_id else input_json
    enriched_output = {**output_json, "automation_run_id": run_id} if run_id else output_json
    db.add(
        models.AutomationLog(
            package_id=package.id,
            agent_name=name,
            input_json=enriched_input,
            output_json=enriched_output,
            status=status,
            duration_ms=duration,
        )
    )


def _mark_stage(package: models.Package, stage: str) -> None:
    package.automation_stage = stage


def create_review_case(
    db: Session,
    package: models.Package,
    stage: str,
    reason: str,
    run_id: int | None = None,
    risk_level: str = "alto",
) -> models.HumanReview:
    """Crea o actualiza una revisión pendiente sin duplicar casos abiertos."""
    existing = (
        db.query(models.HumanReview)
        .filter(
            models.HumanReview.package_id == package.id,
            models.HumanReview.status == "Pendiente",
        )
        .order_by(models.HumanReview.requested_at.desc())
        .first()
    )
    if existing:
        existing.stage = stage
        existing.reason = reason
        existing.risk_level = risk_level
        existing.automation_run_id = run_id or existing.automation_run_id
        review = existing
    else:
        review = models.HumanReview(
            package_id=package.id,
            automation_run_id=run_id,
            stage=stage,
            reason=reason,
            risk_level=risk_level,
            status="Pendiente",
        )
        db.add(review)
    package.requires_review = True
    package.status = REVIEW
    package.review_reason = reason
    return review


class ValidationAgent:
    name = "Agente Validador de Datos"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "validacion")
        errors: list[str] = []
        if package.status not in {RECEIVED, VALIDATED}:
            errors.append(f"El paquete debe estar recibido o validado; estado actual: {package.status}.")
        if package.weight <= 0:
            errors.append("El peso debe ser mayor a cero.")
        if min(package.length, package.width, package.height) <= 0:
            errors.append("Las dimensiones deben ser mayores a cero.")
        origin = db.query(models.CityCoordinate).filter(func.lower(models.CityCoordinate.city) == package.origin_city.lower()).first()
        destination = db.query(models.CityCoordinate).filter(func.lower(models.CityCoordinate.city) == package.destination_city.lower()).first()
        if not origin:
            errors.append(f"Ciudad de origen sin coordenadas: {package.origin_city}.")
        if not destination:
            errors.append(f"Ciudad de destino sin coordenadas: {package.destination_city}.")

        output = {"valid": not errors, "errors": errors, "source": "validaciones determinísticas de negocio"}
        if errors:
            reason = "; ".join(errors)
            create_review_case(db, package, "validacion", reason, run_id, risk_level="bloqueante")
            add_history(db, package, package.status, "Validación fallida", self.name, reason, output)
            log_agent(db, package, self.name, {"code": package.code}, output, status="review", start=start, run_id=run_id)
        else:
            package.status = VALIDATED
            package.requires_review = False
            package.review_reason = None
            add_history(db, package, package.status, "Validación correcta", self.name, "Los datos físicos, ciudades y campos obligatorios fueron validados.", output)
            log_agent(db, package, self.name, {"code": package.code}, output, start=start, run_id=run_id)
        return output


class AttentionAgent:
    name = "Agente Atención al Cliente"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "atencion")
        message = f"La solicitud {package.code} fue validada y entró al proceso automático de clasificación y despacho."
        output = {"message": message, "channel": "in_app", "source": "plantilla transaccional"}
        db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=message, channel="in_app", sent=True))
        add_history(db, package, package.status, "Confirmación de procesamiento", self.name, message, output)
        log_agent(db, package, self.name, {"code": package.code, "customer_id": package.customer_id}, output, start=start, run_id=run_id)
        return output


class CubicageAgent:
    name = "Agente de Cubicaje y Peso Volumétrico"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "cubicaje")
        volume = round(package.length * package.width * package.height, 2)
        volumetric_weight = round(volume / 5000, 2)
        billable_weight = round(max(package.weight, volumetric_weight), 2)
        package.volume = volume
        output = {
            "volume_cm3": volume,
            "volumetric_weight_kg": volumetric_weight,
            "billable_weight_kg": billable_weight,
            "formula": "largo × ancho × alto; peso volumétrico = volumen / 5000",
            "source": "mediciones físicas verificadas + cálculo determinístico",
        }
        add_history(db, package, package.status, "Cubicaje automático", self.name, f"Volumen {volume} cm³ y peso facturable {billable_weight} kg.", output)
        log_agent(
            db,
            package,
            self.name,
            {"weight": package.weight, "length": package.length, "width": package.width, "height": package.height},
            output,
            start=start,
            run_id=run_id,
        )
        return output


# Alias conservado para compatibilidad con pruebas/importaciones anteriores.
IOTAgent = CubicageAgent


class ClassifierAgent:
    name = "Agente Clasificador"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "clasificacion")
        if package.volume is None:
            package.volume = round(package.length * package.width * package.height, 2)
        operation = get_operation_settings(db)
        small_limit = float(operation["small_volume_cm3"])
        medium_limit = float(operation["medium_volume_cm3"])
        if package.volume < small_limit:
            classification = "Paquete pequeño"
        elif package.volume < medium_limit:
            classification = "Paquete mediano"
        else:
            classification = "Paquete grande"
        channel = "Canal rápido" if package.priority.lower() == "urgente" else "Canal regular"
        package.classification = classification
        package.dispatch_channel = channel
        package.status = CLASSIFIED
        output = {
            "classification": classification,
            "dispatch_channel": channel,
            "thresholds_cm3": {"small": small_limit, "medium": medium_limit},
            "source": "reglas de negocio configurables",
        }
        add_history(db, package, package.status, "Clasificación automática", self.name, f"{classification}; despacho por {channel}.", output)
        log_agent(db, package, self.name, {"volume": package.volume, "priority": package.priority}, output, start=start, run_id=run_id)
        return output


class ComplianceAgent:
    name = "Agente de Cumplimiento y Restricciones"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "cumplimiento")
        restricted = is_restricted_content(package.content_type)
        output = {
            "restricted": restricted,
            "content_type": package.content_type,
            "source": "política interna de artículos restringidos",
        }
        if restricted:
            reason = "El contenido declarado pertenece a una categoría restringida o de alto control."
            create_review_case(db, package, "cumplimiento", reason, run_id, risk_level="bloqueante")
            add_history(db, package, package.status, "Contenido retenido para revisión", self.name, reason, output)
            log_agent(db, package, self.name, {"content_type": package.content_type}, output, status="review", start=start, run_id=run_id)
        else:
            add_history(db, package, package.status, "Cumplimiento validado", self.name, "El contenido declarado puede continuar al análisis de riesgo.", output)
            log_agent(db, package, self.name, {"content_type": package.content_type}, output, start=start, run_id=run_id)
        return output


class RiskAssessmentAgent:
    name = "Agente Evaluador de Riesgo"

    async def run(self, db: Session, package: models.Package, bypass_review: bool = False, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "riesgo")
        operation = get_operation_settings(db)
        max_weight = float(operation["max_weight_kg"])
        review_enabled = bool(operation["human_review_enabled"])
        reasons: list[str] = []
        content = (package.content_type or "").lower()
        if package.weight > max_weight:
            reasons.append(f"peso superior al máximo automático ({max_weight:g} kg)")
        if any(word in content for word in ["frágil", "fragil", "vidrio", "tecnología", "electronico", "electrónico"]):
            reasons.append("contenido frágil o de cuidado especial")
        if package.priority.lower() == "urgente" and package.classification == "Paquete grande":
            reasons.append("envío urgente de volumen grande")
        if package.requires_review and package.review_reason:
            reasons.append(package.review_reason)

        effective_bypass = bypass_review or not review_enabled
        unique_reasons = list(dict.fromkeys(reasons))
        output = {
            "risk_level": "alto" if unique_reasons else "normal",
            "reasons": unique_reasons,
            "human_in_the_loop": bool(unique_reasons) and not effective_bypass,
            "review_policy_enabled": review_enabled,
            "max_weight_kg": max_weight,
        }
        if unique_reasons and not effective_bypass:
            reason = "; ".join(unique_reasons)
            create_review_case(db, package, "riesgo", reason, run_id, risk_level="alto")
            add_history(db, package, package.status, "Evaluación de riesgo", self.name, f"Flujo pausado: {reason}", output)
            log_agent(db, package, self.name, {"weight": package.weight, "classification": package.classification, "priority": package.priority}, output, status="review", start=start, run_id=run_id)
        else:
            package.requires_review = False
            package.review_reason = None
            if unique_reasons:
                output["approved_by_human"] = bool(bypass_review)
            add_history(db, package, package.status, "Riesgo operativo validado", self.name, "El paquete puede continuar al cálculo de ruta.", output)
            log_agent(db, package, self.name, {"weight": package.weight, "classification": package.classification, "priority": package.priority}, output, start=start, run_id=run_id)
        return output


class RouteAgent:
    name = "Agente Optimizador de Rutas"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "rutas")
        route = await calculate_route(db, package.origin_city, package.destination_city, package.priority)
        package.distance_km = route["distance_km"]
        package.estimated_time = route["estimated_time"]
        package.route_source = route["source"]
        package.status = ROUTE_ASSIGNED
        output = {**route, "source_type": "OSRM" if route["source"] == "OSRM" else "Haversine fallback"}
        add_history(db, package, package.status, "Ruta optimizada", self.name, f"Ruta {package.origin_city} - {package.destination_city}: {route['distance_km']} km.", output)
        log_agent(db, package, self.name, {"origin": package.origin_city, "destination": package.destination_city, "priority": package.priority}, output, start=start, run_id=run_id)
        return output


class PricingAgent:
    name = "Agente de Tarificación"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "tarificacion")
        operation = get_operation_settings(db)
        pricing = calculate_shipping_price(
            weight_kg=package.weight,
            length_cm=package.length,
            width_cm=package.width,
            height_cm=package.height,
            distance_km=float(package.distance_km or 0),
            priority=package.priority,
            content_type=package.content_type,
            operation=operation,
        )
        previous_quote = package.quoted_price_pen
        package.final_price_pen = float(pricing["total_pen"])
        package.pricing_status = "Tarifa final confirmada"
        package.pricing_details_json = pricing
        paid = package.payment_status == "Pagado"
        if not paid:
            package.payment_status = "Pendiente de pago"
            package.status = PENDING_PAYMENT
        output = {
            **pricing,
            "quoted_price_pen": previous_quote,
            "final_price_pen": package.final_price_pen,
            "difference_pen": round(package.final_price_pen - float(previous_quote or 0), 2),
            "payment_status": package.payment_status,
            "waiting_for_customer_payment": not paid,
            "source": "tarifario configurable + mediciones verificadas + ruta calculada",
        }
        description = (
            f"Tarifa final S/ {package.final_price_pen:.2f}. Pago confirmado; el flujo puede continuar."
            if paid
            else f"Tarifa final S/ {package.final_price_pen:.2f}. El flujo queda en espera del pago del cliente."
        )
        add_history(db, package, package.status, "Tarificación automática", self.name, description, output)
        log_agent(
            db,
            package,
            self.name,
            {"weight": package.weight, "volume": package.volume, "distance_km": package.distance_km, "priority": package.priority},
            output,
            status="waiting" if not paid else "success",
            start=start,
            run_id=run_id,
        )
        if not paid:
            db.add(models.Notification(
                package_id=package.id,
                user_id=package.customer_id,
                channel="in_app",
                message=f"La tarifa final de {package.code} es S/ {package.final_price_pen:.2f}. Completa el pago simulado para continuar con la asignación de repartidor.",
                sent=True,
            ))
        return output


class AssignmentAgent:
    name = "Agente Asignador de Repartidor"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "asignacion_repartidor")
        driver = None
        if package.assigned_driver_id:
            driver = db.query(models.User).filter(models.User.id == package.assigned_driver_id, models.User.is_active == True).first()
        if not driver:
            active_statuses = [DRIVER_ASSIGNED, READY_FOR_DISPATCH, "En ruta", "No entregado"]
            workload = (
                db.query(models.User, func.count(models.Package.id).label("active_count"))
                .outerjoin(
                    models.Package,
                    (models.Package.assigned_driver_id == models.User.id) & (models.Package.status.in_(active_statuses)),
                )
                .filter(models.User.role == "repartidor", models.User.is_active == True)
                .group_by(models.User.id)
                .order_by(func.count(models.Package.id).asc(), models.User.id.asc())
                .first()
            )
            driver = workload[0] if workload else None
            if driver:
                package.assigned_driver_id = driver.id

        if not driver:
            reason = "No existe un repartidor activo disponible para completar la asignación."
            create_review_case(db, package, "asignacion_repartidor", reason, run_id, risk_level="operativo")
            output = {"assigned_driver_id": None, "driver": None, "source": "balance de carga", "reason": reason}
            add_history(db, package, package.status, "Asignación pendiente", self.name, reason, output)
            log_agent(db, package, self.name, {"destination": package.destination_city}, output, status="review", start=start, run_id=run_id)
            return output

        active_count = db.query(models.Package).filter(models.Package.assigned_driver_id == driver.id, models.Package.status.in_([DRIVER_ASSIGNED, READY_FOR_DISPATCH, "En ruta", "No entregado"])).count()
        package.status = DRIVER_ASSIGNED
        output = {
            "assigned_driver_id": driver.id,
            "driver": driver.email,
            "active_workload": active_count,
            "source": "menor carga activa entre repartidores disponibles",
        }
        add_history(db, package, package.status, "Repartidor asignado", self.name, f"Asignado a {driver.name} con carga activa {active_count}.", output)
        log_agent(db, package, self.name, {"destination": package.destination_city}, output, start=start, run_id=run_id)
        return output


class DispatchPreparationAgent:
    name = "Agente Preparador de Despacho"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "preparacion_despacho")
        if package.payment_status != "Pagado":
            reason = "No se puede preparar el despacho mientras el pago esté pendiente."
            package.status = PENDING_PAYMENT
            output = {"ready": False, "reason": reason, "payment_status": package.payment_status, "final_price_pen": package.final_price_pen}
            add_history(db, package, package.status, "Despacho pendiente de pago", self.name, reason, output)
            log_agent(db, package, self.name, {"payment_status": package.payment_status}, output, status="waiting", start=start, run_id=run_id)
            return output
        if not package.assigned_driver_id:
            reason = "No se puede preparar el despacho sin repartidor asignado."
            create_review_case(db, package, "preparacion_despacho", reason, run_id, risk_level="operativo")
            output = {"ready": False, "reason": reason}
            add_history(db, package, package.status, "Despacho bloqueado", self.name, reason, output)
            log_agent(db, package, self.name, {"assigned_driver_id": None}, output, status="review", start=start, run_id=run_id)
            return output
        package.status = READY_FOR_DISPATCH
        output = {
            "ready": True,
            "dispatch_channel": package.dispatch_channel,
            "assigned_driver_id": package.assigned_driver_id,
            "route_source": package.route_source,
        }
        add_history(db, package, package.status, "Preparación de despacho", self.name, "El paquete quedó listo para que el repartidor inicie la ruta.", output)
        log_agent(db, package, self.name, {"route": package.route_source, "driver_id": package.assigned_driver_id}, output, start=start, run_id=run_id)
        return output


class NotificationAgent:
    name = "Agente de Notificaciones"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "notificaciones")
        operation = get_operation_settings(db)
        enabled = bool(operation["automatic_notifications_enabled"])
        message = (
            f"Tu paquete {package.code} está listo para despacho hacia {package.destination_city}. "
            f"El repartidor iniciará la ruta; tiempo estimado de recorrido: {package.estimated_time or 'por confirmar'}."
        )
        if enabled:
            db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=message, channel="in_app", sent=True))
        output = {"message": message, "sent": enabled, "status": package.status, "source": "plantilla por hito operativo"}
        add_history(db, package, package.status, "Notificación de despacho", self.name, message, output)
        log_agent(db, package, self.name, {"code": package.code, "status": package.status}, output, start=start, run_id=run_id)
        return output


class AuditAgent:
    name = "Agente Auditor de Trazabilidad"

    async def run(self, db: Session, package: models.Package, run_id: int | None = None) -> dict:
        start = time.time()
        _mark_stage(package, "auditoria")
        history_count = db.query(models.PackageHistory).filter(models.PackageHistory.package_id == package.id).count()
        log_count = db.query(models.AutomationLog).filter(models.AutomationLog.package_id == package.id).count()
        output = {
            "history_count": history_count,
            "automation_log_count": log_count,
            "traceability": "completa" if history_count >= 7 and log_count >= 7 else "parcial",
            "business_status": package.status,
        }
        add_history(db, package, package.status, "Auditoría automática", self.name, "Se verificó la evidencia del flujo y su estado de negocio.", output)
        log_agent(db, package, self.name, {"code": package.code}, output, start=start, run_id=run_id)
        return output
