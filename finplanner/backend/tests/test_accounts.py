from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_accounts_returns_list(auth_headers):
    response = client.get("/api/accounts", headers=auth_headers)
    assert response.status_code == 200
    accounts = response.json()
    assert isinstance(accounts, list)
    names = [a["name"] for a in accounts]
    assert "Bank Account" in names


def test_get_missing_account_returns_404(auth_headers):
    response = client.get("/api/accounts/99999", headers=auth_headers)
    assert response.status_code == 404


def test_create_update_delete_account(auth_headers):
    created = client.post(
        "/api/accounts",
        headers=auth_headers,
        json={"name": "Test Account", "balance": 500},
    )
    assert created.status_code == 201
    account_id = created.json()["id"]

    fetched = client.get(f"/api/accounts/{account_id}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["balance"] == 500

    updated = client.put(
        f"/api/accounts/{account_id}",
        headers=auth_headers,
        json={"name": "Test Account", "balance": 700},
    )
    assert updated.status_code == 200
    assert updated.json()["balance"] == 700

    deleted = client.delete(f"/api/accounts/{account_id}", headers=auth_headers)
    assert deleted.status_code == 200

    gone = client.get(f"/api/accounts/{account_id}", headers=auth_headers)
    assert gone.status_code == 404