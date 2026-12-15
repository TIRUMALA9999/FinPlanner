"""Export feedback from audit_log into a DPO-style dataset."""

import json

from app.db.opensearch import client

result = client.search(
    index="audit_log",
    body={
        "size": 1000,
        "query": {"terms": {"action": ["feedback_up", "feedback_down"]}},
        "sort": [{"created_at": "asc"}],
    },
)

rows = []
for hit in result["hits"]["hits"]:
    source = hit["_source"]
    details = source.get("details", {})
    rows.append(
        {
            "trace_id": source["filename"],
            "rating": source["action"].replace("feedback_", ""),
            "question": details.get("question", ""),
            "answer": details.get("answer", ""),
            "user": source["user_email"],
            "created_at": source["created_at"],
        }
    )

with open("evals/feedback_dataset.json", "w") as f:
    json.dump(rows, f, indent=2)

ups = sum(1 for r in rows if r["rating"] == "up")
print(f"Exported {len(rows)} feedback rows ({ups} up, {len(rows) - ups} down)")