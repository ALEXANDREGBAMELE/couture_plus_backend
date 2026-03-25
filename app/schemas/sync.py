from pydantic import BaseModel
from uuid import UUID
from typing import List, Optional
from datetime import datetime


class MeasurementCreate(BaseModel):
    label: str
    value: float


class OrderItemCreate(BaseModel):
    clothType: str
    modelImage: Optional[str]
    fabricImage: Optional[str]
    measurements: List[MeasurementCreate]


class ClientCreate(BaseModel):
    name: str
    phone: Optional[str]


class OrderSyncCreate(BaseModel):
    client: ClientCreate
    deliveryDate: datetime
    notes: Optional[str]
    status: str
    orderDate: datetime
    orderItems: List[OrderItemCreate]