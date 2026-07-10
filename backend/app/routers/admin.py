from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from .. import models, schemas
from ..auth import require_roles
from ..services.llm_gateway import provider_status

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    total = db.query(models.Package).count()
    delivered = db.query(models.Package).filter(models.Package.status == "Entregado").count()
    in_route = db.query(models.Package).filter(models.Package.status == "En ruta").count()
    pending_review = db.query(models.Package).filter(models.Package.status == "Requiere revisión").count()
    failed = db.query(models.Package).filter(models.Package.status == "No entregado").count()
    pending_payment = db.query(models.Package).filter(models.Package.payment_status == "Pendiente de pago").count()
    paid_shipments = db.query(models.Package).filter(models.Package.payment_status == "Pagado").count()
    collected_pen = db.query(func.sum(models.Payment.amount_pen)).filter(models.Payment.status == "Aprobado").scalar() or 0
    registered = db.query(models.Package).filter(models.Package.status == "Registrado").count()
    warehouse = db.query(models.Package).filter(models.Package.status == "Recibido en almacén").count()
    users = db.query(models.User).count()
    notifications = db.query(models.Notification).count()
    logs = db.query(models.AutomationLog).count()
    runs = db.query(models.AutomationRun).count()
    paused_runs = db.query(models.AutomationRun).filter(models.AutomationRun.status == "paused").count()
    reviews = db.query(models.HumanReview).filter(models.HumanReview.status == "Pendiente").count()
    delivery_attempts = db.query(models.DeliveryAttempt).count()
    open_tickets = db.query(models.SupportTicket).filter(models.SupportTicket.status.in_(["Abierto", "En revisión"])).count()
    automated_packages = db.query(models.AutomationLog.package_id).filter(models.AutomationLog.package_id.isnot(None)).distinct().count()
    by_status = db.query(models.Package.status, func.count(models.Package.id)).group_by(models.Package.status).all()
    by_agent = db.query(models.AutomationLog.agent_name, func.count(models.AutomationLog.id)).group_by(models.AutomationLog.agent_name).all()
    by_role = db.query(models.User.role, func.count(models.User.id)).group_by(models.User.role).all()
    avg_duration = db.query(func.avg(models.AutomationLog.duration_ms)).scalar() or 0
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    daily_deliveries = (
        db.query(func.date(models.PackageHistory.created_at), func.count(models.PackageHistory.id))
        .filter(models.PackageHistory.status == "Entregado", models.PackageHistory.created_at >= seven_days_ago)
        .group_by(func.date(models.PackageHistory.created_at)).order_by(func.date(models.PackageHistory.created_at)).all()
    )
    return {
        "total_packages": total,
        "delivered": delivered,
        "in_route": in_route,
        "pending_review": pending_review,
        "failed": failed,
        "pending_payment": pending_payment,
        "paid_shipments": paid_shipments,
        "collected_pen": round(float(collected_pen), 2),
        "registered": registered,
        "warehouse": warehouse,
        "users": users,
        "notifications": notifications,
        "automation_logs": logs,
        "automation_runs": runs,
        "paused_runs": paused_runs,
        "human_reviews": reviews,
        "delivery_attempts": delivery_attempts,
        "open_tickets": open_tickets,
        "automation_rate": round((automated_packages / total) * 100, 1) if total else 0,
        "delivery_rate": round((delivered / total) * 100, 1) if total else 0,
        "avg_agent_duration_ms": round(float(avg_duration), 1),
        "by_status": [{"status": s, "count": c} for s, c in by_status],
        "by_agent": [{"agent": a, "count": c} for a, c in by_agent],
        "by_role": [{"role": r, "count": c} for r, c in by_role],
        "daily_deliveries": [{"date": str(d), "count": c} for d, c in daily_deliveries],
    }


@router.get("/users")
def users(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    return db.query(models.User).order_by(models.User.created_at.desc()).all()


@router.put("/users/{user_id}")
def update_user(user_id: int, payload: schemas.UserAdminUpdate, db: Session = Depends(get_db), current_admin: models.User = Depends(require_roles("admin"))):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if user.id == current_admin.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="No puedes desactivar tu propia cuenta")
    if payload.role is not None:
        if payload.role not in {"cliente", "operador", "repartidor", "admin"}:
            raise HTTPException(status_code=400, detail="Rol no permitido")
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.name is not None:
        user.name = payload.name
    if payload.phone is not None:
        user.phone = payload.phone
    db.commit(); db.refresh(user)
    return user


