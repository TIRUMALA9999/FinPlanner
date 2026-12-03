from sqlmodel import Session

from app.models.account import Account
from app.repositories import account_repo
from app.schemas.account import AccountCreate

VALID_TYPES = ("bank", "vault", "cash")


def list_accounts(session: Session) -> list[Account]:
    return account_repo.get_all(session)


def get_account(session: Session, account_id: int) -> Account:
    account = account_repo.get_by_id(session, account_id)
    if account is None:
        raise ValueError(f"Account {account_id} not found")
    return account


def create_account(session: Session, data: AccountCreate) -> Account:
    if data.account_type not in VALID_TYPES:
        raise ValueError(f"account_type must be one of {VALID_TYPES}")
    if data.balance < 0:
        raise ValueError("balance cannot be negative")
    return account_repo.create(session, data)


def get_total_balance(session: Session) -> float:
    return sum(a.balance for a in account_repo.get_all(session))