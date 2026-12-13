from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.order import Order
from app.schemas.notification import NotificationCreate


def _owned(db: Session, user_id):
    return db.query(Notification).join(Order, Order.id == Notification.order_id).filter(Order.user_id == user_id)


def create_notification(db: Session, notification: NotificationCreate, user_id):
    order = db.query(Order.id).filter(Order.id == notification.order_id, Order.user_id == user_id).first()
    if order is None:
        return None
    new_notification = Notification(
        order_id=notification.order_id,
        title=notification.title,
        description=notification.description,
    )
    db.add(new_notification)
    db.commit()
    db.refresh(new_notification)
    return new_notification


def get_notifications(db: Session, user_id):
    return _owned(db, user_id).order_by(Notification.date.desc()).all()


def mark_notification_read(db: Session, notification_id, user_id):
    notification = _owned(db, user_id).filter(Notification.id == notification_id).first()
    if notification:
        notification.read = True
        db.commit()
        db.refresh(notification)
    return notification


def delete_notification(db: Session, notification_id, user_id):
    notification = _owned(db, user_id).filter(Notification.id == notification_id).first()
    if notification:
        db.delete(notification)
        db.commit()
    return notification
