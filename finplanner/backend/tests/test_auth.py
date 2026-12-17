import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_without_token_returns_401():
    response = client.get("/api/dashboard")
    assert response.status_code == 401


def test_accounts_without_token_returns_401():
    response = client.get("/api/accounts")
    assert response.status_code == 401


def test_transactions_without_token_returns_401():
    response = client.get("/api/transactions")
    assert response.status_code == 401


def test_refresh_with_valid_token_returns_new_token(auth_headers):
    response = client.post("/api/auth/refresh", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"


def test_refresh_without_token_returns_401():
    response = client.post("/api/auth/refresh")
    assert response.status_code == 401


def test_register_duplicate_email_returns_400():
    email = f"dup-{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "password": "test-password-123"}

    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 400