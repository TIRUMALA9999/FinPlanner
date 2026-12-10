from pydantic import BaseModel


class TransactionIn(BaseModel):
    date: str
    amount: int
    name: str
    tag: str
    accountId: int


class TransactionOut(BaseModel):
    id: int
    date: str
    amount: int
    name: str
    tag: str
    accountId: int