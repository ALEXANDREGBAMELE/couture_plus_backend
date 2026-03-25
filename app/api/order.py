from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud import order as crud

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/")
def create_order(
        client_name: str,
        client_phone: str,
        notes: str,
        db: Session = Depends(get_db)):

    return crud.create_order(db, client_name, client_phone, notes)


@router.get("/")
def get_orders(db: Session = Depends(get_db)):

    return crud.get_orders(db)


@router.put("/{order_id}/status")
def update_status(order_id: str, status: str, db: Session = Depends(get_db)):

    return crud.update_order_status(db, order_id, status)