import random
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user, require_roles
from ..services.routing import calculate_route
from ..services.pricing import calculate_shipping_price
from ..automation.agents import get_operation_settings
from ..workflow import (
    ALL_STATUSES,
    CANCELLED,
    DELIVERED,
    DRIVER_ASSIGNED,
    IN_ROUTE,
    NOT_DELIVERED,
    PENDING_PAYMENT,
    READY_FOR_DISPATCH,
    RECEIVED,
    REGISTERED,
    RETURNED,
    VALIDATED,
    assert_transition,
)

router = APIRouter(prefix="/packages", tags=["packages"])


def generate_code(db: Session) -> str:
    while True:
        code = f"PKIA-{random.randint(1000, 9999)}"
        if not db.query(models.Package).filter(models.Package.code == code).first():
            return code


def authorize_package(package: models.Package, user: models.User) -> None:
    if user.role == "cliente" and package.customer_id != user.id:
        raise HTTPException(status_code=403, detail="No autorizado para consultar este paquete")
    if user.role == "repartidor" and package.assigned_driver_id != user.id:
        raise HTTPException(status_code=403, detail="El paquete no está asignado a tu usuario")


def get_package_or_404(db: Session, package_id: int) -> models.Package:
    package = db.query(models.Package).filter(models.Package.id == package_id).first()
    if not package:
        raise HTTPException(status_code=404, detail="Paquete no encontrado")
    return package


@router.post("/quote", response_model=schemas.QuoteResponse)
async def quote(payload: schemas.QuoteRequest, db: Session = Depends(get_db)):
    route = await calculate_route(db, payload.origin_city, payload.destination_city, payload.priority)
    pricing = calculate_shipping_price(
        weight_kg=payload.weight,
        length_cm=payload.length,
        width_cm=payload.width,
        height_cm=payload.height,
        distance_km=float(route["distance_km"]),
        priority=payload.priority,
        content_type=payload.content_type,
        operation=get_operation_settings(db),
    )
    return {
        "volume_cm3": pricing["volume_cm3"],
        "volumetric_weight_kg": pricing["volumetric_weight_kg"],
        "billable_weight_kg": pricing["billable_weight_kg"],
        "estimated_distance_km": float(route["distance_km"]),
        "estimated_time": route["estimated_time"],
        "route_source": route["source"],
        "base_price_pen": pricing["base_fee_pen"],
        "weight_charge_pen": pricing["weight_charge_pen"],
        "distance_charge_pen": pricing["distance_charge_pen"],
        "special_handling_pen": pricing["special_handling_pen"],
        "special_handling_reason": pricing["special_handling_reason"],
        "priority_surcharge_pen": pricing["priority_surcharge_pen"],
        "total_pen": pricing["total_pen"],
        "disclaimer": "Cotización preliminar. La tarifa final se confirma cuando el operador valida físicamente peso, dimensiones y contenido.",
    }


@router.post("", response_model=schemas.PackageOut)
async def create_package(
    payload: schemas.PackageCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("cliente")),
):
    route = await calculate_route(db, payload.origin_city, payload.destination_city, payload.priority)
    pricing = calculate_shipping_price(
        weight_kg=payload.weight,
        length_cm=payload.length,
        width_cm=payload.width,
        height_cm=payload.height,
        distance_km=float(route["distance_km"]),
        priority=payload.priority,
        content_type=payload.content_type,
        operation=get_operation_settings(db),
    )
    package = models.Package(
        code=generate_code(db),
        customer_id=current_user.id,
        quoted_price_pen=float(pricing["total_pen"]),
        pricing_status="Cotización preliminar",
        pricing_details_json={**pricing, "route_source": route["source"], "estimated_distance_km": route["distance_km"]},
        payment_status="Pendiente de validación",
        **payload.model_dump(),
    )
    db.add(package)
    db.flush()
    db.add(models.PackageHistory(
        package_id=package.id,
        status=REGISTERED,
        action="Creación de solicitud",
        agent_name="Portal del cliente",
        description=f"El cliente registró el envío con cotización preliminar de S/ {package.quoted_price_pen:.2f}. La recepción física aún está pendiente.",
        metadata_json={**payload.model_dump(), "quoted_price_pen": package.quoted_price_pen, "pricing": pricing},
    ))
    db.add(models.Notification(
        package_id=package.id,
        user_id=package.customer_id,
        channel="in_app",
        message=f"Tu envío {package.code} fue registrado con costo estimado de S/ {package.quoted_price_pen:.2f}. La tarifa final se confirmará después de la validación física.",
        sent=True,
    ))
    db.commit(); db.refresh(package)
    return package


