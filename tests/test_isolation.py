"""Un compte ne doit jamais lire ni modifier les données d'un autre atelier."""
import uuid

from tests.conftest import item_payload, order_payload


def sync(client, headers, *orders):
    return client.post("/sync/orders", headers=headers, json=list(orders))


def test_sync_rejects_foreign_ids(client, account, other_account):
    item_id, measurement_id, order_id, client_id = (str(uuid.uuid4()) for _ in range(4))
    assert sync(client, account, order_payload(order_id, client_id, [item_payload(item_id, measurement_id)])).status_code == 200

    stolen_item = sync(client, other_account, order_payload(items=[item_payload(item_id, cloth_type="VOLE")]))
    assert stolen_item.status_code == 409
    assert stolen_item.json()["detail"] == "Article déjà associé à un autre atelier."
    assert sync(client, other_account, order_payload(items=[item_payload(measurement_id=measurement_id)])).status_code == 409
    assert sync(client, other_account, order_payload(order_id=order_id)).status_code == 409
    assert sync(client, other_account, order_payload(client_id=client_id)).status_code == 409

    assert client.get("/sync/orders", headers=other_account).json()["orders"] == []
    restored = client.get("/sync/orders", headers=account).json()["orders"]
    assert restored[0]["orderItems"][0]["clothType"] == "Robe"


def test_sync_batch_size_is_capped(client, account):
    assert sync(client, account, *[order_payload() for _ in range(101)]).status_code == 413


def test_measurements_are_scoped_to_owner(client, account, other_account):
    item_id, measurement_id = str(uuid.uuid4()), str(uuid.uuid4())
    sync(client, account, order_payload(items=[item_payload(item_id, measurement_id)]))
    assert client.get(f"/measurements/{item_id}", headers=other_account).status_code == 404
    assert client.post("/measurements/", headers=other_account, json={"label": "x", "value": 1, "order_item_id": item_id}).status_code == 404
    assert client.delete(f"/measurements/{measurement_id}", headers=other_account).status_code == 404
    assert [m["label"] for m in client.get(f"/measurements/{item_id}", headers=account).json()] == ["Tour"]


def test_notifications_are_scoped_to_owner(client, account, other_account):
    order_id = str(uuid.uuid4())
    sync(client, account, order_payload(order_id))
    payload = {"order_id": order_id, "title": "t", "description": None}
    assert client.post("/notifications/", headers=other_account, json=payload).status_code == 404
    created = client.post("/notifications/", headers=account, json=payload)
    assert created.status_code == 200
    assert client.get("/notifications/", headers=other_account).json() == []
    assert client.delete(f"/notifications/{created.json()['id']}", headers=other_account).status_code == 404
    assert client.put(f"/notifications/{created.json()['id']}/read", headers=account).json()["read"] is True


def test_order_status_validation_and_ownership(client, account, other_account):
    order_id = str(uuid.uuid4())
    sync(client, account, order_payload(order_id))
    assert client.put(f"/orders/{order_id}/status?status=zzz", headers=account).status_code == 422
    assert client.put(f"/orders/{order_id}/status?status=delivered", headers=other_account).status_code == 404
    assert client.put(f"/orders/{order_id}/status?status=in_progress", headers=account).json()["status"] == "in_progress"


def test_deleting_foreign_orders_is_ignored(client, account, other_account):
    order_id = str(uuid.uuid4())
    sync(client, account, order_payload(order_id))
    response = client.post("/sync/orders/deleted", headers=other_account, json={"ids": [order_id]})
    assert response.json() == {"deleted": 0}
    assert len(client.get("/sync/orders", headers=account).json()["orders"]) == 1


def test_routes_require_authentication(client):
    for method, path in (("get", "/sync/orders"), ("get", "/notifications/"), ("get", f"/measurements/{uuid.uuid4()}"),
                         ("get", "/admin/users"), ("get", "/support/tickets")):
        assert getattr(client, method)(path).status_code == 401


def test_admin_routes_require_superadmin(client, account):
    assert client.get("/admin/users", headers=account).status_code == 403
