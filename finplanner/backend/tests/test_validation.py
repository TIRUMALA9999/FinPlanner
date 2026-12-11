from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_account_missing_balance_returns_422(auth_headers):
    response = client.post(
        "/api/accounts",
        headers=auth_headers,
        json={"name": "Test"},
    )
    assert response.status_code == 422


def test_create_transaction_string_amount_returns_422(auth_headers):
    response = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": "one hundred", "name": "Test", "tag": "Test", "accountId": 1},
    )
    assert response.status_code == 422


def test_invalid_token_returns_401():
    response = client.get(
        "/api/dashboard",
        headers={"Authorization": "Bearer this-is-not-a-valid-token"},
    )
    assert response.status_code == 401


def test_expired_token_returns_401():
    expired = jwt.encode(
        {"sub": "test@example.com", "exp": datetime.now(timezone.utc) - timedelta(hours=1)},
        "test-secret-key",
        algorithm="HS256",
    )
    response = client.get(
        "/api/dashboard",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401