@router.get("/my", response_model=list[schemas.PackageOut])
def my_packages(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    query = db.query(models.Package)
    if current_user.role == "cliente":
        query = query.filter(models.Package.customer_id == current_user.id)
    elif current_user.role == "repartidor":
        query = query.filter(models.Package.assigned_driver_id == current_user.id)
    return query.order_by(models.Package.created_at.desc()).limit(500).all()


@router.get("/code/{code}", response_model=schemas.PublicPackageOut)
def get_package_by_code(code: str, db: Session = Depends(get_db)):
    package = db.query(models.Package).filter(models.Package.code == code.upper().strip()).first()
    if not package:
        raise HTTPException(status_code=404, detail="Paquete no encontrado")
    return package


@router.get("/{package_id}", response_model=schemas.PackageOut)
def get_package(package_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    return package


@router.get("/{package_id}/timeline", response_model=list[schemas.HistoryOut])
def timeline(package_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    return db.query(models.PackageHistory).filter(models.PackageHistory.package_id == package.id).order_by(models.PackageHistory.created_at).all()


@router.get("/{package_id}/delivery-attempts", response_model=list[schemas.DeliveryAttemptOut])
def delivery_attempts(package_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    return db.query(models.DeliveryAttempt).filter(models.DeliveryAttempt.package_id == package.id).order_by(models.DeliveryAttempt.attempt_number).all()


@router.put("/{package_id}/receive", response_model=schemas.PackageOut)
def receive(package_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(require_roles("operador", "admin"))):
    package = get_package_or_404(db, package_id)
    if package.status not in {REGISTERED, RETURNED}:
        raise HTTPException(status_code=409, detail=f"Solo se recepcionan paquetes registrados o devueltos. Estado actual: {package.status}")
    assert_transition(package.status, RECEIVED, current_user.role)
    package.status = RECEIVED
    package.automation_stage = "recepcion"
    db.add(models.PackageHistory(
        package_id=package.id,
        status=package.status,
        action="Recepción física",
        agent_name=current_user.name,
        description="El operador verificó el código y confirmó el ingreso físico al almacén.",
        metadata_json={"operator_id": current_user.id},
    ))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"Tu paquete {package.code} fue recibido en almacén y pasará a validación física.", channel="in_app", sent=True))
    db.commit(); db.refresh(package)
    return package


@router.put("/{package_id}/measurements", response_model=schemas.PackageOut)
async def update_measurements(
    package_id: int,
    payload: schemas.PackageMeasurementsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("operador", "admin")),
):
    package = get_package_or_404(db, package_id)
    if package.status not in {RECEIVED, VALIDATED, "Requiere revisión"}:
        raise HTTPException(status_code=409, detail=f"Las mediciones solo se validan en almacén. Estado actual: {package.status}")
    review_to_correct = None
    if package.status == "Requiere revisión":
        review_to_correct = (
            db.query(models.HumanReview)
            .filter(
                models.HumanReview.package_id == package.id,
                models.HumanReview.status.in_(["Pendiente", "Corrección solicitada"]),
            )
            .order_by(models.HumanReview.requested_at.desc())
            .first()
        )
        if not review_to_correct or review_to_correct.stage not in {"validacion", "cumplimiento", "riesgo"}:
            raise HTTPException(
                status_code=409,
                detail="Esta revisión no se resuelve modificando mediciones. Debe atenderse desde Revisión humana.",
            )
    package.weight = payload.weight
    package.length = payload.length
    package.width = payload.width
    package.height = payload.height
    package.volume = round(payload.length * payload.width * payload.height, 2)
    if payload.content_type:
        package.content_type = payload.content_type
    route = await calculate_route(db, package.origin_city, package.destination_city, package.priority)
    pricing = calculate_shipping_price(
        weight_kg=package.weight,
        length_cm=package.length,
        width_cm=package.width,
        height_cm=package.height,
        distance_km=float(route["distance_km"]),
        priority=package.priority,
        content_type=package.content_type,
        operation=get_operation_settings(db),
    )
    package.distance_km = float(route["distance_km"])
    package.estimated_time = route["estimated_time"]
    package.route_source = route["source"]
    package.final_price_pen = float(pricing["total_pen"])
    package.pricing_status = "Tarifa final confirmada"
    package.pricing_details_json = {**pricing, "route_source": route["source"], "estimated_distance_km": route["distance_km"]}
    if package.payment_status != "Pagado":
        package.payment_status = "Pendiente de pago"
    package.status = VALIDATED
    package.requires_review = False
    package.review_reason = None
    package.automation_stage = "mediciones_validadas"
    # Cierra revisiones corregibles y fuerza una nueva evaluación desde el inicio.
    correctable = db.query(models.HumanReview).filter(
        models.HumanReview.package_id == package.id,
        models.HumanReview.status.in_(["Pendiente", "Corrección solicitada"]),
        models.HumanReview.stage.in_(["validacion", "cumplimiento", "riesgo"]),
    ).all()
    for row in correctable:
        row.status = "Corregido"
        row.reviewed_by_id = current_user.id
        row.reviewed_at = datetime.now(timezone.utc)
        row.note = payload.observation or "Datos corregidos por el operador; el flujo debe evaluarse nuevamente."
    db.add(models.PackageHistory(
        package_id=package.id,
        status=package.status,
        action="Validación física",
        agent_name=current_user.name,
        description=payload.observation or "Peso, dimensiones y contenido fueron verificados físicamente.",
        metadata_json={"weight": package.weight, "length": package.length, "width": package.width, "height": package.height, "volume": package.volume, "final_price_pen": package.final_price_pen, "payment_status": package.payment_status, "pricing": pricing},
    ))
    db.commit(); db.refresh(package)
    return package


@router.put("/{package_id}/assign-driver", response_model=schemas.PackageOut)
def assign_driver(
    package_id: int,
    driver_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "operador")),
):
    package = get_package_or_404(db, package_id)
    driver = db.query(models.User).filter(models.User.id == driver_id, models.User.role == "repartidor", models.User.is_active == True).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Repartidor activo no encontrado")
    if package.status not in {"Ruta asignada", DRIVER_ASSIGNED}:
        raise HTTPException(status_code=409, detail=f"La ruta debe estar asignada antes de seleccionar repartidor. Estado actual: {package.status}")
    if package.status == "Ruta asignada":
        assert_transition(package.status, DRIVER_ASSIGNED, current_user.role)
    package.assigned_driver_id = driver.id
    package.status = DRIVER_ASSIGNED
    package.requires_review = False
    package.review_reason = None
    db.add(models.PackageHistory(
        package_id=package.id,
        status=package.status,
        action="Asignación manual de repartidor",
        agent_name=current_user.name,
        description=f"Se asignó el paquete a {driver.name}.",
        metadata_json={"driver_id": driver.id},
    ))
    db.commit(); db.refresh(package)
    return package


