from app.repositories.transaction_repository import list_transactions
from app.schemas.transaction import TransactionOut


def get_transactions():
    transactions = list_transactions()
    return [TransactionOut(**tx) for tx in transactions]