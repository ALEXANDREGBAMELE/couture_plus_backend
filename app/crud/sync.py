from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.measurement import Measurement
from app.models.order import Order
from app.models.order_item import OrderItem


class SyncConflict(Exception):
    """Une entité du lot appartient déjà à un autre atelier."""


def naive_utc(value):
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _check_ownership(db: Session, orders, user_id):
    """Refuse le lot si un id (commande, client, article, mesure) appartient à un autre compte.

    Sans cette vérification, db.merge réécrirait l'entité d'un autre atelier
    (par exemple en déplaçant son article dans la commande de l'appelant).
    """
    order_ids = {order.id for order in orders}
    client_ids = {order.client.id for order in orders}
    item_ids = {item.id for order in orders for item in order.orderItems}
    measurement_ids = {m.id for order in orders for item in order.orderItems for m in item.measurements}

    if order_ids and db.query(Order.id).filter(Order.id.in_(order_ids), Order.user_id.is_distinct_from(user_id)).first():
        raise SyncConflict("Commande déjà associée à un autre atelier.")
    if client_ids and db.query(Client.id).filter(Client.id.in_(client_ids), Client.user_id.is_distinct_from(user_id)).first():
        raise SyncConflict("Client déjà associé à un autre atelier.")
    if item_ids and db.query(OrderItem.id).join(Order, Order.id == OrderItem.order_id).filter(
        OrderItem.id.in_(item_ids), Order.user_id.is_distinct_from(user_id),
    ).first():
        raise SyncConflict("Article déjà associé à un autre atelier.")
    if measurement_ids and db.query(Measurement.id).join(OrderItem, OrderItem.id == Measurement.order_item_id).join(
        Order, Order.id == OrderItem.order_id,
    ).filter(Measurement.id.in_(measurement_ids), Order.user_id.is_distinct_from(user_id)).first():
        raise SyncConflict("Mesure déjà associée à un autre atelier.")


def sync_orders(db: Session, orders, user_id):
    _check_ownership(db, orders, user_id)

    for order in orders:
        db.merge(Client(
            id=order.client.id,
            name=order.client.name,
            phone=order.client.phone,
            email=order.client.email,
            user_id=user_id,
            synced=True,
        ))
        db.flush()
        db.merge(Order(
            id=order.id,
            client_id=order.client.id,
            order_date=naive_utc(order.orderDate),
            delivery_date=naive_utc(order.deliveryDate),
            notes=order.notes,
            status=order.status,
            user_id=user_id,
            synced=True,
            updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
        ))
        db.flush()

        item_ids = [item.id for item in order.orderItems]
        obsolete_items = db.query(OrderItem).filter(
            OrderItem.order_id == order.id,
            OrderItem.id.not_in(item_ids),
        )
        obsolete_ids = obsolete_items.with_entities(OrderItem.id)
        db.query(Measurement).filter(
            Measurement.order_item_id.in_(obsolete_ids.statement)
        ).delete(synchronize_session=False)
        obsolete_items.delete(synchronize_session=False)

        for item in order.orderItems:
            db.merge(OrderItem(
                id=item.id,
                order_id=order.id,
                cloth_type=item.clothType,
                model_image=item.modelImage,
                fabric_image=item.fabricImage,
                status=item.status.value,
                delivery_date=naive_utc(item.deliveryDate),
            ))
            db.flush()
            db.query(Measurement).filter(
                Measurement.order_item_id == item.id,
                Measurement.id.not_in([measurement.id for measurement in item.measurements]),
            ).delete(synchronize_session=False)
            for measurement in item.measurements:
                db.merge(Measurement(
                    id=measurement.id,
                    order_item_id=item.id,
                    label=measurement.label,
                    value=measurement.value,
                ))
        db.flush()

    db.commit()
    return {"synced": len(orders)}


def mark_orders_deleted(db: Session, order_ids, user_id) -> int:
    """Marque comme supprimées les commandes du compte (les ids inconnus ou d'un autre compte sont ignorés)."""
    if not order_ids:
        return 0
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    count = db.query(Order).filter(
        Order.id.in_(set(order_ids)),
        Order.user_id == user_id,
        Order.deleted_at.is_(None),
    ).update({Order.deleted_at: now, Order.updated_at: now}, synchronize_session=False)
    db.commit()
    return count


def _iso(value):
    """Même format que Date.toISOString() côté application (UTC, millisecondes, suffixe Z)."""
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def export_orders(db: Session, user_id, limit: int, offset: int):
    """Commandes non supprimées du compte, complètes, dans le format envoyé par l'application."""
    rows = db.query(Order, Client).join(Client, Client.id == Order.client_id).filter(
        Order.user_id == user_id,
        Order.deleted_at.is_(None),
    ).order_by(Order.order_date, Order.id).offset(offset).limit(limit + 1).all()
    has_more = len(rows) > limit
    rows = rows[:limit]
    order_ids = [order.id for order, _ in rows]

    items_by_order = {}
    measurements_by_item = {}
    if order_ids:
        items = db.query(OrderItem).filter(OrderItem.order_id.in_(order_ids)).order_by(OrderItem.order_id).all()
        item_ids = [item.id for item in items]
        if item_ids:
            for measurement in db.query(Measurement).filter(Measurement.order_item_id.in_(item_ids)).all():
                measurements_by_item.setdefault(measurement.order_item_id, []).append({
                    "id": str(measurement.id),
                    "label": measurement.label,
                    "value": measurement.value,
                })
        for item in items:
            items_by_order.setdefault(item.order_id, []).append({
                "id": str(item.id),
                "clothType": item.cloth_type,
                "status": item.status or "new",
                "deliveryDate": _iso(item.delivery_date),
                "measurements": measurements_by_item.get(item.id, []),
            })

    orders = [{
        "id": str(order.id),
        "orderDate": _iso(order.order_date),
        "deliveryDate": _iso(order.delivery_date),
        "notes": order.notes,
        "status": order.status.value if hasattr(order.status, "value") else order.status,
        "client": {
            "id": str(client.id),
            "name": client.name,
            "phone": client.phone,
            "email": client.email,
        },
        "orderItems": items_by_order.get(order.id, []),
    } for order, client in rows]
    return {"orders": orders, "next_offset": offset + limit if has_more else None}
