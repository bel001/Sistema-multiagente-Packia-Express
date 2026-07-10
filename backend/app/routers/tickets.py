from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user, require_roles

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("")
def create_ticket(payload: schemas.TicketCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    if payload.package_id:
        package = db.query(models.Package).filter(models.Package.id == payload.package_id).first()
        if not package:
            raise HTTPException(status_code=404, detail="Paquete no encontrado")
        if current_user.role == "cliente" and package.customer_id != current_user.id:
            raise HTTPException(status_code=403, detail="No puedes crear un reclamo para un paquete ajeno")
    ticket = models.SupportTicket(user_id=current_user.id, package_id=payload.package_id, reason=payload.reason, description=payload.description)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("/my")
def my_tickets(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.SupportTicket).filter(models.SupportTicket.user_id == current_user.id).order_by(models.SupportTicket.created_at.desc()).all()


@router.get("/operational")
def operational_tickets(db: Session = Depends(get_db), _: models.User = Depends(require_roles("operador", "admin"))):
    return db.query(models.SupportTicket).order_by(models.SupportTicket.created_at.desc()).limit(200).all()


@router.put("/{ticket_id}")
def update_ticket(ticket_id: int, payload: schemas.TicketStatusUpdate, db: Session = Depends(get_db), _: models.User = Depends(require_roles("operador", "admin"))):
    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    if payload.status not in {"Abierto", "En revisión", "Resuelto", "Cerrado"}:
        raise HTTPException(status_code=400, detail="Estado de ticket no permitido")
    ticket.status = payload.status
    db.commit()
    db.refresh(ticket)
    return ticket
