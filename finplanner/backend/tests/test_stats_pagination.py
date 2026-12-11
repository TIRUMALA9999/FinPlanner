from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_monthly_stats_returns_day_wise(auth_headers):
    response = client.get("/api/monthly-stats", headers=auth_headers)
    assert response.status_code == 200
    stats = response.json()
    by_label = {s["label"]: s for s in stats}
    assert by_label["14/11/23"]["income"] == 2209
    assert by_label["14/11/23"]["expenses"] == 0
    assert by_label["15/11/23"]["income"] == 1380
    assert by_label["15/11/23"]["expenses"] == 9590


def test_accounts_pagination(auth_headers):
    page1 = client.get("/api/accounts?page=1&limit=2", headers=auth_headers).json()
    page2 = client.get("/api/accounts?page=2&limit=2", headers=auth_headers).json()
    assert [a["id"] for a in page1] == [1, 2]
    assert [a["id"] for a in page2] == [3, 4]


def test_transactions_pagination(auth_headers):
    page1 = client.get("/api/transactions?page=1&limit=2", headers=auth_headers).json()
    page3 = client.get("/api/transactions?page=3&limit=2", headers=auth_headers).json()
    assert [t["id"] for t in page1] == [1, 2]
    assert [t["id"] for t in page3] == [5]


def test_lists_are_sorted_by_id(auth_headers):
    accounts = client.get("/api/accounts", headers=auth_headers).json()
    assert [a["id"] for a in accounts] == sorted(a["id"] for a in accounts)
    transactions = client.get("/api/transactions", headers=auth_headers).json()
    assert [t["id"] for t in transactions] == sorted(t["id"] for t in transactions)