@router.post("/{package_id}/start-route", response_model=schemas.PackageOut)
def start_route(
    package_id: int,
    payload: schemas.StartRouteRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("repartidor", "admin")),
):
    package = get_package_or_404(db, package_id)
    if current_user.role == "repartidor" and package.assigned_driver_id != current_user.id:
        raise HTTPException(status_code=403, detail="El paquete no está asignado a tu usuario")
    if package.status != READY_FOR_DISPATCH:
        raise HTTPException(status_code=409, detail=f"El paquete debe estar listo para despacho. Para un intento fallido usa el flujo de reintento. Estado actual: {package.status}")
    assert_transition(package.status, IN_ROUTE, current_user.role)
    package.status = IN_ROUTE
    package.automation_stage = "distribucion"
    db.add(models.PackageHistory(
        package_id=package.id,
        status=package.status,
        action="Inicio de ruta",
        agent_name=current_user.name,
        description=payload.observation or "El repartidor inició el recorrido de entrega.",
        metadata_json={"driver_id": current_user.id},
    ))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"Tu paquete {package.code} ya está en ruta hacia {package.destination_city}.", channel="in_app", sent=True))
    db.commit(); db.refresh(package)
    return package


@router.post("/{package_id}/retry-delivery", response_model=schemas.PackageOut)
def retry_delivery(
    package_id: int,
    payload: schemas.RetryDeliveryRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("repartidor", "admin")),
):
    package = get_package_or_404(db, package_id)
    if current_user.role == "repartidor" and package.assigned_driver_id != current_user.id:
        raise HTTPException(status_code=403, detail="El paquete no está asignado a tu usuario")
    if package.status != NOT_DELIVERED:
        raise HTTPException(status_code=409, detail="Solo se reintentan paquetes con entrega fallida")
    attempts = db.query(models.DeliveryAttempt).filter(models.DeliveryAttempt.package_id == package.id).count()
    max_attempts = int(get_operation_settings(db)["max_delivery_attempts"])
    if attempts >= max_attempts:
        raise HTTPException(status_code=409, detail=f"Se alcanzó el máximo de {max_attempts} intentos. Debe devolverse al almacén.")
    assert_transition(package.status, IN_ROUTE, current_user.role)
    package.status = IN_ROUTE
    db.add(models.PackageHistory(package_id=package.id, status=package.status, action="Reintento de entrega", agent_name=current_user.name, description=payload.observation or f"Se inició el intento {attempts + 1}.", metadata_json={"attempt": attempts + 1}))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"Se programó un nuevo intento de entrega para {package.code}.", channel="in_app", sent=True))
    db.commit(); db.refresh(package)
    return package


