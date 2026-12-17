from fastapi import HTTPException
from opensearchpy import NotFoundError

from app.repositories.transaction_repository import (
    delete_transaction as repo_delete_transaction,
)
from app.repositories.transaction_repository import (
    insert_transaction,
    list_transactions,
)
from app.repositories.transaction_repository import (
    update_transaction as repo_update_transaction,
)
from app.schemas.transaction import TransactionIn, TransactionOut


def get_transactions(page: int = 1, limit: int = 10):
    transactions = list_transactions(page=page, limit=limit)
    return [TransactionOut(**tx) for tx in transactions]


def create_transaction(data: TransactionIn) -> TransactionOut:
    doc = insert_transaction(data.model_dump())
    return TransactionOut(**doc)

def update_transaction(transaction_id: int, data: TransactionIn) -> TransactionOut:
    try:
        doc = repo_update_transaction(transaction_id, data.model_dump())
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return TransactionOut(**doc)


def delete_transaction(transaction_id: int):
    try:
        repo_delete_transaction(transaction_id)
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"id": transaction_id, "deleted": True}