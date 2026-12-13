from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.crud import measurement as crud
from app.database import get_db
from app.models.user import User
from app.schemas.measurement import MeasurementCreate, MeasurementResponse

router = APIRouter(prefix="/measurements", tags=["measurements"])

ITEM_NOT_FOUND = "Article introuvable."


@router.post("/", response_model=MeasurementResponse)
def create_measurement(measurement: MeasurementCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    created = crud.create_measurement(db, measurement, user.id)
    if created is None:
        raise HTTPException(404, ITEM_NOT_FOUND)
    return created


@router.get("/{order_item_id}", response_model=List[MeasurementResponse])
def get_measurements(order_item_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    measurements = crud.get_measurements_by_item(db, order_item_id, user.id)
    if measurements is None:
        raise HTTPException(404, ITEM_NOT_FOUND)
    return measurements


@router.delete("/{measurement_id}", response_model=MeasurementResponse)
def delete_measurement(measurement_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    measurement = crud.delete_measurement(db, measurement_id, user.id)
    if measurement is None:
        raise HTTPException(404, "Mesure introuvable.")
    return measurement
