"""Configuration des tests.

Par défaut, une base SQLite temporaire. Pour tester sur PostgreSQL (comme la CI) :
    TEST_DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/base_vide pytest
La base PostgreSQL doit être vide : les tests y appliquent les migrations.
"""
import os
import tempfile
import time
import uuid
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="atelier-tests-"))
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp / 'test.db'}"
os.environ["JWT_SECRET"] = "t" * 48
os.environ["SUPERADMIN_EMAILS"] = "boss@example.com,chef@example.com"
os.environ["GOOGLE_CLIENT_IDS"] = "test-client-id"
os.environ.pop("ENABLE_API_DOCS", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.main as main  # noqa: E402
from app import rate_limit  # noqa: E402

TEMP_DIR = _tmp


@pytest.fixture(scope="session")
def client():
    main.start_scheduler = lambda: None
    main.scheduler.shutdown = lambda *args, **kwargs: None
    with TestClient(main.app, raise_server_exceptions=False) as test_client:
        deadline = time.monotonic() + 60
        while not main.database_ready.is_set():
            assert time.monotonic() < deadline, "La base n'a pas été initialisée (voir les logs)."
            time.sleep(0.05)
        yield test_client


@pytest.fixture(autouse=True)
def reset_rate_limits():
    for limiter in (rate_limit.login_failures_by_email, rate_limit.login_failures_by_ip, rate_limit.registrations_by_ip):
        limiter._events.clear()
    yield


def unique_email(prefix="user"):
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


def workshop(**overrides):
    return {"name": "Atelier", "owner_name": "Nom", "phone": "+2250707000000", "country": "CI", "city": "Abidjan", **overrides}


def register(client, email=None, ip=None, **workshop_overrides):
    """Inscrit un compte et renvoie (réponse, en-têtes d'authentification)."""
    response = client.post(
        "/auth/register",
        headers={"X-Forwarded-For": ip or f"10.0.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}"},
        json={"email": email or unique_email(), "password": "motdepasse123", "workshop": workshop(**workshop_overrides)},
    )
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"} if response.status_code == 201 else {}
    return response, headers


@pytest.fixture
def account(client):
    response, headers = register(client)
    assert response.status_code == 201, response.text
    return headers


@pytest.fixture
def other_account(client):
    response, headers = register(client)
    assert response.status_code == 201, response.text
    return headers


def order_payload(order_id=None, client_id=None, items=None, delivery_date=None, status="new", phone="+2250707193507"):
    return {
        "id": order_id or str(uuid.uuid4()),
        "client": {"id": client_id or str(uuid.uuid4()), "name": "Awa", "phone": phone},
        "deliveryDate": delivery_date,
        "notes": "note",
        "status": status,
        "orderDate": "2026-01-01T09:00:00Z",
        "orderItems": items if items is not None else [item_payload()],
    }


def item_payload(item_id=None, measurement_id=None, cloth_type="Robe", value=90.0):
    return {
        "id": item_id or str(uuid.uuid4()),
        "clothType": cloth_type,
        "modelImage": None,
        "fabricImage": None,
        "measurements": [{"id": measurement_id or str(uuid.uuid4()), "label": "Tour", "value": value}],
    }
