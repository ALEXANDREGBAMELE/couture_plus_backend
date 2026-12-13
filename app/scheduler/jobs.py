import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_

from app.database import SessionLocal
from app.models.notification import Notification
from app.models.order import Order, OrderStatusEnum

logger = logging.getLogger("uvicorn.error")


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def reminder_before_delivery():
    """Un rappel par commande et par date de livraison, la veille de celle-ci.

    `last_reminder_date` mémorise la date de livraison déjà rappelée : si la date
    change (resynchronisation), un nouveau rappel sera créé pour la nouvelle date.
    """
    db = SessionLocal()
    try:
        now = _utcnow()
        orders = db.query(Order).filter(
            Order.deleted_at.is_(None),
            Order.status != OrderStatusEnum.delivered,
            Order.delivery_date.isnot(None),
            Order.delivery_date >= now,
            Order.delivery_date <= now + timedelta(days=1),
            or_(Order.last_reminder_date.is_(None), Order.last_reminder_date != Order.delivery_date),
        ).all()
        for order in orders:
            db.add(Notification(
                order_id=order.id,
                title="Rappel livraison",
                description="La commande doit être livrée demain",
            ))
            order.last_reminder_date = order.delivery_date
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("reminder_before_delivery failed")
    finally:
        db.close()


def reminder_not_collected():
    """Un seul rappel par commande livrée depuis plus de 3 jours (`reminder_sent`)."""
    db = SessionLocal()
    try:
        orders = db.query(Order).filter(
            Order.deleted_at.is_(None),
            Order.status == OrderStatusEnum.delivered,
            Order.delivery_date <= _utcnow() - timedelta(days=3),
            or_(Order.reminder_sent.is_(None), Order.reminder_sent.is_(False)),
        ).all()
        for order in orders:
            db.add(Notification(
                order_id=order.id,
                title="Commande non récupérée",
                description="Le client n'a pas récupéré son vêtement",
            ))
            order.reminder_sent = True
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("reminder_not_collected failed")
    finally:
        db.close()
