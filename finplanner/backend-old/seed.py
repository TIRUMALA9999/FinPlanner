from app.db.opensearch import client

INDEX = "accounts"

ACCOUNTS = [
    {"id": 1, "name": "Bank Account", "balance": 23826},
    {"id": 2, "name": "Vaults", "balance": 34109},
    {"id": 3, "name": "Cash", "balance": 10320},
]


def main():
    if not client.indices.exists(INDEX):
        client.indices.create(INDEX)
    for acc in ACCOUNTS:
        client.index(index=INDEX, id=acc["id"], body=acc)
    print("seeded accounts")


if __name__ == "__main__":
    main()