from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.sync import OrderSyncCreate
from app.crud.sync import sync_orders

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/orders")
def sync_orders_endpoint(
    orders: list[OrderSyncCreate],
    db: Session = Depends(get_db)
):
    return sync_orders(db, orders)