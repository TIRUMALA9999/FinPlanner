"""Redis answer cache: exact + semantic.

Exact: normalized question key.
Semantic: question embedding stored; new question with cosine
similarity >= threshold reuses the cached answer.
Fail-open: if Redis is down, chat still works.
"""

import json
import math

import redis
import requests

from app.core.config import CACHE_TTL_SECONDS, OLLAMA_HOST, REDIS_URL

_client = None
SEMANTIC_THRESHOLD = 0.75
_INDEX_KEY = "rag-cache-index"


def _redis():
    global _client
    if _client is None:
        _client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    return _client


def _embed(text):
    res = requests.post(
        f"{OLLAMA_HOST}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text},
        timeout=30,
    )
    res.raise_for_status()
    return res.json()["embedding"]


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def get_cached_answer(cache_key):
    try:
        raw = _redis().get(f"rag-cache:{cache_key}")
        return json.loads(raw) if raw else None
    except Exception:
        return None


def get_semantic_cached_answer(question):
    try:
        entries = _redis().hgetall(_INDEX_KEY)
        if not entries:
            return None
        q_vec = _embed(question)
        best_key, best_score = None, 0.0
        for key, raw in entries.items():
            entry = json.loads(raw)
            score = _cosine(q_vec, entry["embedding"])
            if score > best_score:
                best_key, best_score = key, score
        print(f"semantic cache best_score={best_score:.3f} threshold={SEMANTIC_THRESHOLD}")
        if best_score >= SEMANTIC_THRESHOLD:
            return get_cached_answer(best_key)
        return None
    except Exception:
        return None


def set_cached_answer(cache_key, answer, sources):
    try:
        _redis().setex(
            f"rag-cache:{cache_key}",
            CACHE_TTL_SECONDS,
            json.dumps({"answer": answer, "sources": sources}),
        )
        _redis().hset(
            _INDEX_KEY,
            cache_key,
            json.dumps({"embedding": _embed(cache_key)}),
        )
    except Exception:
        pass


def clear_answer_cache():
    try:
        client = _redis()
        for key in client.scan_iter(match="rag-cache:*"):
            client.delete(key)
        client.delete(_INDEX_KEY)
    except Exception:
        pass