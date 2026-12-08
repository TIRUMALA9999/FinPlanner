from pydantic import BaseModel


class AccountIn(BaseModel):
    name: str
    balance: int


class AccountOut(BaseModel):
    id: int
    name: str
    balance: int