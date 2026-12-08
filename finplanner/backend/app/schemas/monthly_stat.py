from pydantic import BaseModel


class MonthlyStatOut(BaseModel):
    id: int
    label: str
    income: int
    expenses: int