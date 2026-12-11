import time
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_update_missing_transaction_returns_404(auth_headers):
    response = client.put(
        "/api/transactions/99999",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": 100, "name": "Test", "tag": "Test", "accountId": 1},
    )
    assert response.status_code == 404


def test_delete_missing_transaction_returns_404(auth_headers):
    response = client.delete("/api/transactions/99999", headers=auth_headers)
    assert response.status_code == 404


def test_update_missing_account_returns_404(auth_headers):
    response = client.put(
        "/api/accounts/99999",
        headers=auth_headers,
        json={"name": "Test", "balance": 100},
    )
    assert response.status_code == 404


def test_delete_missing_account_returns_404(auth_headers):
    response = client.delete("/api/accounts/99999", headers=auth_headers)
    assert response.status_code == 404


def test_register_duplicate_email_returns_400():
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass123"
    first = client.post("/api/auth/register", json={"email": email, "password": password})
    assert first.status_code == 201

    time.sleep(2)  # duplicate check search-based kabatti refresh kavali

    second = client.post("/api/auth/register", json={"email": email, "password": password})
    assert second.status_code == 400


def test_health_opensearch_returns_ok():
    response = client.get("health/opensearch")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"