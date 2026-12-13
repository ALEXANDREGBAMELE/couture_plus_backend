from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.crud import notification as crud
from app.database import get_db
from app.models.user import User
from app.schemas.notification import NotificationCreate, NotificationResponse

router = APIRouter(prefix="/notifications", tags=["notifications"])

NOT_FOUND = "Notification introuvable."


@router.post("/", response_model=NotificationResponse)
def create_notification(notification: NotificationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    created = crud.create_notification(db, notification, user.id)
    if created is None:
        raise HTTPException(404, "Commande introuvable.")
    return created


@router.get("/", response_model=List[NotificationResponse])
def get_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return crud.get_notifications(db, user.id)


@router.put("/{notification_id}/read", response_model=NotificationResponse)
def mark_as_read(notification_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notification = crud.mark_notification_read(db, notification_id, user.id)
    if notification is None:
        raise HTTPException(404, NOT_FOUND)
    return notification


@router.delete("/{notification_id}", response_model=NotificationResponse)
def delete_notification(notification_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notification = crud.delete_notification(db, notification_id, user.id)
    if notification is None:
        raise HTTPException(404, NOT_FOUND)
    return notification
