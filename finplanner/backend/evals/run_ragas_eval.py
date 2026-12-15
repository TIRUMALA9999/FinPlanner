"""RAGAS-style eval over the golden dataset.

Run from backend/:  uv run python evals/run_ragas_eval.py
"""

import asyncio
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import RERANK_SCORE_THRESHOLD
from app.schemas.chat import ChatIn
from app.services.chat_service import stream_reply
from app.services.rag_service import hybrid_search
from evals.ragas_metrics import (
    answer_correctness,
    answer_relevancy,
    answer_similarity,
    context_precision,
    context_recall,
    faithfulness,
)

DATASET_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "golden_dataset.json"
)

NOISE_CHUNK = (
    "The office cafeteria serves lunch from 11am to 2pm. "
    "Parking permits cost 50 dollars per month."
)


def build_prompt(question, hits):
    context_blocks = [
        f"[{hit['filename']}#{hit['chunk_index']}]\n{hit['text']}" for hit in hits
    ]
    context = "\n\n".join(context_blocks)
    return (
        "Answer the question using only the context below. "
        "Cite sources like [filename#chunk].\n\n"
        f"<context>\n{context}\n</context>\n\n"
        f"Question: {question}"
    )


async def generate(prompt):
    answer = ""
    async for line in stream_reply(ChatIn(prompt=prompt)):
        payload = json.loads(line)
        answer += payload.get("response", "")
    return answer


async def ask(question):
    hits = hybrid_search(question)
    relevant = [
        hit
        for hit in hits
        if hit.get("rerank_score") is None
        or hit["rerank_score"] >= RERANK_SCORE_THRESHOLD
    ]
    if not relevant:
        return "", [], []
    answer = await generate(build_prompt(question, relevant))
    contexts = [hit["text"] for hit in relevant]
    return answer, contexts, relevant


async def noise_sensitivity(case, relevant):
    noisy_hits = relevant + [
        {"filename": "noise.md", "chunk_index": 0, "text": NOISE_CHUNK}
    ]
    noisy_answer = await generate(build_prompt(case["question"], noisy_hits))
    missing = [
        point
        for point in case["expected_points"]
        if not re.search(point, noisy_answer, re.IGNORECASE)
    ]
    return 0.0 if not missing else 1.0


async def main():
    with open(DATASET_PATH) as f:
        dataset = json.load(f)

    totals = {"faith": [], "rel": [], "prec": [], "rec": [],
              "corr": [], "sim": [], "noise": []}
    for case in dataset["cases"]:
        if case["should_refuse"]:
            continue
        answer, contexts, relevant = await ask(case["question"])
        faith_score, claims = faithfulness(answer, contexts)
        rel_score, _ = answer_relevancy(case["question"], answer)
        prec_score, _ = context_precision(case["question"], contexts)
        rec_score, _ = context_recall(case["expected_points"], contexts)
        corr_score, _ = answer_correctness(answer, case["expected_answer"])
        sim_score = answer_similarity(answer, case["expected_answer"])
        noise_score = await noise_sensitivity(case, relevant)
        for name, score in [
            ("faith", faith_score), ("rel", rel_score),
            ("prec", prec_score), ("rec", rec_score),
            ("corr", corr_score), ("sim", sim_score),
            ("noise", noise_score),
        ]:
            totals[name].append(score)
        print(
            f"{case['id']}: faith={faith_score:.2f} rel={rel_score:.2f} "
            f"prec={prec_score:.2f} rec={rec_score:.2f} "
            f"corr={corr_score:.2f} sim={sim_score:.2f} "
            f"noise={noise_score:.2f}"
        )

    print()
    for name, scores in totals.items():
        if scores:
            print(f"Average {name}: {sum(scores) / len(scores):.2f}")


if __name__ == "__main__":
    asyncio.run(main())