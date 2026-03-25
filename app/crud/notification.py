from sqlalchemy.orm import Session
from app.models.notification import Notification
from app.schemas.notification import NotificationCreate


def create_notification(db: Session, notification: NotificationCreate):

    new_notification = Notification(
        order_id=notification.order_id,
        title=notification.title,
        description=notification.description
    )

    db.add(new_notification)
    db.commit()
    db.refresh(new_notification)

    return new_notification


def get_notifications(db: Session):

    return db.query(Notification).order_by(
        Notification.date.desc()
    ).all()


def mark_notification_read(db: Session, notification_id):

    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()

    if notification:
        notification.read = True
        db.commit()
        db.refresh(notification)

    return notification


def delete_notification(db: Session, notification_id):

    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()

    if notification:
        db.delete(notification)
        db.commit()

    return notification