from app.db.opensearch import client

INDEX = "transactions"


def list_transactions():
    result = client.search(index=INDEX, body={"query": {"match_all": {}}})
    return [hit["_source"] for hit in result["hits"]["hits"]]

def create(self, data: dict) -> dict:
    docs = self.list()
    next_id = max((d["id"] for d in docs), default=0) + 1
    doc = {"id": next_id, **data}
    client.index(index=INDEX, id=next_id, body=doc)
    return doc