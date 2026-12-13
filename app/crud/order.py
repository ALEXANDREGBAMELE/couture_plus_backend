from sqlalchemy.orm import Session
from app.models.order import Order
from app.models.client import Client
from datetime import datetime


def create_order(db: Session, client_name, client_phone, notes, user_id):

    client = Client(
        name=client_name,
        phone=client_phone,
        user_id=user_id
    )

    db.add(client)
    db.commit()
    db.refresh(client)

    order = Order(
        client_id=client.id,
        notes=notes,
        user_id=user_id
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return order


def get_orders(db: Session, user_id):

    return db.query(Order).filter(Order.user_id == user_id, Order.deleted_at.is_(None)).all()


def update_order_status(db: Session, order_id, status, user_id):

    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user_id, Order.deleted_at.is_(None)).first()

    if order is None:
        return None

    order.status = status
    order.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(order)

    return order
