from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class MeasurementBase(BaseModel):
    label: str
    value: float

class OrderItemBase(BaseModel):
    cloth_type: str
    model_image: Optional[str]
    fabric_image: Optional[str]
    measurements: List[MeasurementBase] = []

class OrderCreate(BaseModel):
    client_name: str
    client_phone: str
    delivery_date: Optional[datetime]
    notes: Optional[str]
    order_items: List[OrderItemBase]

class OrderResponse(BaseModel):
    id: UUID
    status: str
    order_date: datetime
    delivery_date: Optional[datetime]
    notes: Optional[str]
    client_name: str
    client_phone: str
    order_items: List[OrderItemBase]

    class Config:
        orm_mode = True