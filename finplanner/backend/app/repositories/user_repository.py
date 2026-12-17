from typing import Optional

from app.db.opensearch import client

INDEX = "users"


def list_users() -> list:
    result = client.search(index=INDEX, body={"query": {"match_all": {}}, "size": 1000, "sort": [{"id": "asc"}]})
    return [hit["_source"] for hit in result["hits"]["hits"]]


def get_user_by_email(email: str) -> Optional[dict]:
    result = client.search(index=INDEX, body={"query": {"term": {"email": email}}})
    hits = result["hits"]["hits"]
    if not hits:
        return None
    return hits[0]["_source"]


def insert_user(data: dict) -> dict:
    users = list_users()
    next_id = max([u["id"] for u in users], default=0) + 1
    data["id"] = next_id
    client.index(index=INDEX, id=next_id, body=data, refresh="wait_for")
    return data