import os
import time
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

os.environ.setdefault("SECRET_KEY", "test-secret-key")


@pytest.fixture(scope="session")
def auth_headers():
    client = TestClient(app)
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass123"
    client.post("/api/auth/register", json={"email": email, "password": password})
    time.sleep(2)
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}