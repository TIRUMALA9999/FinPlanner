from fastapi import APIRouter

from app.schemas.account import AccountIn, AccountOut
from app.services.account_service import create_account, get_accounts, delete_account, update_account

router = APIRouter()


@router.get("/api/accounts")
def list_accounts():
    return get_accounts()


@router.post("/api/accounts", status_code=201, response_model=AccountOut)
def create_account_endpoint(data: AccountIn):
    return create_account(data)

@router.delete("/api/accounts/{account_id}")
def delete_account_endpoint(account_id: int):
    return delete_account(account_id)

@router.put("/api/accounts/{account_id}", response_model=AccountOut)
def update_account_endpoint(account_id: int, data: AccountIn):
    return update_account(account_id, data)