@router.post("/{package_id}/return-to-warehouse", response_model=schemas.PackageOut)
def return_to_warehouse(package_id: int, payload: schemas.StartRouteRequest, db: Session = Depends(get_db), current_user: models.User = Depends(require_roles("operador", "admin"))):
    package = get_package_or_404(db, package_id)
    if package.status != NOT_DELIVERED:
        raise HTTPException(status_code=409, detail="Solo un paquete no entregado puede devolverse al almacén")
    assert_transition(package.status, RETURNED, current_user.role)
    package.status = RETURNED
    package.assigned_driver_id = None
    package.automation_stage = "logistica_inversa"
    db.add(models.PackageHistory(package_id=package.id, status=package.status, action="Devolución a almacén", agent_name=current_user.name, description=payload.observation or "Paquete devuelto después de agotar o suspender intentos.", metadata_json={}))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"Tu paquete {package.code} regresó al almacén. El equipo se comunicará contigo.", channel="in_app", sent=True))
    db.commit(); db.refresh(package)
    return package


@router.post("/{package_id}/cancel", response_model=schemas.PackageOut)
def cancel_package(package_id: int, payload: schemas.CancelPackageRequest, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    if current_user.role not in {"cliente", "admin"}:
        raise HTTPException(status_code=403, detail="Tu rol no puede cancelar envíos")
    if package.status != REGISTERED and current_user.role != "admin":
        raise HTTPException(status_code=409, detail="El cliente solo puede cancelar antes de la recepción física")
    assert_transition(package.status, CANCELLED, current_user.role)
    package.status = CANCELLED
    db.add(models.PackageHistory(package_id=package.id, status=package.status, action="Cancelación", agent_name=current_user.name, description=payload.reason, metadata_json={"actor_role": current_user.role}))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"El envío {package.code} fue cancelado.", channel="in_app", sent=True))
    db.commit(); db.refresh(package)
    return package


