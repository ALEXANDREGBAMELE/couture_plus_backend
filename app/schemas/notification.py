from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class NotificationBase(BaseModel):

    title: str
    description: Optional[str]


class NotificationCreate(NotificationBase):

    order_id: UUID


class NotificationResponse(NotificationBase):

    id: UUID
    order_id: UUID
    date: datetime
    read: bool

    class Config:
        from_attributes = True