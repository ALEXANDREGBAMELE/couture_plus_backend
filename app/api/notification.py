from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.crud import notification as crud
from app.schemas.notification import NotificationCreate, NotificationResponse


router = APIRouter(
    prefix="/notifications",
    tags=["notifications"]
)


@router.post("/", response_model=NotificationResponse)
def create_notification(
        notification: NotificationCreate,
        db: Session = Depends(get_db)):

    return crud.create_notification(db, notification)


@router.get("/", response_model=List[NotificationResponse])
def get_notifications(db: Session = Depends(get_db)):

    return crud.get_notifications(db)


@router.put("/{notification_id}/read")
def mark_as_read(notification_id: str, db: Session = Depends(get_db)):

    return crud.mark_notification_read(db, notification_id)


@router.delete("/{notification_id}")
def delete_notification(notification_id: str, db: Session = Depends(get_db)):

    return crud.delete_notification(db, notification_id)