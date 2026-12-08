from app.db.opensearch import client

INDEX = "accounts"


def list_accounts():
    result = client.search(index=INDEX, body={"query": {"match_all": {}}})
    return [hit["_source"] for hit in result["hits"]["hits"]]

def create_account(data):
    accounts = list_accounts()
    next_id = max((acc["id"] for acc in accounts), default=0) + 1
    doc = {"id": next_id, **data}
    client.index(index=INDEX, id=next_id, body=doc)
    return doc

def delete_account(account_id):
    client.delete(index=INDEX, id=account_id)


def update_account(account_id, data):
    client.get(index=INDEX, id=account_id)
    doc = {"id": account_id, **data}
    client.index(index=INDEX, id=account_id, body=doc)
    return doc