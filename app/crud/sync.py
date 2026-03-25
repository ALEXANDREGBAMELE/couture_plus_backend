from sqlalchemy.orm import Session
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.measurement import Measurement
from app.models.client import Client


def sync_orders(db: Session, orders):

    created_orders = []

    for order in orders:

        client = Client(
            name=order.client.name,
            phone=order.client.phone
        )

        db.add(client)
        db.flush()

        new_order = Order(
            client_id=client.id,
            delivery_date=order.deliveryDate,
            notes=order.notes,
            status=order.status
        )

        db.add(new_order)
        db.flush()

        for item in order.orderItems:

            new_item = OrderItem(
                cloth_type=item.clothType,
                model_image=item.modelImage,
                fabric_image=item.fabricImage,
                order_id=new_order.id
            )

            db.add(new_item)
            db.flush()

            for m in item.measurements:

                measurement = Measurement(
                    label=m.label,
                    value=m.value,
                    order_item_id=new_item.id
                )

                db.add(measurement)

        created_orders.append(new_order)

    db.commit()

    return {"synced": len(created_orders)}