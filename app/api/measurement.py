from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud import measurement as crud
from app.schemas.measurement import MeasurementCreate

router = APIRouter(
    prefix="/measurements",
    tags=["measurements"]
)


@router.post("/")
def create_measurement(
    measurement: MeasurementCreate,
    db: Session = Depends(get_db)
):

    return crud.create_measurement(db, measurement)


@router.get("/{order_item_id}")
def get_measurements(
    order_item_id: str,
    db: Session = Depends(get_db)
):

    return crud.get_measurements_by_item(db, order_item_id)


@router.delete("/{measurement_id}")
def delete_measurement(
    measurement_id: str,
    db: Session = Depends(get_db)
):

    return crud.delete_measurement(db, measurement_id)