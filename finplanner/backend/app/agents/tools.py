"""Agent tools.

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
failing the whole agent turn. Known tag aliases (stock/stocks and
investment/investments) are normalized before filtering so a singular
or plural word from the model cannot silently return zero rows.
"""

import json
import uuid
from datetime import date, datetime
from typing import Literal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.repositories.transaction_repository import list_transactions
from app.services.account_service import get_accounts
from app.services.audio_generation_service import (
    AudioGenerationError,
    generate_audio,
)
from app.services.image_generation_service import (
    ImageGenerationError,
    generate_image,
)
from app.services.rag_service import hybrid_search

MAX_ACCOUNTS_PER_CALL = 50
TRANSACTION_PAGE_SIZE = 500
MAX_TRANSACTIONS_SCANNED = 10000
MAX_DOCUMENT_RESULTS = 10
MAX_TRANSACTIONS_PER_CALL = 50
MAX_ANALYSIS_GROUPS = 50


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


class GetTransactionsInput(BaseModel):
    limit: int = Field(
        default=10,
        description=(
            "Maximum transactions to return, newest first. "
            "Values above 50 are safely reduced to 50."
        ),
    )
    search: str = Field(
        default="",
        description="Optional text matching transaction name or tag.",
    )
    tag: str = Field(
        default="",
        description="Optional exact tag, for example Investment.",
    )
    account_name: str = Field(
        default="",
        description="Optional exact account name, for example Savings.",
    )
    year: int = Field(
        default=0,
        description="Optional four-digit year, for example 2026. Use 0 for any year.",
    )
    month: str = Field(
        default="",
        description="Optional month in YYYY-MM format.",
    )


class AnalyzeTransactionsInput(BaseModel):
    group_by: str = Field(
        default="name",
        description=(
            "Group results by name, tag, account, or month. "
            "Use name for company/merchant questions."
        ),
    )
    search: str = Field(
        default="",
        description="Optional text matching transaction name or tag.",
    )
    tag: str = Field(
        default="",
        description="Optional exact tag, for example Investment.",
    )
    account_name: str = Field(
        default="",
        description="Optional exact account name, for example Savings.",
    )
    year: int = Field(
        default=0,
        description="Optional four-digit year, for example 2026. Use 0 for any year.",
    )
    month: str = Field(
        default="",
        description="Optional month in YYYY-MM format.",
    )
    limit: int = Field(
        default=20,
        description="Maximum groups to return. Values above 50 are reduced to 50.",
    )


class PrepareTransactionInput(BaseModel):
    name: str = Field(description="Transaction name, for example Groceries.")
    amount: int = Field(
        description="Positive whole amount. Direction decides the sign."
    )
    direction: Literal["expense", "income"] = Field(
        description="expense for money out, income for money in."
    )
    tag: str = Field(description="Transaction tag, for example Food.")
    account_name: str = Field(
        description="Exact account name, for example Savings."
    )
    date_iso: str = Field(
        default="",
        description=(
            "Optional date in YYYY-MM-DD format. "
            "Leave empty for today."
        ),
    )


