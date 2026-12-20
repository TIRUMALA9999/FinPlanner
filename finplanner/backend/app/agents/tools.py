"""Read-only agent tools (Slice 1).

Architecture decision: tools live in their own package, separate from
API endpoints, so the same tools can be reused later by the MCP
server without duplication. Each tool is a plain function with a
Pydantic input schema; the LLM only sees name, description and
parameters. All finance math is deterministic code, never LLM
arithmetic.

Pagination: every tool result is bounded so one tool call cannot
flood the model context. get_spending scans transaction pages until
the data ends or a safety cap is reached, and reports truncation
instead of silently returning a wrong total.

Argument repair: LLMs do not always obey schema maximums. Pagination
values above the safe maximum are clamped inside the tool instead of
failing the whole agent turn.
"""

import json
from datetime import date

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.repositories.transaction_repository import list_transactions
from app.services.account_service import get_accounts
from app.services.rag_service import hybrid_search

MAX_ACCOUNTS_PER_CALL = 50
TRANSACTION_PAGE_SIZE = 500
MAX_TRANSACTIONS_SCANNED = 10000
MAX_DOCUMENT_RESULTS = 10


class GetBalanceInput(BaseModel):
    page: int = Field(
        default=1,
        description="Account page to return, starting at 1.",
    )
    limit: int = Field(
        default=20,
        description=(
            "Maximum accounts to return in this call. "
            "Values above 50 are safely reduced to 50."
        ),
    )


class GetSpendingInput(BaseModel):
    month: str = Field(
        default="",
        description=(
            "Month to total, format YYYY-MM, for example 2026-12. "
            "Leave empty for the current month."
        ),
    )


class SearchDocumentsInput(BaseModel):
    query: str = Field(
        description="Question or keywords to search in uploaded documents."
    )
    top_k: int = Field(
        default=4,
        description=(
            "Maximum document results to return. "
            "Values above 10 are safely reduced to 10."
        ),
    )


def _tx_year_month(raw_date: str) -> str:
    """Return YYYY-MM for a stored transaction date.

    Stored dates use dd/mm/yy (for example 14/11/23). ISO dates
    (2026-12-05) are also accepted so the tool keeps working if the
    stored format is migrated later. Unparseable dates return "" and
    simply do not match any month.
    """
    raw = (raw_date or "").strip()

    parts = raw.split("-")
    if len(parts) == 3 and len(parts[0]) == 4:
        return parts[0] + "-" + parts[1].zfill(2)

    parts = raw.split("/")
    if len(parts) == 3:
        _day, mon, year = parts
        if len(year) == 2:
            year = "20" + year
        return year + "-" + mon.zfill(2)

    return ""


def _get_balance(page: int = 1, limit: int = 20) -> str:
    page = max(1, page)
    limit = max(1, min(limit, MAX_ACCOUNTS_PER_CALL))

    try:
        accounts = get_accounts(page=page, limit=limit)
    except Exception:
        return json.dumps({"error": "Could not read accounts. Try again."})

    result = [
        {"account": acc.name, "balance": acc.balance}
        for acc in accounts
    ]
    return json.dumps(
        {
            "accounts": result,
            "total_balance": sum(acc.balance for acc in accounts),
            "page": page,
            "limit": limit,
            "returned": len(result),
            "has_more": len(result) == limit,
        }
    )


def _get_spending(month: str = "") -> str:
    if not month:
        month = date.today().strftime("%Y-%m")

    try:
        year, mon = month.split("-")
        if len(year) != 4 or len(mon) != 2 or not 1 <= int(mon) <= 12:
            raise ValueError
    except (ValueError, AttributeError):
        return json.dumps(
            {"error": "Month must be YYYY-MM, for example 2026-12."}
        )

    transactions = []
    page = 1
    truncated = False

    try:
        while True:
            batch = list_transactions(
                page=page,
                limit=TRANSACTION_PAGE_SIZE,
            )
            transactions.extend(batch)

            if len(batch) < TRANSACTION_PAGE_SIZE:
                break

            if len(transactions) >= MAX_TRANSACTIONS_SCANNED:
                truncated = True
                break

            page += 1
    except Exception:
        return json.dumps(
            {"error": "Could not read transactions. Try again."}
        )

    month_txs = [
        tx
        for tx in transactions
        if _tx_year_month(tx["date"]) == month
    ]

    spent = sum(-tx["amount"] for tx in month_txs if tx["amount"] < 0)
    income = sum(tx["amount"] for tx in month_txs if tx["amount"] > 0)

    by_tag = {}
    for tx in month_txs:
        if tx["amount"] < 0:
            by_tag[tx["tag"]] = by_tag.get(tx["tag"], 0) + (-tx["amount"])

    return json.dumps(
        {
            "month": month,
            "total_spent": spent,
            "total_income": income,
            "transaction_count": len(month_txs),
            "spending_by_tag": by_tag,
            "transactions_scanned": len(transactions),
            "truncated": truncated,
        }
    )


def _search_documents(query: str, top_k: int = 4) -> str:
    if not query.strip():
        return json.dumps({"error": "Search query is empty."})

    top_k = max(1, min(top_k, MAX_DOCUMENT_RESULTS))

    try:
        hits = hybrid_search(query, top_k=top_k)
    except Exception:
        return json.dumps({"error": "Document search failed. Try again."})

    if not hits:
        return json.dumps(
            {"results": [], "note": "No matching document content found."}
        )

    results = []
    for hit in hits[:top_k]:
        results.append(
            {
                "source": hit.get("filename", "unknown"),
                "text": hit.get("text", "")[:500],
            }
        )

    return json.dumps(
        {
            "results": results,
            "returned": len(results),
            "top_k": top_k,
        }
    )


get_balance_tool = StructuredTool.from_function(
    func=_get_balance,
    name="get_balance",
    description=(
        "Get account balances one page at a time, including the "
        "deterministic total_balance for the returned accounts. Use "
        "when the user asks about balance or how much money they "
        "have. Use total_balance exactly; do not calculate it. If "
        "has_more is true, call again with the next page."
    ),
    args_schema=GetBalanceInput,
)

get_spending_tool = StructuredTool.from_function(
    func=_get_spending,
    name="get_spending",
    description=(
        "Get total spending and income for one month, with a breakdown "
        "by tag. Use when the user asks how much they spent or earned "
        "in a month. If truncated is true, say the total may be "
        "incomplete instead of presenting it as exact."
    ),
    args_schema=GetSpendingInput,
)

search_documents_tool = StructuredTool.from_function(
    func=_search_documents,
    name="search_documents",
    description=(
        "Search uploaded documents for policies, rules or facts. Use "
        "when the question is about document content, not account data."
    ),
    args_schema=SearchDocumentsInput,
)

READ_ONLY_TOOLS = [
    get_balance_tool,
    get_spending_tool,
    search_documents_tool,
]