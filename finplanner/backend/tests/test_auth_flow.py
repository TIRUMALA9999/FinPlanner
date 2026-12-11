import time
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _unique_email():
    return f"test-{uuid.uuid4().hex[:8]}@example.com"


def test_register_and_login_returns_token():
    email = _unique_email()
    password = "TestPass123"

    register = client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert register.status_code == 201
    assert register.json()["email"] == email
    assert "password" not in register.json()

    time.sleep(2)  # OpenSearch refresh kosam — user search lo kanipinchali

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    data = login.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]

    dashboard = client.get(
        "/api/dashboard",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert dashboard.status_code == 200


def test_login_wrong_password_returns_401():
    email = _unique_email()
    password = "TestPass123"

    client.post("/api/auth/register", json={"email": email, "password": password})

    time.sleep(2)  # OpenSearch refresh kosam

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "WrongPass999"},
    )
    assert login.status_code == 401