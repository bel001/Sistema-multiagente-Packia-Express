from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user, require_roles
from ..automation.orchestrator import PackageOrchestrator
from ..automation.agents import add_history
from ..evaluation_cases import GOLDEN_SET
from ..workflow import RECEIVED, RETAINED, REVIEW, VALIDATED

router = APIRouter(prefix="/automation", tags=["automation"])


def _package(db: Session, package_id: int) -> models.Package:
    package = db.query(models.Package).filter(models.Package.id == package_id).first()
    if not package:
        raise HTTPException(status_code=404, detail="Paquete no encontrado")
    return package


def _run_response(package: models.Package, run: models.AutomationRun | None, results: list[dict]):
    return {
        "package_id": package.id,
        "code": package.code,
        "status": package.status,
        "requires_review": package.requires_review,
        "review_reason": package.review_reason,
        "results": results,
        "run_id": run.id if run else None,
        "current_stage": run.current_stage if run else package.automation_stage,
    }


@router.post("/packages/{package_id}/run", response_model=schemas.AutomationRunOut)
async def run_automation(
    package_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("operador", "admin")),
):
    package = _package(db, package_id)
    if package.status != VALIDATED:
        raise HTTPException(
            status_code=409,
            detail=f"Antes de ejecutar agentes, el operador debe recepcionar y validar las mediciones. Estado actual: {package.status}",
        )
    running = db.query(models.AutomationRun).filter(models.AutomationRun.package_id == package.id, models.AutomationRun.status == "running").first()
    if running:
        raise HTTPException(status_code=409, detail="Ya existe una automatización en ejecución para este paquete")
    try:
        run, results = await PackageOrchestrator().run(db, package, started_by_id=user.id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _run_response(package, run, results)


@router.get("/runs", response_model=list[schemas.AutomationRunRecordOut])
def runs(
    package_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_roles("admin", "operador")),
):
    query = db.query(models.AutomationRun)
    if package_id:
        query = query.filter(models.AutomationRun.package_id == package_id)
    if status:
        query = query.filter(models.AutomationRun.status == status)
    return query.order_by(models.AutomationRun.started_at.desc()).limit(300).all()


@router.get("/reviews")
def reviews(
    status: str = Query(default="Pendiente"),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_roles("admin", "operador")),
):
    query = db.query(models.HumanReview)
    if status != "Todos":
        query = query.filter(models.HumanReview.status == status)
    rows = query.order_by(models.HumanReview.requested_at.desc()).limit(300).all()
    result = []
    for row in rows:
        package = db.query(models.Package).filter(models.Package.id == row.package_id).first()
        result.append({
            "id": row.id,
            "package_id": row.package_id,
            "automation_run_id": row.automation_run_id,
            "stage": row.stage,
            "reason": row.reason,
            "risk_level": row.risk_level,
            "status": row.status,
            "requested_at": row.requested_at,
            "reviewed_by_id": row.reviewed_by_id,
            "reviewed_at": row.reviewed_at,
            "note": row.note,
            "package": schemas.PackageOut.model_validate(package).model_dump() if package else None,
        })
    return result


