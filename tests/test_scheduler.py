import uuid
from datetime import datetime, timedelta, timezone

from app.database import SessionLocal
from app.models.notification import Notification
from app.scheduler import jobs
from tests.conftest import order_payload


def notification_count(order_id):
    with SessionLocal() as db:
        return db.query(Notification).filter(Notification.order_id == uuid.UUID(order_id)).count()


def run_jobs(times=3):
    for _ in range(times):
        jobs.reminder_before_delivery()
        jobs.reminder_not_collected()


def test_reminders_are_created_once(client, account):
    soon = (datetime.now(timezone.utc) + timedelta(hours=20)).isoformat()
    upcoming, old, delivered = order_payload(delivery_date=soon), order_payload(delivery_date="2025-01-01T00:00:00Z"), \
        order_payload(delivery_date="2025-01-01T00:00:00Z", status="delivered")
    client.post("/sync/orders", headers=account, json=[upcoming, old, delivered])
    run_jobs()
    assert notification_count(upcoming["id"]) == 1
    assert notification_count(old["id"]) == 0
    assert notification_count(delivered["id"]) == 1


def test_new_delivery_date_gets_a_new_reminder(client, account):
    order = order_payload(delivery_date=(datetime.now(timezone.utc) + timedelta(hours=10)).isoformat())
    client.post("/sync/orders", headers=account, json=[order])
    run_jobs(1)
    order["deliveryDate"] = (datetime.now(timezone.utc) + timedelta(hours=22)).isoformat()
    client.post("/sync/orders", headers=account, json=[order])
    run_jobs()
    assert notification_count(order["id"]) == 2


def test_deleted_orders_get_no_reminder(client, account):
    order = order_payload(delivery_date=(datetime.now(timezone.utc) + timedelta(hours=5)).isoformat())
    client.post("/sync/orders", headers=account, json=[order])
    client.post("/sync/orders/deleted", headers=account, json={"ids": [order["id"]]})
    run_jobs()
    assert notification_count(order["id"]) == 0
