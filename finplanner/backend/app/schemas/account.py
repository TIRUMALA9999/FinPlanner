from sqlmodel import SQLModel


class AccountCreate(SQLModel):
    name: str
    account_type: str
    balance: float = 0.0


class AccountRead(SQLModel):
    id: int
    name: str
    account_type: str
    balance: float