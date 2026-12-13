from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.crud.sync import SyncConflict, export_orders, mark_orders_deleted, sync_orders
from app.schemas.sync import OrderDeleteRequest, OrderSyncCreate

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


@router.post("/orders/deleted")
def delete_orders_endpoint(request: OrderDeleteRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Commandes supprimées sur l'appareil : elles ne seront plus renvoyées par GET /sync/orders."""
    return {"deleted": mark_orders_deleted(db, request.ids, user.id)}


@router.get("/orders")
def get_synced_orders(
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Restauration sur un nouvel appareil : commandes complètes, page par page (suivre next_offset)."""
    return export_orders(db, user.id, limit, offset)
