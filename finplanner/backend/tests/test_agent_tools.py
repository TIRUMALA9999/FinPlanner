import json
from types import SimpleNamespace
from unittest.mock import patch

from app.agents.tools import (
    _analyze_transactions,
    _generate_audio,
    _generate_image,
    _get_balance,
    _get_spending,
    _get_transactions,
    _prepare_transaction,
    _search_documents,
    get_balance_tool,
)
from app.services.audio_generation_service import AudioGenerationError
from app.services.image_generation_service import ImageGenerationError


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


def test_get_transactions_returns_only_latest_matching_transaction():
    fake_txs = [
        {
            "id": 1,
            "date": "14/11/23",
            "name": "Company Co.",
            "tag": "Stocks",
            "amount": 2011,
            "accountId": 1,
        },
        {
            "id": 2,
            "date": "19/12/26",
            "name": "teja",
            "tag": "stocks",
            "amount": 645,
            "accountId": 1,
        },
        {
            "id": 3,
            "date": "19/12/26",
            "name": "Acme",
            "tag": "Subscription",
            "amount": 198,
            "accountId": 1,
        },
    ]
    accounts = [
        SimpleNamespace(id=1, name="Bank Account", balance=24471),
    ]

    with patch(
        "app.agents.tools.list_transactions",
        return_value=fake_txs,
    ), patch(
        "app.agents.tools.get_accounts",
        return_value=accounts,
    ):
        result = json.loads(
            _get_transactions(
                limit=1,
                tag="stock",
                account_name="Bank Account",
                year=2026,
            )
        )

    assert result["matching"] == 1
    assert result["returned"] == 1
    assert result["transactions"][0]["name"] == "teja"
    assert result["transactions"][0]["amount"] == 645
    assert result["transactions"][0]["date_iso"] == "2026-12-19"
    assert (
        result["transactions"][0]["date_display"]
        == "December 19, 2026"
    )


def test_analyze_transactions_investments_by_company():
    fake_txs = [
        {
            "id": 1,
            "date": "01/03/26",
            "name": "Apple",
            "tag": "Investment",
            "amount": -1000,
            "accountId": 1,
        },
        {
            "id": 2,
            "date": "02/03/26",
            "name": "Apple",
            "tag": "Investment",
            "amount": -500,
            "accountId": 1,
        },
        {
            "id": 3,
            "date": "03/03/26",
            "name": "Microsoft",
            "tag": "Investment",
            "amount": -2000,
            "accountId": 1,
        },
        {
            "id": 4,
            "date": "03/03/25",
            "name": "Apple",
            "tag": "Investment",
            "amount": -9999,
            "accountId": 1,
        },
    ]

    with patch(
        "app.agents.tools.list_transactions",
        return_value=fake_txs,
    ):
        result = json.loads(
            _analyze_transactions(
                group_by="name",
                tag="investments",
                year=2026,
            )
        )

    groups = {group["group"]: group for group in result["groups"]}

    assert result["transaction_count"] == 3
    assert result["total_out"] == 3500
    assert groups["Apple"]["total_out"] == 1500
    assert groups["Apple"]["latest_date"] == "March 2, 2026"
    assert groups["Microsoft"]["total_out"] == 2000


def test_analyze_transactions_stocks_received_all_years():
    fake_txs = [
        {
            "id": 1,
            "date": "14/11/23",
            "name": "Company Co.",
            "tag": "Stocks",
            "amount": 2011,
            "accountId": 1,
        },
        {
            "id": 2,
            "date": "14/11/23",
            "name": "Acme",
            "tag": "Subscription",
            "amount": 198,
            "accountId": 1,
        },
        {
            "id": 3,
            "date": "15/11/23",
            "name": "Company Co.",
            "tag": "Investment",
            "amount": -8900,
            "accountId": 1,
        },
        {
            "id": 4,
            "date": "19/12/26",
            "name": "teja",
            "tag": "stocks",
            "amount": 645,
            "accountId": 1,
        },
    ]

    with patch(
        "app.agents.tools.list_transactions",
        return_value=fake_txs,
    ):
        result = json.loads(
            _analyze_transactions(
                group_by="tag",
                tag="stock",
                year=0,
            )
        )

    assert result["transaction_count"] == 2
    assert result["total_in"] == 2656
    assert result["total_out"] == 0
    assert result["groups"][0]["group"] == "Stocks"
    assert result["groups"][0]["total_in"] == 2656


def test_analyze_transactions_rejects_unknown_group():
    result = json.loads(
        _analyze_transactions(group_by="unknown")
    )

    assert "error" in result


def test_generate_audio_returns_artifact():
    artifact = {
        "type": "audio",
        "media_id": "abc123",
        "url": "/api/agent/media/abc123",
        "mime_type": "audio/wav",
        "text": "Welcome to FinPlanner.",
    }

    with patch(
        "app.agents.tools.generate_audio",
        return_value=artifact,
    ) as mock_generate:
        result = json.loads(
            _generate_audio("Welcome to FinPlanner.")
        )

    mock_generate.assert_called_once_with("Welcome to FinPlanner.")
    assert result == {"artifact": artifact}


def test_generate_audio_error_is_model_readable():
    with patch(
        "app.agents.tools.generate_audio",
        side_effect=AudioGenerationError("Voice model missing."),
    ):
        result = json.loads(_generate_audio("Hello"))

    assert result == {"error": "Voice model missing."}


def test_generate_image_returns_artifact():
    artifact = {
        "type": "image",
        "media_id": "def456",
        "url": "/api/agent/media/def456",
        "mime_type": "image/png",
        "text": "A green piggy bank on a white desk.",
    }

    with patch(
        "app.agents.tools.generate_image",
        return_value=artifact,
    ) as mock_generate:
        result = json.loads(
            _generate_image(
                "A green piggy bank on a white desk."
            )
        )

    mock_generate.assert_called_once_with(
        "A green piggy bank on a white desk."
    )
    assert result == {"artifact": artifact}


def test_generate_image_error_is_model_readable():
    with patch(
        "app.agents.tools.generate_image",
        side_effect=ImageGenerationError(
            "Image generation failed."
        ),
    ):
        result = json.loads(
            _generate_image("A green piggy bank")
        )

    assert result == {"error": "Image generation failed."}


def test_prepare_transaction_creates_proposal_without_saving():
    account = SimpleNamespace(id=4, name="Savings")

    with patch(
        "app.agents.tools.get_accounts",
        return_value=[account],
    ):
        result = json.loads(
            _prepare_transaction(
                name="Groceries",
                amount=500,
                direction="expense",
                tag="Food",
                account_name="savings",
                date_iso="2026-12-21",
            )
        )

    assert result["status"] == "confirmation_required"
    artifact = result["artifact"]
    assert artifact["type"] == "transaction_proposal"
    assert artifact["amount"] == -500
    assert artifact["date"] == "21/12/26"
    assert artifact["account_id"] == 4
    assert artifact["idempotency_key"] == artifact["proposal_id"]