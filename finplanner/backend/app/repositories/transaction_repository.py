from app.db.opensearch import client

INDEX = "transactions"


def list_transactions(page: int = 1, limit: int = 10):
    offset = (page - 1) * limit
    result = client.search(index=INDEX, body={"query": {"match_all": {}}, "sort": [{"id": "asc"}], "from": offset, "size": limit})
    return [hit["_source"] for hit in result["hits"]["hits"]]

def insert_transaction(data: dict) -> dict:
    docs = list_transactions(page=1, limit=1000)
    next_id = max((d["id"] for d in docs), default=0) + 1
    doc = {"id": next_id, **data}
    client.index(index=INDEX, id=next_id, body=doc, refresh="wait_for")
    return doc

def update_transaction(transaction_id: int, data: dict) -> dict:
    client.get(index=INDEX, id=transaction_id)
    doc = {"id": transaction_id, **data}
    client.index(index=INDEX, id=transaction_id, body=doc, refresh="wait_for")
    return doc


def delete_transaction(transaction_id: int) -> None:
    client.delete(index=INDEX, id=transaction_id, refresh="wait_for")

def sum_transactions_by_account(account_id: int) -> int:
    result = client.search(index=INDEX, body={"query": {"term": {"accountId": account_id}}, "size": 0, "aggs": {"total": {"sum": {"field": "amount"}}}})
    return int(result["aggregations"]["total"]["value"] or 0)