"""Export feedback from audit_log as raw rows + true DPO pairs."""

import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.opensearch import client
from app.services.guardrail_service import redact_pii


def _normalize(question: str) -> str:
    return " ".join(question.strip().lower().split()).rstrip("?.! ")


def build_pairs(rows):
    """Pair an up-rated and a down-rated answer to the same question."""
    by_question = defaultdict(lambda: {"up": [], "down": []})
    for row in rows:
        key = _normalize(row["question"])
        if key and row["answer"].strip():
            by_question[key][row["rating"]].append(row)

    pairs, unpaired = [], 0
    for group in by_question.values():
        ups, downs = group["up"], group["down"]
        used_down = set()
        for up in ups:
            match = next(
                (i for i, d in enumerate(downs)
                 if i not in used_down and d["answer"].strip() != up["answer"].strip()),
                None,
            )
            if match is None:
                unpaired += 1
                continue
            used_down.add(match)
            pairs.append({
                "prompt": redact_pii(up["question"]),
                "chosen": redact_pii(up["answer"]),
                "rejected": redact_pii(downs[match]["answer"]),
            })
        unpaired += len(downs) - len(used_down)
    return pairs, unpaired


def main():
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
        rows.append({
            "trace_id": source["filename"],
            "rating": source["action"].replace("feedback_", ""),
            "question": details.get("question", ""),
            "answer": details.get("answer", ""),
            "user": source["user_email"],
            "created_at": source["created_at"],
        })

    with open("evals/feedback_dataset.json", "w") as f:
        json.dump(rows, f, indent=2)

    pairs, unpaired = build_pairs(rows)
    with open("evals/dpo_dataset.jsonl", "w") as f:
        for pair in pairs:
            f.write(json.dumps(pair) + "\n")

    ups = sum(1 for r in rows if r["rating"] == "up")
    print(f"Exported {len(rows)} feedback rows ({ups} up, {len(rows) - ups} down)")
    print(f"DPO pairs: {len(pairs)}  Unpaired feedback: {unpaired}")
    if not pairs:
        print("No DPO pairs yet: need up AND down answers to the same question.")


if __name__ == "__main__":
    main()