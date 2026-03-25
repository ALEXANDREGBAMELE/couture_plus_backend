from sqlalchemy.orm import Session
from app.models.order import Order
from app.models.client import Client
from datetime import datetime


def create_order(db: Session, client_name, client_phone, notes):

    client = Client(
        name=client_name,
        phone=client_phone
    )

    db.add(client)
    db.commit()
    db.refresh(client)

    order = Order(
        client_id=client.id,
        notes=notes
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return order


def get_orders(db: Session):

    return db.query(Order).all()


def update_order_status(db: Session, order_id, status):

    order = db.query(Order).filter(Order.id == order_id).first()

    order.status = status

    db.commit()

    return order