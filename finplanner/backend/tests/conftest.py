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
    body = {"mappings": {"properties": {"id": {"type": "long"},"email": {"type": "keyword"},}}}
    for index in INDEXES:
        if not opensearch_client.indices.exists(index=index):
            opensearch_client.indices.create(index=index, body=body)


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