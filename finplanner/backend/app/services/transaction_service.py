from sqlmodel import Session

from app.models.transaction import Transaction
from app.repositories import account_repo, transaction_repo
from app.schemas.transaction import TransactionCreate


def list_transactions(session: Session) -> list[Transaction]:
    return transaction_repo.get_all(session)


def create_transaction(session: Session, data: TransactionCreate) -> Transaction:
    account = account_repo.get_by_id(session, data.account_id)
    if account is None:
        raise ValueError(f"Account {data.account_id} not found")
    if data.direction not in ("inflow", "outflow"):
        raise ValueError("direction must be inflow or outflow")
    if data.amount <= 0:
        raise ValueError("amount must be greater than 0")

    if data.direction == "inflow":
        account.balance += data.amount
    else:
        account.balance -= data.amount
    session.add(account)
    return transaction_repo.create(session, data)


def get_summary(session: Session) -> dict[str, float]:
    inflow = 0.0
    outflow = 0.0
    for t in transaction_repo.get_all(session):
        if t.direction == "inflow":
            inflow += t.amount
        else:
            outflow += t.amount
    return {"total_inflow": inflow, "total_outflow": outflow}