import json
from types import SimpleNamespace
from unittest.mock import patch

from app.agents.tools import (
    _get_balance,
    _get_spending,
    _search_documents,
    get_balance_tool,
)


def test_get_spending_math():
    fake_txs = [
        {"date": "01/12/26", "amount": -500, "tag": "groceries"},
        {"date": "05/12/26", "amount": -300, "tag": "groceries"},
        {"date": "10/12/26", "amount": 3000, "tag": "salary"},
        {"date": "20/11/26", "amount": -999, "tag": "rent"},
    ]

    with patch(
        "app.agents.tools.list_transactions",
        return_value=fake_txs,
    ):
        result = json.loads(_get_spending("2026-12"))

    assert result["total_spent"] == 800
    assert result["total_income"] == 3000
    assert result["spending_by_tag"] == {"groceries": 800}
    assert result["truncated"] is False


def test_get_spending_reads_next_page():
    page_one = [
        {"date": "01/12/26", "amount": -1, "tag": "test"}
        for _ in range(500)
    ]
    page_two = [
        {"date": "02/12/26", "amount": -250, "tag": "rent"}
    ]

    with patch(
        "app.agents.tools.list_transactions",
        side_effect=[page_one, page_two],
    ) as mock_list:
        result = json.loads(_get_spending("2026-12"))

    assert mock_list.call_count == 2
    assert result["total_spent"] == 750
    assert result["transactions_scanned"] == 501


def test_get_spending_bad_month():
    result = json.loads(_get_spending("December"))
    assert "error" in result


def test_search_documents_empty_query():
    result = json.loads(_search_documents("   "))
    assert "error" in result


def test_search_documents_top_k_is_bounded():
    hits = [
        {"filename": "policy.pdf", "text": "result"}
        for _ in range(20)
    ]

    with patch(
        "app.agents.tools.hybrid_search",
        return_value=hits,
    ) as mock_search:
        result = json.loads(_search_documents("policy", top_k=100))

    mock_search.assert_called_once_with("policy", top_k=10)
    assert result["returned"] == 10


def test_get_balance_pagination_metadata():
    accounts = [
        SimpleNamespace(name="Chase", balance=1000),
        SimpleNamespace(name="Savings", balance=2000),
    ]

    with patch(
        "app.agents.tools.get_accounts",
        return_value=accounts,
    ) as mock_accounts:
        result = json.loads(_get_balance(page=2, limit=2))

    mock_accounts.assert_called_once_with(page=2, limit=2)
    assert result["total_balance"] == 3000
    assert result["page"] == 2
    assert result["returned"] == 2
    assert result["has_more"] is True


def test_get_balance_tool_clamps_llm_limit():
    accounts = [
        SimpleNamespace(name="Chase", balance=1000),
    ]

    with patch(
        "app.agents.tools.get_accounts",
        return_value=accounts,
    ) as mock_accounts:
        result = json.loads(
            get_balance_tool.invoke({"page": 1, "limit": 100})
        )

    mock_accounts.assert_called_once_with(page=1, limit=50)
    assert result["limit"] == 50
    assert result["total_balance"] == 1000


def test_get_balance_error_is_model_readable():
    with patch(
        "app.agents.tools.get_accounts",
        side_effect=Exception("db down"),
    ):
        result = json.loads(_get_balance())

    assert "error" in result