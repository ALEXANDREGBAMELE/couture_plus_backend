from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models.support_ticket import SupportTicket
from app.models.user import User
from app.schemas.support import TicketCreate, TicketResponse

router = APIRouter(prefix="/support/tickets", tags=["support"])


def serialize(ticket: SupportTicket) -> TicketResponse:
    return TicketResponse(**{**ticket.__dict__, "id": str(ticket.id), "user_id": str(ticket.user_id)})


@router.post("", response_model=TicketResponse, status_code=201)
def create_ticket(values: TicketCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket = SupportTicket(user_id=user.id, subject=values.subject.strip(), message=values.message.strip())
    if len(ticket.subject) < 4 or len(ticket.message) < 10:
        raise HTTPException(422, "Le sujet ou le message est trop court.")
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return serialize(ticket)


@router.get("", response_model=list[TicketResponse])
def list_my_tickets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tickets = db.query(SupportTicket).filter(SupportTicket.user_id == user.id).order_by(SupportTicket.updated_at.desc()).all()
    return [serialize(ticket) for ticket in tickets]
