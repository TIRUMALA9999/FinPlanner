from fastapi import HTTPException
from opensearchpy import NotFoundError

from app.repositories.account_repository import create_account as repo_create_account
from app.repositories.account_repository import delete_account as repo_delete_account
from app.repositories.account_repository import get_account as repo_get_account
from app.repositories.account_repository import list_accounts as repo_list_accounts
from app.repositories.account_repository import update_account as repo_update_account
from app.repositories.transaction_repository import sum_transactions_by_account
from app.schemas.account import AccountIn, AccountOut


def get_accounts(page: int = 1, limit: int = 10) -> list[AccountOut]:
    accounts = repo_list_accounts(page=page, limit=limit)
    result = []
    for acc in accounts:
        computed_balance = acc["balance"] + sum_transactions_by_account(acc["id"])
        result.append(AccountOut(**{**acc, "balance": computed_balance}))
    return result


def create_account(data: AccountIn):
    doc = repo_create_account(data.model_dump())
    return AccountOut(**doc)

def delete_account(account_id: int):
    try:
        repo_delete_account(account_id)
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": account_id, "deleted": True}

def update_account(account_id: int, data: AccountIn):
    try:
        doc = repo_update_account(account_id, data.model_dump())
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Account not found")
    return AccountOut(**doc)

def get_account(account_id: int) -> AccountOut:
    try:
        account = repo_get_account(account_id)
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Account not found")
    computed_balance = account["balance"] + sum_transactions_by_account(account["id"])
    return AccountOut(**{**account, "balance": computed_balance})