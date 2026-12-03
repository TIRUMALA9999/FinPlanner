from sqlmodel import Session, select

from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate


def get_all(session: Session) -> list[Transaction]:
    return list(session.exec(select(Transaction)).all())


def get_by_account(session: Session, account_id: int) -> list[Transaction]:
    statement = select(Transaction).where(Transaction.account_id == account_id)
    return list(session.exec(statement).all())


def create(session: Session, data: TransactionCreate) -> Transaction:
    transaction = Transaction(**data.model_dump())
    session.add(transaction)
    session.commit()
    session.refresh(transaction)
    return transaction