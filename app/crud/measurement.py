from sqlalchemy.orm import Session

from app.models.measurement import Measurement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.schemas.measurement import MeasurementCreate


def _item_owned(db: Session, order_item_id, user_id) -> bool:
    return db.query(OrderItem.id).join(Order, Order.id == OrderItem.order_id).filter(
        OrderItem.id == order_item_id, Order.user_id == user_id,
    ).first() is not None


def create_measurement(db: Session, measurement: MeasurementCreate, user_id):
    if not _item_owned(db, measurement.order_item_id, user_id):
        return None
    new_measurement = Measurement(
        label=measurement.label,
        value=measurement.value,
        order_item_id=measurement.order_item_id,
    )
    db.add(new_measurement)
    db.commit()
    db.refresh(new_measurement)
    return new_measurement


def get_measurements_by_item(db: Session, order_item_id, user_id):
    if not _item_owned(db, order_item_id, user_id):
        return None
    return db.query(Measurement).filter(Measurement.order_item_id == order_item_id).all()


def delete_measurement(db: Session, measurement_id, user_id):
    measurement = db.query(Measurement).join(OrderItem, OrderItem.id == Measurement.order_item_id).join(
        Order, Order.id == OrderItem.order_id,
    ).filter(Measurement.id == measurement_id, Order.user_id == user_id).first()
    if measurement:
        db.delete(measurement)
        db.commit()
    return measurement
