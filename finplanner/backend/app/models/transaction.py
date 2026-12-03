from datetime import date

from sqlmodel import Field, SQLModel


class Transaction(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    account_id: int = Field(foreign_key="account.id")
    amount: float
    date: date
    direction: str  # inflow / outflow
    category: str  # Subscription, Supplier, Investment, Stocks
    description: str = ""
    