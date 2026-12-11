import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_transactions_returns_list(auth_headers):
    response = client.get("/api/transactions", headers=auth_headers)
    assert response.status_code == 200
    transactions = response.json()
    assert isinstance(transactions, list)
    assert len(transactions) >= 5


def test_create_transaction_requires_account_id(auth_headers):
    response = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": 100, "name": "Test", "tag": "Test"},
    )
    assert response.status_code == 422


def test_create_update_delete_transaction(auth_headers):
    created = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": 100, "name": "Test Txn", "tag": "Test", "accountId": 1},
    )
    assert created.status_code == 201
    txn_id = created.json()["id"]
    assert created.json()["accountId"] == 1

    updated = client.put(
        f"/api/transactions/{txn_id}",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": 250, "name": "Test Txn Updated", "tag": "Test", "accountId": 1},
    )
    assert updated.status_code == 200
    assert updated.json()["amount"] == 250

    deleted = client.delete(f"/api/transactions/{txn_id}", headers=auth_headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_transaction_updates_account_balance(auth_headers):
    before = client.get("/api/accounts/1", headers=auth_headers).json()["balance"]

    created = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={"date": "10/12/26", "amount": 1000, "name": "Ledger Test", "tag": "Test", "accountId": 1},
    )
    assert created.status_code == 201
    txn_id = created.json()["id"]

    time.sleep(2)  # sum aggregation ki refresh kavali

    after = client.get("/api/accounts/1", headers=auth_headers).json()["balance"]
    assert after == before + 1000

    client.delete(f"/api/transactions/{txn_id}", headers=auth_headers)

    time.sleep(2)  # delete taruvatha sum malli refresh kavali

    restored = client.get("/api/accounts/1", headers=auth_headers).json()["balance"]
    assert restored == before