from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.order import Order
from app.crud.sync import SyncConflict, sync_orders
from app.schemas.sync import OrderSyncCreate

router = APIRouter(prefix="/sync", tags=["sync"])

# L'app envoie des lots de 50 commandes ; la marge couvre d'anciennes versions.
MAX_ORDERS_PER_SYNC = 100


@router.post("/orders")
def sync_orders_endpoint(orders: list[OrderSyncCreate], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if len(orders) > MAX_ORDERS_PER_SYNC:
        raise HTTPException(413, f"Envoyez au plus {MAX_ORDERS_PER_SYNC} commandes par synchronisation.")
    try:
        return sync_orders(db, orders, user.id)
    except SyncConflict as error:
        db.rollback()
        raise HTTPException(409, str(error))


@router.get("/orders")
def get_synced_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Order).filter(Order.user_id == user.id, Order.deleted_at.is_(None)).all()
