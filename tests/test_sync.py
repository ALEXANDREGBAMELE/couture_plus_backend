import uuid

from tests.conftest import item_payload, order_payload


def test_sync_is_idempotent_and_replaces_items(client, account):
    order_id, keep_id = str(uuid.uuid4()), str(uuid.uuid4())
    first = order_payload(order_id, items=[item_payload(keep_id), item_payload(cloth_type="Jupe")])
    assert client.post("/sync/orders", headers=account, json=[first]).json() == {"synced": 1}
    assert client.post("/sync/orders", headers=account, json=[first]).status_code == 200

    second = order_payload(order_id, first["client"]["id"], items=[item_payload(keep_id, cloth_type="Robe longue", value=95)])
    client.post("/sync/orders", headers=account, json=[second])
    [order] = client.get("/sync/orders", headers=account).json()["orders"]
    assert [(i["id"], i["clothType"]) for i in order["orderItems"]] == [(keep_id, "Robe longue")]
    assert [m["value"] for m in order["orderItems"][0]["measurements"]] == [95]


def test_export_uses_app_format(client, account):
    payload = order_payload(delivery_date="2026-03-01T10:00:00.123Z", items=[item_payload()])
    client.post("/sync/orders", headers=account, json=[payload])
    [order] = client.get("/sync/orders", headers=account).json()["orders"]
    assert order["id"] == payload["id"]
    assert order["orderDate"] == "2026-01-01T09:00:00.000Z"
    assert order["deliveryDate"] == "2026-03-01T10:00:00.123Z"
    assert order["client"] == {**payload["client"], "email": None}
    assert order["notes"] == "note" and order["status"] == "new"
    assert order["orderItems"][0]["status"] == "new"


def test_export_is_paginated(client, account):
    client.post("/sync/orders", headers=account, json=[order_payload() for _ in range(5)])
    page1 = client.get("/sync/orders?limit=2", headers=account).json()
    page2 = client.get(f"/sync/orders?limit=2&offset={page1['next_offset']}", headers=account).json()
    page3 = client.get(f"/sync/orders?limit=2&offset={page2['next_offset']}", headers=account).json()
    ids = [o["id"] for page in (page1, page2, page3) for o in page["orders"]]
    assert len(ids) == len(set(ids)) == 5
    assert page3["next_offset"] is None
    assert client.get("/sync/orders?limit=501", headers=account).status_code == 422


def test_deleted_orders_are_not_exported(client, account):
    kept, deleted = order_payload(), order_payload()
    client.post("/sync/orders", headers=account, json=[kept, deleted])
    response = client.post("/sync/orders/deleted", headers=account, json={"ids": [deleted["id"], str(uuid.uuid4())]})
    assert response.json() == {"deleted": 1}
    # Idempotent : une suppression renvoyée ne compte plus.
    assert client.post("/sync/orders/deleted", headers=account, json={"ids": [deleted["id"]]}).json() == {"deleted": 0}
    assert [o["id"] for o in client.get("/sync/orders", headers=account).json()["orders"]] == [kept["id"]]


def test_deleted_batch_size_is_capped(client, account):
    ids = [str(uuid.uuid4()) for _ in range(501)]
    assert client.post("/sync/orders/deleted", headers=account, json={"ids": ids}).status_code == 422
