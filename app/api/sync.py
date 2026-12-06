from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.client import Client
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.measurement import Measurement
from app.crud.sync import sync_orders
from app.schemas.sync import OrderSyncCreate

router = APIRouter(prefix="/sync", tags=["sync"])

@router.post("/orders")
def sync_orders_endpoint(orders: list[OrderSyncCreate], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return sync_orders(db, orders, user.id)

@router.get("/orders")
def get_synced_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Order).filter(Order.user_id == user.id, Order.deleted_at.is_(None)).all()
