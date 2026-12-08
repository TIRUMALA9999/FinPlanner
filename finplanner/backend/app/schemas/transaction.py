from pydantic import BaseModel


class TransactionOut(BaseModel):
    id: int
    date: str
    amount: str
    name: str
    tag: str