from app.repositories.transaction_repository import list_transactions
from app.schemas.transaction import TransactionOut,TransactionIn


def get_transactions():
    transactions = list_transactions()
    return [TransactionOut(**tx) for tx in transactions]

def create(self, data: TransactionIn) -> TransactionOut:
    doc = self.repo.create(data.model_dump())
    return TransactionOut(**doc)