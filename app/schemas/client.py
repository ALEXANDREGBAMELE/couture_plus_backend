from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class ClientBase(BaseModel):

    name: str
    phone: str


class ClientCreate(ClientBase):

    pass


class ClientResponse(ClientBase):

    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True