@router.get("/{package_id}/payments", response_model=list[schemas.PaymentOut])
def package_payments(package_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    return db.query(models.Payment).filter(models.Payment.package_id == package.id).order_by(models.Payment.created_at.desc()).all()


@router.post("/{package_id}/pay", response_model=schemas.PaymentResult)
async def pay_package(
    package_id: int,
    payload: schemas.PaymentRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    package = get_package_or_404(db, package_id)
    authorize_package(package, current_user)
    if current_user.role not in {"cliente", "admin"}:
        raise HTTPException(status_code=403, detail="Tu rol no puede registrar pagos")
    if not package.final_price_pen:
        raise HTTPException(status_code=409, detail="La tarifa final aún no fue confirmada por el operador")
    existing = db.query(models.Payment).filter(models.Payment.package_id == package.id, models.Payment.status == "Aprobado").first()
    if existing:
        return {"message": "El envío ya cuenta con un pago aprobado.", "payment": existing, "package": package, "automation_resumed": False}
    reference = f"PAY-{package.code}-{int(datetime.now(timezone.utc).timestamp())}"
    payment = models.Payment(
        package_id=package.id,
        user_id=current_user.id,
        amount_pen=package.final_price_pen,
        method=payload.method,
        status="Aprobado",
        reference=reference,
    )
    package.payment_status = "Pagado"
    package.payment_method = payload.method
    package.paid_at = datetime.now(timezone.utc)
    db.add(payment)
    db.add(models.PackageHistory(
        package_id=package.id,
        status=package.status,
        action="Pago registrado",
        agent_name="Pasarela simulada",
        description=f"Pago de S/ {package.final_price_pen:.2f} aprobado mediante {payload.method}.",
        metadata_json={"reference": reference, "amount_pen": package.final_price_pen, "method": payload.method},
    ))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, message=f"Pago de S/ {package.final_price_pen:.2f} aprobado para {package.code}.", channel="in_app", sent=True))
    db.commit(); db.refresh(payment); db.refresh(package)

    resumed = False
    if package.status == PENDING_PAYMENT:
        from ..automation.orchestrator import PackageOrchestrator
        run, _ = await PackageOrchestrator().run(db, package, started_by_id=current_user.id, start_at="asignar_repartidor")
        resumed = run.status == "completed"
        db.refresh(package)
    return {"message": "Pago simulado aprobado y registrado.", "payment": payment, "package": package, "automation_resumed": resumed}


@router.put("/{package_id}/status", response_model=schemas.PackageOut)
def update_status(
    package_id: int,
    payload: schemas.PackageStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    package = get_package_or_404(db, package_id)
    if payload.status not in ALL_STATUSES:
        raise HTTPException(status_code=400, detail="Estado no permitido")
    assert_transition(package.status, payload.status, current_user.role)
    package.status = payload.status
    db.add(models.PackageHistory(package_id=package.id, status=package.status, action="Ajuste administrativo de estado", agent_name=current_user.name, description=payload.observation or f"Estado actualizado a {payload.status}", metadata_json={"actor_role": current_user.role}))
    db.commit(); db.refresh(package)
    return package


@router.post("/{package_id}/delivery", response_model=schemas.PackageOut)
def confirm_delivery(
    package_id: int,
    payload: schemas.DeliveryUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("repartidor", "admin")),
):
    package = get_package_or_404(db, package_id)
    if current_user.role == "repartidor" and package.assigned_driver_id != current_user.id:
        raise HTTPException(status_code=403, detail="El paquete no está asignado a tu usuario")
    if package.status != IN_ROUTE:
        raise HTTPException(status_code=409, detail=f"Solo se confirma entrega de paquetes en ruta. Estado actual: {package.status}")
    if payload.delivered and not payload.receiver_name:
        raise HTTPException(status_code=400, detail="Indica el nombre de quien recibió el paquete")
    if not payload.delivered and not payload.failure_reason:
        raise HTTPException(status_code=400, detail="Indica el motivo del intento fallido")

    target = DELIVERED if payload.delivered else NOT_DELIVERED
    assert_transition(package.status, target, current_user.role)
    package.status = target
    attempt_number = db.query(models.DeliveryAttempt).filter(models.DeliveryAttempt.package_id == package.id).count() + 1
    attempt = models.DeliveryAttempt(
        package_id=package.id,
        driver_id=package.assigned_driver_id or current_user.id,
        attempt_number=attempt_number,
        outcome=target,
        receiver_name=payload.receiver_name,
        failure_reason=payload.failure_reason,
        observation=payload.observation,
        evidence_reference=payload.evidence_reference,
    )
    db.add(attempt)
    description = f"Entrega confirmada. Recibió: {payload.receiver_name}." if payload.delivered else f"Intento {attempt_number} fallido: {payload.failure_reason}."
    if payload.observation:
        description += f" Observación: {payload.observation}"
    db.add(models.PackageHistory(package_id=package.id, status=package.status, action="Resultado de entrega", agent_name=current_user.name, description=description, metadata_json={**payload.model_dump(), "attempt_number": attempt_number}))
    db.add(models.Notification(package_id=package.id, user_id=package.customer_id, channel="in_app", message=f"Tu paquete {package.code} fue marcado como {package.status.lower()}.", sent=True))
    db.commit(); db.refresh(package)
    return package
