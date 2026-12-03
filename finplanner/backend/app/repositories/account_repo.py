from sqlmodel import Session, select

from app.models.account import Account
from app.schemas.account import AccountCreate


def get_all(session: Session) -> list[Account]:
    return list(session.exec(select(Account)).all())


def get_by_id(session: Session, account_id: int) -> Account | None:
    return session.get(Account, account_id)


def create(session: Session, data: AccountCreate) -> Account:
    account = Account(**data.model_dump())
    session.add(account)
    session.commit()
    session.refresh(account)
    return account