class GenerateAudioInput(BaseModel):
    text: str = Field(
        description=(
            "Exact short text to speak, maximum 1000 characters. "
            "Use only when the user explicitly asks for audio or speech."
        )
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


class GenerateImageInput(BaseModel):
    prompt: str = Field(
        description=(
            "Detailed visual description of the image to generate."
        )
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


def _normalized_date(raw_date):
    raw = str(raw_date or "").strip()
    for fmt in ("%d/%m/%y", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
        return {
            "date": raw,
            "date_iso": parsed.isoformat(),
            "date_display": parsed.strftime("%B %d, %Y").replace(" 0", " "),
        }
    return {"date": raw, "date_iso": None, "date_display": raw}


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


def _tx_sort_key(tx):
    raw = str(tx.get("date", "")).strip()
    parts = raw.split("-")
    if len(parts) == 3 and len(parts[0]) == 4:
        parsed = (int(parts[0]), int(parts[1]), int(parts[2]))
    else:
        parts = raw.split("/")
        if len(parts) == 3:
            day, mon, year = parts
            if len(year) == 2:
                year = "20" + year
            try:
                parsed = (int(year), int(mon), int(day))
            except ValueError:
                parsed = (0, 0, 0)
        else:
            parsed = (0, 0, 0)
    return (*parsed, int(tx.get("id", 0) or 0))


def _scan_transactions():
    transactions = []
    page = 1
    truncated = False
    while True:
        batch = list_transactions(page=page, limit=TRANSACTION_PAGE_SIZE)
        transactions.extend(batch)
        if len(batch) < TRANSACTION_PAGE_SIZE:
            break
        if len(transactions) >= MAX_TRANSACTIONS_SCANNED:
            truncated = True
            break
        page += 1
    return transactions, truncated


def _valid_month(month):
    if not month:
        return True
    try:
        year, mon = month.split("-")
        return len(year) == 4 and len(mon) == 2 and 1 <= int(mon) <= 12
    except (ValueError, AttributeError):
        return False


TAG_ALIASES = {
    "stock": "stocks",
    "stocks": "stocks",
    "investment": "investment",
    "investments": "investment",
}


def _canonical_tag(value):
    normalized = str(value or "").strip().casefold()
    return TAG_ALIASES.get(normalized, normalized)


def _filter_transactions(transactions, search="", tag="", account_name="", year=0, month=""):
    account_names = {}
    requested_account = account_name.strip().casefold()
    if requested_account:
        accounts = get_accounts(page=1, limit=MAX_ACCOUNTS_PER_CALL)
        account_names = {acc.id: acc.name for acc in accounts}
        matching_ids = {
            acc.id for acc in accounts
            if acc.name.strip().casefold() == requested_account
        }
        if not matching_ids:
            return None, account_names
    else:
        matching_ids = None

    needle = _canonical_tag(search)
    wanted_tag = _canonical_tag(tag)
    filtered = []
    for tx in transactions:
        if matching_ids is not None and tx.get("accountId") not in matching_ids:
            continue
        if wanted_tag and _canonical_tag(tx.get("tag", "")) != wanted_tag:
            continue
        searchable = (
            str(tx.get("name", ""))
            + " "
            + str(tx.get("tag", ""))
            + " "
            + _canonical_tag(tx.get("tag", ""))
        ).casefold()
        if needle and needle not in searchable:
            continue
        tx_month = _tx_year_month(str(tx.get("date", "")))
        if year and not tx_month.startswith(str(year) + "-"):
            continue
        if month and tx_month != month:
            continue
        filtered.append(tx)
    return filtered, account_names


def _get_transactions(limit=10, search="", tag="", account_name="", year=0, month=""):
    if not _valid_month(month):
        return json.dumps({"error": "Month must be YYYY-MM, for example 2026-12."})
    if year and not 1900 <= year <= 9999:
        return json.dumps({"error": "Year must be a four-digit year."})
    limit = max(1, min(limit, MAX_TRANSACTIONS_PER_CALL))
    try:
        transactions, truncated = _scan_transactions()
        filtered, account_names = _filter_transactions(
            transactions, search, tag, account_name, year, month
        )
    except Exception:
        return json.dumps({"error": "Could not read transactions. Try again."})
    if filtered is None:
        return json.dumps({"error": "That account could not be found."})

    filtered.sort(key=_tx_sort_key, reverse=True)
    if account_name and not account_names:
        account_names = {}
    elif filtered and not account_names:
        try:
            account_names = {
                acc.id: acc.name
                for acc in get_accounts(page=1, limit=MAX_ACCOUNTS_PER_CALL)
            }
        except Exception:
            account_names = {}

    result = [
        {
            "id": tx.get("id"),
            **_normalized_date(tx.get("date")),
            "name": tx.get("name"),
            "tag": tx.get("tag"),
            "amount": tx.get("amount"),
            "account": account_names.get(tx.get("accountId")),
        }
        for tx in filtered[:limit]
    ]
    return json.dumps(
        {
            "transactions": result,
            "returned": len(result),
            "matching": len(filtered),
            "truncated": truncated,
        }
    )


def _analyze_transactions(group_by="name", search="", tag="", account_name="", year=0, month="", limit=20):
    group_by = group_by.strip().casefold()
    if group_by not in {"name", "tag", "account", "month"}:
        return json.dumps(
            {"error": "group_by must be name, tag, account, or month."}
        )
    if not _valid_month(month):
        return json.dumps({"error": "Month must be YYYY-MM, for example 2026-12."})
    if year and not 1900 <= year <= 9999:
        return json.dumps({"error": "Year must be a four-digit year."})
    limit = max(1, min(limit, MAX_ANALYSIS_GROUPS))

    try:
        transactions, truncated = _scan_transactions()
        filtered, account_names = _filter_transactions(
            transactions, search, tag, account_name, year, month
        )
        if filtered is not None and group_by == "account" and not account_names:
            account_names = {
                acc.id: acc.name
                for acc in get_accounts(page=1, limit=MAX_ACCOUNTS_PER_CALL)
            }
    except Exception:
        return json.dumps({"error": "Could not read transactions. Try again."})
    if filtered is None:
        return json.dumps({"error": "That account could not be found."})

    groups = {}
    total_out = 0
    total_in = 0
    for tx in filtered:
        amount = tx.get("amount", 0) or 0
        if amount < 0:
            total_out += -amount
        elif amount > 0:
            total_in += amount

        if group_by == "name":
            key = str(tx.get("name", "Unknown"))
        elif group_by == "tag":
            raw_tag = str(tx.get("tag", "")).strip()
            canonical = _canonical_tag(raw_tag)
            if canonical in {"stocks", "investment"}:
                key = canonical.title()
            else:
                key = raw_tag or "Unknown"
        elif group_by == "account":
            key = account_names.get(tx.get("accountId"), "Unknown account")
        else:
            key = _tx_year_month(str(tx.get("date", ""))) or "Unknown month"

        group = groups.setdefault(
            key,
            {
                "group": key,
                "transaction_count": 0,
                "total_out": 0,
                "total_in": 0,
                "net": 0,
                "latest_date": _normalized_date(tx.get("date"))["date_display"],
                "_latest_sort": _tx_sort_key(tx),
            },
        )
        group["transaction_count"] += 1
        group["net"] += amount
        if amount < 0:
            group["total_out"] += -amount
        elif amount > 0:
            group["total_in"] += amount
        if _tx_sort_key(tx) > group["_latest_sort"]:
            group["_latest_sort"] = _tx_sort_key(tx)
            group["latest_date"] = _normalized_date(tx.get("date"))["date_display"]

    for group in groups.values():
        group.pop("_latest_sort", None)
    ordered = sorted(
        groups.values(),
        key=lambda item: max(item["total_out"], item["total_in"]),
        reverse=True,
    )
    return json.dumps(
        {
            "group_by": group_by,
            "groups": ordered[:limit],
            "returned_groups": min(len(ordered), limit),
            "total_groups": len(ordered),
            "transaction_count": len(filtered),
            "total_out": total_out,
            "total_in": total_in,
            "net": total_in - total_out,
            "truncated": truncated,
        }
    )


def _prepare_transaction(
    name: str,
    amount: int,
    direction: str,
    tag: str,
    account_name: str,
    date_iso: str = "",
) -> str:
    clean_name = name.strip()
    clean_tag = tag.strip()
    clean_account = account_name.strip()
    if not clean_name or not clean_tag or not clean_account:
        return json.dumps(
            {"error": "Name, tag and account are required."}
        )
    if amount <= 0:
        return json.dumps(
            {"error": "Amount must be greater than zero."}
        )
    if direction not in {"expense", "income"}:
        return json.dumps(
            {"error": "Direction must be expense or income."}
        )

    try:
        transaction_date = (
            datetime.strptime(date_iso, "%Y-%m-%d").date()
            if date_iso.strip()
            else date.today()
        )
    except ValueError:
        return json.dumps(
            {"error": "Date must use YYYY-MM-DD format."}
        )

    try:
        accounts = get_accounts(page=1, limit=MAX_ACCOUNTS_PER_CALL)
    except Exception:
        return json.dumps(
            {"error": "Accounts could not be checked. Try again."}
        )

    account = next(
        (
            item
            for item in accounts
            if item.name.lower() == clean_account.lower()
        ),
        None,
    )
    if account is None:
        return json.dumps(
            {
                "error": (
                    "Account was not found. Ask the user to choose "
                    "an existing account."
                )
            }
        )

    proposal_id = uuid.uuid4().hex
    artifact = {
        "type": "transaction_proposal",
        "proposal_id": proposal_id,
        "idempotency_key": proposal_id,
        "date": transaction_date.strftime("%d/%m/%y"),
        "date_display": transaction_date.strftime("%B %d, %Y"),
        "amount": -amount if direction == "expense" else amount,
        "name": clean_name,
        "tag": clean_tag,
        "account_id": account.id,
        "account_name": account.name,
        "text": "Review and confirm this transaction before saving.",
    }
    return json.dumps(
        {
            "artifact": artifact,
            "status": "confirmation_required",
            "note": (
                "Nothing has been saved yet. The user must confirm "
                "the exact proposal in the interface."
            ),
        }
    )


def _generate_audio(text: str) -> str:
    try:
        artifact = generate_audio(text)
    except AudioGenerationError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({"artifact": artifact})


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


def _generate_image(prompt: str) -> str:
    try:
        artifact = generate_image(prompt)
    except ImageGenerationError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({"artifact": artifact})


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

get_transactions_tool = StructuredTool.from_function(
    func=_get_transactions,
    name="get_transactions",
    description=(
        "Get individual transactions, newest first. Use for latest, "
        "specific, named, tagged, account, month, or year transaction "
        "questions. Apply every filter the user asked for and return "
        "only matching transactions; do not add unrelated transactions. "
        "Use date_display exactly; stored date format is dd/mm/yy."
    ),
    args_schema=GetTransactionsInput,
)

analyze_transactions_tool = StructuredTool.from_function(
    func=_analyze_transactions,
    name="analyze_transactions",
    description=(
        "Analyze transactions with deterministic totals grouped by name, "
        "tag, account, or month. Use for questions such as which companies "
        "the user invested in this year: set tag to Investment, year to "
        "the requested year, and group_by to name. Use returned totals "
        "exactly; do not calculate them. If truncated is true, say the "
        "analysis may be incomplete. Use latest_date exactly."
    ),
    args_schema=AnalyzeTransactionsInput,
)

generate_audio_tool = StructuredTool.from_function(
    func=_generate_audio,
    name="generate_audio",
    description=(
        "Generate local spoken audio from exact text. Use only when "
        "the user explicitly asks to hear, speak, say, or generate "
        "audio. Do not use for ordinary text answers."
    ),
    args_schema=GenerateAudioInput,
)

generate_image_tool = StructuredTool.from_function(
    func=_generate_image,
    name="generate_image",
    description=(
        "Generate a local image from a visual prompt. Use only when "
        "the user explicitly asks to create, draw, generate, or "
        "show an image or picture. Do not use for ordinary text "
        "answers or finance calculations."
    ),
    args_schema=GenerateImageInput,
)

prepare_transaction_tool = StructuredTool.from_function(
    func=_prepare_transaction,
    name="prepare_transaction",
    description=(
        "Prepare one new transaction proposal for user confirmation. "
        "Use only when the user explicitly asks to add or record a "
        "transaction and gives name, positive amount, direction, tag "
        "and exact account. This tool does not save anything."
    ),
    args_schema=PrepareTransactionInput,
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
    get_transactions_tool,
    analyze_transactions_tool,
    generate_audio_tool,
    generate_image_tool,
    search_documents_tool,
]

WRITE_PROPOSAL_TOOLS = [prepare_transaction_tool]

AGENT_TOOLS = READ_ONLY_TOOLS + WRITE_PROPOSAL_TOOLS