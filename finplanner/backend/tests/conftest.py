import os
import time
import uuid

os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-bytes-long")

import pytest
from fastapi.testclient import TestClient

from app.db.opensearch import client as opensearch_client
from app.main import app

INDEXES = ["users", "accounts", "transactions", "monthly_stats"]


@pytest.fixture(scope="session", autouse=True)
def ensure_indexes():
    """Fresh OpenSearch (CI) has no indexes; local already has them."""
    body = {
        "mappings": {
            "properties": {
                "id": {"type": "long"},
                "email": {"type": "keyword"},
            }
        }
    }
    for index in INDEXES:
        if not opensearch_client.indices.exists(index=index):
            opensearch_client.indices.create(index=index, body=body)

    if opensearch_client.count(index="accounts")["count"] == 0:
        accounts = [
            {"id": 1, "name": "Bank Account", "balance": 0},
            {"id": 2, "name": "Savings", "balance": 0},
            {"id": 3, "name": "Cash", "balance": 0},
            {"id": 4, "name": "Card", "balance": 0},
        ]
        for acc in accounts:
            opensearch_client.index(
                index="accounts", id=acc["id"], body=acc, refresh="wait_for"
            )

    if opensearch_client.count(index="transactions")["count"] == 0:
        transactions = [
            {"id": 1, "date": "14/11/23", "amount": 2209, "name": "Seed 1", "tag": "Seed", "accountId": 1},
            {"id": 2, "date": "15/11/23", "amount": 1380, "name": "Seed 2", "tag": "Seed", "accountId": 1},
            {"id": 3, "date": "15/11/23", "amount": -9590, "name": "Seed 3", "tag": "Seed", "accountId": 1},
            {"id": 4, "date": "16/11/23", "amount": 500, "name": "Seed 4", "tag": "Seed", "accountId": 1},
            {"id": 5, "date": "17/11/23", "amount": -200, "name": "Seed 5", "tag": "Seed", "accountId": 1},
        ]
        for tx in transactions:
            opensearch_client.index(
                index="transactions", id=tx["id"], body=tx, refresh="wait_for"
            )


@pytest.fixture(scope="session")
def auth_headers():
    client = TestClient(app)
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    password = "test-password-123"
    client.post("/api/auth/register", json={"email": email, "password": password})
    time.sleep(2)
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}