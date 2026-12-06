from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.measurement import Measurement
from app.models.order import Order
from app.models.order_item import OrderItem


def naive_utc(value):
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def sync_orders(db: Session, orders, user_id):
    for order in orders:
        existing_order = db.query(Order).filter(Order.id == order.id).first()
        existing_client = db.query(Client).filter(Client.id == order.client.id).first()
        if existing_order and existing_order.user_id != user_id:
            raise ValueError("Commande d?j? associ?e ? un autre atelier.")
        if existing_client and existing_client.user_id != user_id:
            raise ValueError("Client d?j? associ? ? un autre atelier.")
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
