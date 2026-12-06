from pydantic import BaseModel
from uuid import UUID
from typing import List, Optional
from datetime import datetime
from app.models.order import OrderStatusEnum


class MeasurementCreate(BaseModel):
    id: UUID
    label: str
    value: float


class OrderItemCreate(BaseModel):
    id: UUID
    clothType: str
    modelImage: Optional[str]
    fabricImage: Optional[str]
    status: OrderStatusEnum = OrderStatusEnum.new
    deliveryDate: Optional[datetime] = None
    measurements: List[MeasurementCreate]


class ClientCreate(BaseModel):
    id: UUID
    name: str
    phone: Optional[str]
    email: Optional[str] = None


class OrderSyncCreate(BaseModel):
    id: UUID
    client: ClientCreate
    deliveryDate: Optional[datetime]
    notes: Optional[str]
    status: OrderStatusEnum
    orderDate: datetime
    orderItems: List[OrderItemCreate]