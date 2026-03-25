from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models.order import Order
from app.models.notification import Notification


def reminder_before_delivery():

    db: Session = SessionLocal()

    tomorrow = datetime.utcnow() + timedelta(days=1)

    orders = db.query(Order).filter(
        Order.delivery_date <= tomorrow,
        Order.status != "delivered"
    ).all()

    for order in orders:

        notification = Notification(
            order_id=order.id,
            title="Rappel livraison",
            description="La commande doit être livrée demain"
        )

        db.add(notification)

    db.commit()
    db.close()


def reminder_not_collected():

    db: Session = SessionLocal()

    three_days = datetime.utcnow() - timedelta(days=3)

    orders = db.query(Order).filter(
        Order.status == "delivered",
        Order.delivery_date <= three_days
    ).all()

    for order in orders:

        notification = Notification(
            order_id=order.id,
            title="Commande non récupérée",
            description="Le client n'a pas récupéré son vêtement"
        )

        db.add(notification)

    db.commit()
    db.close()