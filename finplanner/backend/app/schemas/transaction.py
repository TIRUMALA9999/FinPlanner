from datetime import date

from sqlmodel import SQLModel


class TransactionCreate(SQLModel):
    account_id: int
    amount: float
    date: date
    direction: str
    category: str
    description: str = ""


class TransactionRead(SQLModel):
    id: int
    account_id: int
    amount: float
    date: date
    direction: str
    category: str
    description: str