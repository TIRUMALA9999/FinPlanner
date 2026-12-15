"""RAGAS-style metrics with a local LLM judge (Ollama)."""

import json

import requests

from app.core.config import OLLAMA_HOST, OLLAMA_MODEL


def _judge(prompt):
    res = requests.post(
        f"{OLLAMA_HOST}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        },
        timeout=300,
    )
    res.raise_for_status()
    return json.loads(res.json()["message"]["content"])


def _embed(text):
    res = requests.post(
        f"{OLLAMA_HOST}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text},
        timeout=120,
    )
    res.raise_for_status()
    return res.json()["embedding"]


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    return dot / (norm_a * norm_b)


def faithfulness(answer, contexts):
    context = "\n\n".join(contexts)
    prompt = (
        "Break the answer into individual factual claims. "
        "For each claim, decide if it is supported by the context. "
        'Reply only JSON: {"claims": [{"claim": "...", "supported": true}]}\n\n'
        f"Context:\n{context}\n\nAnswer:\n{answer}"
    )
    claims = _judge(prompt).get("claims", [])
    if not claims:
        return 0.0, []
    supported = sum(1 for c in claims if c.get("supported"))
    return supported / len(claims), claims


def answer_relevancy(question, answer):
    prompt = (
        "Generate 3 questions that this answer would be a correct answer to. "
        'Reply only JSON: {"questions": ["...", "...", "..."]}\n\n'
        f"Answer:\n{answer}"
    )
    generated = _judge(prompt).get("questions", [])
    if not generated:
        return 0.0, []
    q_vec = _embed(question)
    scores = [_cosine(q_vec, _embed(g)) for g in generated]
    return sum(scores) / len(scores), generated


def context_precision(question, contexts):
    if not contexts:
        return 0.0, []
    numbered = "\n\n".join(f"[{i}] {c}" for i, c in enumerate(contexts))
    prompt = (
        "For each numbered context chunk, decide if it is useful "
        "for answering the question. "
        'Reply only JSON: {"useful": [true, false]}\n\n'
        f"Question: {question}\n\nContexts:\n{numbered}"
    )
    useful = _judge(prompt).get("useful", [])
    if not useful:
        return 0.0, []
    return sum(1 for u in useful if u) / len(contexts), useful


def context_recall(expected_points, contexts):
    if not expected_points:
        return 1.0, []
    context = "\n\n".join(contexts)
    prompt = (
        "For each expected point (a regex pattern describing a fact), "
        "decide if the context contains that fact. "
        'Reply only JSON: {"present": [true, false]}\n\n'
        f"Expected points: {expected_points}\n\nContext:\n{context}"
    )
    present = _judge(prompt).get("present", [])
    if not present:
        return 0.0, []
    return sum(1 for p in present if p) / len(expected_points), present


def answer_similarity(answer, expected_answer):
    if not expected_answer:
        return 0.0
    return _cosine(_embed(answer), _embed(expected_answer))


def answer_correctness(answer, expected_answer):
    prompt = (
        "Compare the answer with the ground truth. Count: TP = facts in "
        "both, FP = facts only in answer, FN = facts only in ground truth. "
        'Reply only JSON: {"tp": 0, "fp": 0, "fn": 0}\n\n'
        f"Ground truth: {expected_answer}\n\nAnswer: {answer}"
    )
    counts = _judge(prompt)
    tp, fp, fn = counts.get("tp", 0), counts.get("fp", 0), counts.get("fn", 0)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    similarity = answer_similarity(answer, expected_answer)
    return 0.75 * f1 + 0.25 * similarity, {"f1": f1, "similarity": similarity}