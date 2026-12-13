from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud import order as crud
from app.auth import get_current_user
from app.models.order import OrderStatusEnum
from app.models.user import User

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/")
def create_order(
        client_name: str,
        client_phone: str,
        notes: str,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db)):

    return crud.create_order(db, client_name, client_phone, notes, user.id)


@router.get("/")
def get_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):

    return crud.get_orders(db, user.id)


@router.put("/{order_id}/status")
def update_status(order_id: UUID, status: OrderStatusEnum, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = crud.update_order_status(db, order_id, status, user.id)
    if order is None:
        raise HTTPException(404, "Commande introuvable.")
    return order
