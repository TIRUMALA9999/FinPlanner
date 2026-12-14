from opensearchpy import helpers

from app.db.opensearch import client

INDEX = "document_chunks"

INDEX_BODY = {
    "settings": {"index.knn": True},
    "mappings": {
        "properties": {
            "text": {"type": "text"},
            "embedding": {
                "type": "knn_vector",
                "dimension": 768,
                "method": {
                    "name": "hnsw",
                    "space_type": "cosinesimil",
                    "engine": "lucene",
                },
            },
            "document_id": {"type": "keyword"},
            "filename": {"type": "keyword"},
            "chunk_index": {"type": "integer"},
            "user_email": {"type": "keyword"},
            "modality": {"type": "keyword"},
            "tags": {"type": "keyword"},
            "created_at": {"type": "date"},
        }
    },
}


def ensure_index() -> None:
    if not client.indices.exists(index=INDEX):
        client.indices.create(index=INDEX, body=INDEX_BODY)


def document_exists(document_id: str) -> bool:
    result = client.count(
        index=INDEX,
        body={"query": {"term": {"document_id": document_id}}},
    )
    return result["count"] > 0


def delete_document_chunks(filename: str) -> int:
    result = client.delete_by_query(
        index=INDEX,
        body={"query": {"term": {"filename": filename}}},
        refresh=True,
    )
    return result.get("deleted", 0)


def index_chunks(chunks: list) -> int:
    actions = [{"_index": INDEX, "_source": chunk} for chunk in chunks]
    success, _ = helpers.bulk(client, actions, refresh=True)
    return success


def _hits(result: dict) -> list:
    return [
        {"id": hit["_id"], "score": hit["_score"], **hit["_source"]}
        for hit in result["hits"]["hits"]
    ]


def search_bm25(query: str, size: int = 20) -> list:
    result = client.search(
        index=INDEX,
        body={
            "size": size,
            "_source": {"excludes": ["embedding"]},
            "query": {"match": {"text": query}},
        },
    )
    return _hits(result)


def search_knn(vector: list, size: int = 20) -> list:
    result = client.search(
        index=INDEX,
        body={
            "size": size,
            "_source": {"excludes": ["embedding"]},
            "query": {
                "knn": {
                    "embedding": {
                        "vector": vector,
                        "k": size,
                    }
                }
            },
        },
    )
    return _hits(result)


def list_documents() -> list:
    result = client.search(
        index=INDEX,
        body={
            "size": 0,
            "aggs": {
                "documents": {
                    "terms": {"field": "filename", "size": 100},
                    "aggs": {
                        "uploaded_by": {"terms": {"field": "user_email", "size": 1}},
                        "latest": {"max": {"field": "created_at"}},
                    },
                }
            },
        },
    )
    documents = []
    for bucket in result["aggregations"]["documents"]["buckets"]:
        documents.append(
            {
                "filename": bucket["key"],
                "chunks": bucket["doc_count"],
                "uploaded_by": bucket["uploaded_by"]["buckets"][0]["key"]
                if bucket["uploaded_by"]["buckets"]
                else None,
                "latest_upload": bucket["latest"]["value_as_string"],
            }
        )
    return documents