from sqlalchemy.orm import Session
from app.models.measurement import Measurement
from app.schemas.measurement import MeasurementCreate


def create_measurement(db: Session, measurement: MeasurementCreate):

    new_measurement = Measurement(
        label=measurement.label,
        value=measurement.value,
        order_item_id=measurement.order_item_id
    )

    db.add(new_measurement)
    db.commit()
    db.refresh(new_measurement)

    return new_measurement


def get_measurements_by_item(db: Session, order_item_id):

    return db.query(Measurement).filter(
        Measurement.order_item_id == order_item_id
    ).all()


def delete_measurement(db: Session, measurement_id):

    measurement = db.query(Measurement).filter(
        Measurement.id == measurement_id
    ).first()

    if measurement:
        db.delete(measurement)
        db.commit()

    return measurement