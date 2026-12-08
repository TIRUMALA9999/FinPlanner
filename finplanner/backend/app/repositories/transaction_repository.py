from app.db.opensearch import client

INDEX = "transactions"


def list_transactions():
    result = client.search(index=INDEX, body={"query": {"match_all": {}}})
    return [hit["_source"] for hit in result["hits"]["hits"]]