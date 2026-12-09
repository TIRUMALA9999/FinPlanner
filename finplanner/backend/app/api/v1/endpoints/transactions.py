from fastapi import APIRouter

from app.services.transaction_service import get_transactions

router = APIRouter()


@router.get("/api/transactions")
def list_transactions():
    return get_transactions()

