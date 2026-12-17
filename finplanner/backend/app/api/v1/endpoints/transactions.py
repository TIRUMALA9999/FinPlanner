from fastapi import APIRouter

from app.schemas.transaction import TransactionIn, TransactionOut
from app.services.transaction_service import (
    create_transaction,
    delete_transaction,
    get_transactions,
    update_transaction,
)

router = APIRouter()


@router.get("/api/transactions")
def list_transactions(page: int = 1, limit: int = 10):
    return get_transactions(page=page, limit=limit)


@router.post("/api/transactions", response_model=TransactionOut, status_code=201)
def add_transaction(payload: TransactionIn):
    return create_transaction(payload)

@router.put("/api/transactions/{transaction_id}", response_model=TransactionOut)
def update_transaction_endpoint(transaction_id: int, data: TransactionIn):
    return update_transaction(transaction_id, data)


@router.delete("/api/transactions/{transaction_id}")
def delete_transaction_endpoint(transaction_id: int):
    return delete_transaction(transaction_id)