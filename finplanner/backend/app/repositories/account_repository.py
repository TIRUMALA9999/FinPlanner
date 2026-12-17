from app.db.opensearch import client

INDEX = "accounts"


def list_accounts(page: int = 1, limit: int = 10):
    offset = (page - 1) * limit
    result = client.search(index=INDEX, body={"query": {"match_all": {}}, "sort": [{"id": "asc"}], "from": offset, "size": limit})
    return [hit["_source"] for hit in result["hits"]["hits"]]

def create_account(data):
    accounts = list_accounts(page=1, limit=1000)
    next_id = max((acc["id"] for acc in accounts), default=0) + 1
    doc = {"id": next_id, **data}
    client.index(index=INDEX, id=next_id, body=doc, refresh="wait_for")
    return doc

def delete_account(account_id):
    client.delete(index=INDEX, id=account_id, refresh="wait_for")


def update_account(account_id, data):
    client.get(index=INDEX, id=account_id)
    doc = {"id": account_id, **data}
    client.index(index=INDEX, id=account_id, body=doc, refresh="wait_for")
    return doc

def get_account(account_id: int):
    result = client.get(index=INDEX, id=account_id)
    return result["_source"]