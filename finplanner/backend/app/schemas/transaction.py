from pydantic import BaseModel


class TransactionOut(BaseModel):
    id: int
    date: str
    amount: int
    name: str
    tag: str

class TransactionIn(BaseModel):
    date: str
    amount: str
    name: str
    tag: str