@router.get("/packages")
def packages(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    return db.query(models.Package).order_by(models.Package.created_at.desc()).limit(500).all()


@router.get("/metrics")
def metrics(db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin"))):
    return dashboard(db, user)


@router.get("/drivers")
def drivers(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin", "operador"))):
    rows = db.query(models.User).filter(models.User.role == "repartidor", models.User.is_active == True).order_by(models.User.name).all()
    result = []
    for driver in rows:
        active = db.query(models.Package).filter(
            models.Package.assigned_driver_id == driver.id,
            models.Package.status.in_(["Asignado a repartidor", "Listo para despacho", "En ruta", "No entregado"]),
        ).count()
        result.append({"id": driver.id, "name": driver.name, "email": driver.email, "phone": driver.phone, "active_load": active})
    return result


@router.get("/conversations")
def conversations(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    rows = db.query(models.ChatConversation).order_by(models.ChatConversation.created_at.desc()).limit(200).all()
    return [
        {
            "id": row.id, "user_id": row.user_id, "title": row.title, "created_at": row.created_at,
            "messages": db.query(models.ChatMessage).filter(models.ChatMessage.conversation_id == row.id).count()
        }
        for row in rows
    ]


@router.get("/conversations/{conversation_id}")
def conversation_messages(conversation_id: int, db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    return db.query(models.ChatMessage).filter(models.ChatMessage.conversation_id == conversation_id).order_by(models.ChatMessage.created_at).all()


@router.get("/audit")
def audit(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    history = db.query(models.PackageHistory).order_by(models.PackageHistory.created_at.desc()).limit(250).all()
    return history


@router.get("/roi")
def roi(_: models.User = Depends(require_roles("admin"))):
    return {
        "baseline": [
            {"indicator": "Atención al cliente", "before": "8 h/día", "after": "24/7", "impact": "Continuidad del servicio"},
            {"indicator": "Clasificación", "before": "3-5 min", "after": "< 5 s", "impact": "Reducción de tiempo operativo"},
            {"indicator": "Optimización de ruta", "before": "Criterio manual", "after": "OSRM + fallback", "impact": "Rutas consistentes"},
            {"indicator": "Notificaciones", "before": "Manual", "after": "Automática", "impact": "Menos omisiones"},
            {"indicator": "Trazabilidad", "before": "Excel/papel", "after": "Historial y logs", "impact": "Auditoría completa"},
        ],
        "assumptions": {"monthly_shipments": 2400, "minutes_saved_per_shipment": 12, "hour_cost_pen": 12.5, "monthly_platform_cost_pen": 0},
        "estimated_monthly_savings_pen": 6000,
        "estimated_roi_percent": 100,
        "note": "Estimación académica basada en ahorro de tiempo. Debe calibrarse con datos reales de la empresa.",
    }


@router.get("/security")
def security_summary(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    blocked_like = db.query(models.ChatMessage).filter(models.ChatMessage.intent == "seguridad_prompt_injection").count()
    llm_total = db.query(models.LLMCallLog).count()
    llm_failed = db.query(models.LLMCallLog).filter(models.LLMCallLog.success == False).count()
    llm_fallbacks = db.query(models.LLMCallLog).filter(models.LLMCallLog.fallback_used == True, models.LLMCallLog.success == True).count()
    return {
        "rbac": True,
        "jwt": True,
        "password_hashing": True,
        "public_tracking_limited": True,
        "chat_rate_limit": True,
        "prompt_injection_guard": True,
        "blocked_injection_messages": blocked_like,
        "llm_calls": llm_total,
        "llm_failed_calls": llm_failed,
        "llm_successful_fallbacks": llm_fallbacks,
        "llm_gateway": provider_status(),
        "recommendations": ["Rotar JWT_SECRET en producción", "Usar HTTPS", "Configurar CORS solo para el dominio desplegado", "Guardar las API keys solo en el backend", "Revisar cuentas inactivas periódicamente"],
    }

DEFAULT_OPERATION_SETTINGS = {
    "max_weight_kg": 25,
    "small_volume_cm3": 5000,
    "medium_volume_cm3": 20000,
    "urgent_surcharge_percent": 35,
    "volumetric_divisor": 5000,
    "base_fee_pen": 8.50,
    "per_billable_kg_pen": 2.20,
    "per_km_pen": 0.045,
    "fragile_handling_pen": 8.00,
    "technology_handling_pen": 5.00,
    "human_review_enabled": True,
    "automatic_notifications_enabled": True,
    "max_delivery_attempts": 3,
}

@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    row = db.query(models.SystemSetting).filter(models.SystemSetting.key == "operation").first()
    return row.value_json if row else DEFAULT_OPERATION_SETTINGS


@router.put("/settings")
def update_settings(payload: schemas.SystemSettingsUpdate, db: Session = Depends(get_db), _: models.User = Depends(require_roles("admin"))):
    row = db.query(models.SystemSetting).filter(models.SystemSetting.key == "operation").first()
    if not row:
        row = models.SystemSetting(key="operation", value_json=payload.model_dump())
        db.add(row)
    else:
        row.value_json = payload.model_dump()
    db.commit(); db.refresh(row)
    return row.value_json


@router.get("/llm-logs")
def llm_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_roles("admin")),
):
    limit = max(1, min(limit, 500))
    return db.query(models.LLMCallLog).order_by(models.LLMCallLog.created_at.desc()).limit(limit).all()


@router.get("/llm-status")
def llm_status(_: models.User = Depends(require_roles("admin"))):
    return provider_status()
