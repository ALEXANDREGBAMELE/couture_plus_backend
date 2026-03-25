from pydantic import BaseModel
from uuid import UUID


class MeasurementBase(BaseModel):

    label: str
    value: float


class MeasurementCreate(MeasurementBase):

    order_item_id: UUID


class MeasurementResponse(MeasurementBase):

    id: UUID
    order_item_id: UUID

    class Config:
        from_attributes = True