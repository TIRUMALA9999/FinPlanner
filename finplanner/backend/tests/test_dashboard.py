from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_returns_full_shape(auth_headers):
    response = client.get("/api/dashboard", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "heading" in data
    assert "accounts" in data
    assert "totalBalance" in data
    assert "upcomingTransactions" in data
    assert "inflowIncome" in data
    assert "quickAccess" in data


def test_dashboard_total_matches_accounts_sum(auth_headers):
    data = client.get("/api/dashboard", headers=auth_headers).json()
    total = sum(a["balance"] for a in data["accounts"])
    assert data["totalBalance"] == total


def test_dashboard_inflow_income_is_day_wise(auth_headers):
    data = client.get("/api/dashboard", headers=auth_headers).json()
    labels = [d["label"] for d in data["inflowIncome"]]
    assert "14/11/23" in labels
    assert "15/11/23" in labels