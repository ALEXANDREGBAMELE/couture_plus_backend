from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models.support_ticket import SupportTicket
from app.models.user import User
from app.schemas.support import AdminTicketResponse, AdminUserResponse, RoleUpdate, TicketUpdate

router = APIRouter(prefix="/admin", tags=["superadmin"])


def require_superadmin(user: User = Depends(get_current_user)) -> User:
    if user.role != "superadmin":
        raise HTTPException(403, "Accès réservé au superadministrateur.")
    return user


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(_: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    return [AdminUserResponse(id=str(user.id), email=user.email, role=user.role, created_at=user.created_at)
            for user in db.query(User).order_by(User.created_at.desc()).all()]


@router.put("/users/{user_id}/role", response_model=AdminUserResponse)
def update_role(user_id: UUID, values: RoleUpdate, actor: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(404, "Compte introuvable.")
    if target.role == "superadmin" and values.role != "superadmin":
        admins_left = db.query(User).filter(User.role == "superadmin", User.id != target.id).count()
        if admins_left == 0:
            raise HTTPException(409, "Au moins un superadministrateur doit rester actif.")
    target.role = values.role
    db.commit()
    db.refresh(target)
    return AdminUserResponse(id=str(target.id), email=target.email, role=target.role, created_at=target.created_at)


@router.get("/support/tickets", response_model=list[AdminTicketResponse])
def list_all_tickets(_: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    rows = db.query(SupportTicket, User.email).join(User, User.id == SupportTicket.user_id).order_by(SupportTicket.updated_at.desc()).all()
    return [AdminTicketResponse(**{**ticket.__dict__, "id": str(ticket.id), "user_id": str(ticket.user_id), "user_email": email})
            for ticket, email in rows]


@router.put("/support/tickets/{ticket_id}", response_model=AdminTicketResponse)
def update_ticket(ticket_id: UUID, values: TicketUpdate, _: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(404, "Ticket introuvable.")
    ticket.status = values.status
    ticket.admin_reply = values.admin_reply.strip() if values.admin_reply else None
    db.commit()
    db.refresh(ticket)
    owner = db.query(User).filter(User.id == ticket.user_id).first()
    return AdminTicketResponse(**{**ticket.__dict__, "id": str(ticket.id), "user_id": str(ticket.user_id), "user_email": owner.email})
