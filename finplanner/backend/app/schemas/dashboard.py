from pydantic import BaseModel

from app.schemas.account import AccountOut
from app.schemas.transaction import TransactionOut
from app.schemas.monthly_stat import MonthlyStatOut


class DashboardOut(BaseModel):
    heading: str
    accounts: list[AccountOut]
    totalBalance: int
    upcomingTransactions: list[TransactionOut]
    inflowIncome: list[MonthlyStatOut]
    quickAccess: list[str]