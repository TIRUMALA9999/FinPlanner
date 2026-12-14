"""Phase 4 Slice 2: retrieval eval.

Runs every golden-dataset question through hybrid_search and checks
whether the expected source file is in the retrieved top-4, and at
what rank. No LLM involved — this tests retrieval only.

Run from backend/:  uv run python evals/run_retrieval_eval.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.rag_service import hybrid_search

DATASET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "golden_dataset.json")


def main():
    with open(DATASET_PATH) as f:
        dataset = json.load(f)

    hits = 0
    reciprocal_rank_sum = 0.0
    answerable = 0

    for case in dataset["cases"]:
        if case["should_refuse"]:
            continue  # negative cases are tested in the answer eval
        answerable += 1

        results = hybrid_search(case["question"])
        filenames = [hit["filename"] for hit in results]

        if case["expected_source"] in filenames:
            rank = filenames.index(case["expected_source"]) + 1
            hits += 1
            reciprocal_rank_sum += 1.0 / rank
            print(f"PASS {case['id']}: {case['expected_source']} at rank {rank}")
        else:
            print(f"FAIL {case['id']}: expected {case['expected_source']}, got {filenames}")

    print()
    print(f"Hit rate: {hits}/{answerable} = {hits / answerable:.2f}")
    print(f"MRR: {reciprocal_rank_sum / answerable:.3f}")
    if hits < answerable:
        sys.exit(1)


if __name__ == "__main__":
    main()