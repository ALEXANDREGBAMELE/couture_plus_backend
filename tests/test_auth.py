import app.api.auth as auth_api
from tests.conftest import register, unique_email


def google_claims(monkeypatch, email, sub, verified=True):
    monkeypatch.setattr(auth_api.id_token, "verify_oauth2_token", lambda *args, **kwargs: {
        "iss": "accounts.google.com", "sub": sub, "email": email, "email_verified": verified,
    })


def test_register_login_and_me(client):
    email = unique_email()
    response, headers = register(client, email=email)
    assert response.status_code == 201
    assert response.json()["user"]["subscription"]["status"] == "trialing"
    assert client.post("/auth/login", json={"email": email.upper(), "password": "motdepasse123"}).status_code == 200
    me = client.get("/auth/me", headers=headers).json()
    assert me["email"] == email and me["workshop"]["city"] == "Abidjan"


def test_register_rejects_duplicate_email(client):
    email = unique_email()
    assert register(client, email=email)[0].status_code == 201
    assert register(client, email=email)[0].status_code == 409


def test_invalid_token_is_rejected(client):
    assert client.get("/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_password_registration_never_grants_superadmin(client):
    response, _ = register(client, email="boss@example.com")
    assert response.json()["user"]["role"] == "user"
    login = client.post("/auth/login", json={"email": "boss@example.com", "password": "motdepasse123"})
    assert login.json()["user"]["role"] == "user"


def test_google_verified_email_grants_superadmin(client, monkeypatch):
    google_claims(monkeypatch, "chef@example.com", "sub-chef")
    response = client.post("/auth/google", json={"id_token": "x" * 30})
    assert response.status_code == 200 and response.json()["user"]["role"] == "superadmin"
    assert client.post("/auth/google", json={"id_token": "x" * 30}).status_code == 200


def test_google_cannot_take_over_password_account(client, monkeypatch):
    email = unique_email()
    register(client, email=email)
    google_claims(monkeypatch, email, "sub-" + email)
    assert client.post("/auth/google", json={"id_token": "x" * 30}).status_code == 409


def test_google_requires_verified_email(client, monkeypatch):
    google_claims(monkeypatch, unique_email(), "sub-unverified", verified=False)
    assert client.post("/auth/google", json={"id_token": "x" * 30}).status_code == 401


def test_login_failures_are_rate_limited_per_email(client):
    email = unique_email()
    register(client, email=email)
    codes = [client.post("/auth/login", json={"email": email, "password": "mauvais"}).status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
    blocked = client.post("/auth/login", json={"email": email, "password": "motdepasse123"})
    assert blocked.status_code == 429 and "Retry-After" in blocked.headers


def test_registrations_are_rate_limited_per_ip(client):
    codes = [register(client, ip="198.51.100.7")[0].status_code for _ in range(11)]
    assert codes[:10] == [201] * 10 and codes[10] == 429
    # Seule la dernière adresse de X-Forwarded-For (ajoutée par Render) compte.
    assert register(client, ip="1.2.3.4, 198.51.100.7")[0].status_code == 429


def test_workshop_phone_is_optional(client):
    for value in (None, "", "   "):
        response, headers = register(client, phone=value)
        assert response.status_code == 201 and response.json()["user"]["workshop"]["phone"] is None
    assert register(client, phone="123")[0].status_code == 422
    response, headers = register(client)
    updated = client.put("/auth/workshop", headers=headers, json={
        "name": "Atelier", "owner_name": "Nom", "phone": None, "country": "CI", "city": "Abidjan",
    })
    assert updated.status_code == 200 and updated.json()["phone"] is None


def test_api_docs_are_disabled_by_default(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
