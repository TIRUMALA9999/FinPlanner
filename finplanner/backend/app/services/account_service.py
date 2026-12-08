from fastapi import HTTPException
from opensearchpy import NotFoundError
from app.schemas.account import AccountIn, AccountOut
from app.repositories.account_repository import create_account as repo_create_account, delete_account as repo_delete_account, list_accounts, update_account as repo_update_account


def get_accounts():
    accounts = list_accounts()
    return [AccountOut(**acc) for acc in accounts]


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