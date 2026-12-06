from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    subject: str = Field(min_length=4, max_length=160)
    message: str = Field(min_length=10, max_length=5000)


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    subject: str
    message: str
    status: Literal["open", "in_progress", "resolved"]
    admin_reply: str | None = None
    created_at: datetime
    updated_at: datetime


class AdminTicketResponse(TicketResponse):
    user_email: str


class TicketUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
    admin_reply: str | None = Field(default=None, max_length=5000)


class AdminUserResponse(BaseModel):
    id: str
    email: str
    role: Literal["user", "superadmin"]
    created_at: datetime


class RoleUpdate(BaseModel):
    role: Literal["user", "superadmin"]