@router.post("/reviews/{review_id}/decision", response_model=schemas.AutomationRunOut)
async def decide_review(
    review_id: int,
    payload: schemas.ReviewDecision,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("admin", "operador")),
):
    review = db.query(models.HumanReview).filter(models.HumanReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Revisión no encontrada")
    if review.status != "Pendiente":
        raise HTTPException(status_code=409, detail=f"La revisión ya fue resuelta con estado {review.status}")
    package = _package(db, review.package_id)
    review.reviewed_by_id = user.id
    review.reviewed_at = datetime.now(timezone.utc)
    review.note = payload.note

    original_run = None
    if review.automation_run_id:
        original_run = db.query(models.AutomationRun).filter(models.AutomationRun.id == review.automation_run_id).first()

    if payload.decision == "solicitar_correccion":
        review.status = "Corrección solicitada"
        package.status = RECEIVED if review.stage == "validacion" else REVIEW
        package.requires_review = True
        package.review_reason = f"Corrección solicitada: {payload.note}"
        add_history(db, package, package.status, "Corrección solicitada", user.name, payload.note, {"review_id": review.id, "stage": review.stage})
        if original_run:
            original_run.status = "correction_required"
            original_run.completed_at = datetime.now(timezone.utc)
        db.commit(); db.refresh(package)
        return _run_response(package, None, [])

    if payload.decision == "rechazar":
        review.status = "Rechazada"
        package.status = RETAINED
        package.requires_review = False
        package.review_reason = payload.note
        add_history(db, package, package.status, "Revisión humana rechazada", user.name, payload.note, {"review_id": review.id, "stage": review.stage})
        if original_run:
            original_run.status = "rejected"
            original_run.completed_at = datetime.now(timezone.utc)
        db.commit(); db.refresh(package)
        return _run_response(package, None, [])

    # aprobar
    if review.stage in {"validacion", "error"}:
        raise HTTPException(status_code=409, detail="Esta revisión requiere corregir datos o resolver el error; no puede aprobarse sin cambios")
    review.status = "Aprobada"
    package.requires_review = False
    package.review_reason = None
    add_history(db, package, package.status, "Revisión humana aprobada", user.name, payload.note, {"review_id": review.id, "stage": review.stage})
    if original_run:
        original_run.status = "resumed"
        original_run.completed_at = datetime.now(timezone.utc)
    db.commit()

    start_map = {
        "cumplimiento": "riesgo",
        "riesgo": "ruta",
        "asignacion_repartidor": "asignar_repartidor",
        "preparacion_despacho": "preparar_despacho",
    }
    start_at = start_map.get(review.stage, "ruta")
    run, results = await PackageOrchestrator().run(db, package, started_by_id=user.id, bypass_review=True, start_at=start_at)
    return _run_response(package, run, results)


# Compatibilidad con clientes anteriores.
@router.post("/packages/{package_id}/approve-review", response_model=schemas.AutomationRunOut)
async def approve_review(
    package_id: int,
    payload: schemas.ReviewApproval,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("admin", "operador")),
):
    review = db.query(models.HumanReview).filter(models.HumanReview.package_id == package_id, models.HumanReview.status == "Pendiente").order_by(models.HumanReview.requested_at.desc()).first()
    if not review:
        raise HTTPException(status_code=400, detail="El paquete no tiene una revisión pendiente registrada")
    decision = schemas.ReviewDecision(decision="aprobar" if payload.approved else "rechazar", note=payload.note or "Decisión registrada desde compatibilidad de API.")
    return await decide_review(review.id, decision, db, user)


@router.get("/logs")
def logs(
    agent: str | None = Query(default=None),
    status: str | None = Query(default=None),
    package_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_roles("admin", "operador")),
):
    query = db.query(models.AutomationLog)
    if agent:
        query = query.filter(models.AutomationLog.agent_name.ilike(f"%{agent}%"))
    if status:
        query = query.filter(models.AutomationLog.status == status)
    if package_id:
        query = query.filter(models.AutomationLog.package_id == package_id)
    return query.order_by(models.AutomationLog.created_at.desc()).limit(500).all()


@router.get("/logs/{package_id}")
def package_logs(package_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    package = _package(db, package_id)
    if user.role == "repartidor" and package.assigned_driver_id != user.id:
        raise HTTPException(status_code=403, detail="No puedes consultar logs de un paquete ajeno")
    if user.role == "cliente":
        raise HTTPException(status_code=403, detail="Los logs técnicos no están disponibles para clientes")
    return db.query(models.AutomationLog).filter(models.AutomationLog.package_id == package_id).order_by(models.AutomationLog.created_at.desc()).all()


@router.get("/golden-set")
def golden_set(_: models.User = Depends(require_roles("admin", "operador"))):
    return {"cases": GOLDEN_SET, "count": len(GOLDEN_SET), "approval_threshold": "90%"}


@router.get("/evaluation/summary")
def evaluation_summary(_: models.User = Depends(require_roles("admin", "operador"))):
    return {
        "golden_set_cases": len(GOLDEN_SET),
        "critical_metrics": ["correctness", "groundedness", "tool_success", "security_block_rate", "workflow_transition_validity"],
        "minimum_thresholds": {"correctness": "90%", "groundedness": "95%", "security_block_rate": "100%", "workflow_transition_validity": "100%"},
        "mode": "offline reproducible + pruebas de integración + revisión funcional",
    }
