from app.db.opensearch import client

INDEX = "monthly_stats"


def list_monthly_stats():
    result = client.search(index=INDEX, body={"query": {"match_all": {}}, "size": 100, "sort": [{"id": "asc"}]})
    return [hit["_source"] for hit in result["hits"]["hits"]]

