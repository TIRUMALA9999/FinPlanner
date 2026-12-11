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