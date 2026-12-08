from app.db.opensearch import client

INDEX = "accounts"
TX_INDEX = "transactions"
STATS_INDEX = "monthly_stats"

ACCOUNTS = [
    {"id": 1, "name": "Bank Account", "balance": 23826},
    {"id": 2, "name": "Vaults", "balance": 34109},
    {"id": 3, "name": "Cash", "balance": 10320},
]

TRANSACTIONS = [
    {"id": 1, "date": "14/11/23", "amount": "+€2.011", "name": "Company Co.", "tag": "Stocks"},
    {"id": 2, "date": "14/11/23", "amount": "+€198", "name": "Acme", "tag": "Subscription"},
    {"id": 3, "date": "15/11/23", "amount": "-€690", "name": "Streamio", "tag": "Supplier"},
    {"id": 4, "date": "15/11/23", "amount": "+€1.380", "name": "Company Co.", "tag": "Supplier"},
    {"id": 5, "date": "15/11/23", "amount": "-€8.900", "name": "Company Co.", "tag": "Investment"},
]

MONTHLY_STATS = [
    {"id": 1, "label": "1/23", "income": 55, "expenses": 30},
    {"id": 2, "label": "2/23", "income": 70, "expenses": 40},
    {"id": 3, "label": "3/23", "income": 85, "expenses": 45},
    {"id": 4, "label": "4/23", "income": 65, "expenses": 35},
    {"id": 5, "label": "5/23", "income": 90, "expenses": 50},
    {"id": 6, "label": "6/23", "income": 75, "expenses": 40},
    {"id": 7, "label": "7/23", "income": 60, "expenses": 30},
    {"id": 8, "label": "8/23", "income": 80, "expenses": 45},
    {"id": 9, "label": "1/22", "income": 70, "expenses": 35},
    {"id": 10, "label": "2/22", "income": 95, "expenses": 55},
    {"id": 11, "label": "3/22", "income": 85, "expenses": 45},
    {"id": 12, "label": "4/22", "income": 75, "expenses": 40},
    {"id": 13, "label": "5/22", "income": 65, "expenses": 35},
    {"id": 14, "label": "6/22", "income": 70, "expenses": 40},
]


def seed_index(index, docs):
    if not client.indices.exists(index=index):
        client.indices.create(index=index)
    for doc in docs:
        client.index(index=index, id=doc["id"], body=doc)


def main():
    seed_index(INDEX, ACCOUNTS)
    seed_index(TX_INDEX, TRANSACTIONS)
    seed_index(STATS_INDEX, MONTHLY_STATS)
    print("seeded accounts")
    print("seeded transactions")
    print("seeded monthly stats")


if __name__ == "__main__":
    main()