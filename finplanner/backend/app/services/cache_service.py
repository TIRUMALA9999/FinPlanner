"""Phase 5 Slice 2b: Redis answer cache.

Fail-open like LangFuse: if Redis is down, cache reads miss and
writes are skipped — the chat still works, just slower.
Keys are namespaced "rag-cache:" so ingestion can clear only
cache entries, not everything in Redis.
"""

import json
import logging
from typing import Optional

from app.core.config import CACHE_TTL_SECONDS, REDIS_URL

logger = logging.getLogger(__name__)

_client = None
_client_tried = False
_PREFIX = "rag-cache:"


def _get_client():
    global _client, _client_tried
    if _client_tried:
        return _client
    _client_tried = True
    try:
        import redis

        _client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
        _client.ping()
    except Exception:
        logger.exception("Redis unavailable; answer cache disabled")
        _client = None
    return _client


def get_cached_answer(cache_key: str) -> Optional[dict]:
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(_PREFIX + cache_key)
        return json.loads(raw) if raw else None
    except Exception:
        logger.exception("Redis cache read failed (ignored)")
        return None


def set_cached_answer(cache_key: str, answer: str, sources: list):
    client = _get_client()
    if client is None:
        return
    try:
        client.setex(
            _PREFIX + cache_key,
            CACHE_TTL_SECONDS,
            json.dumps({"answer": answer, "sources": sources}),
        )
    except Exception:
        logger.exception("Redis cache write failed (ignored)")


def clear_answer_cache():
    client = _get_client()
    if client is None:
        return
    try:
        keys = list(client.scan_iter(match=_PREFIX + "*"))
        if keys:
            client.delete(*keys)
    except Exception:
        logger.exception("Redis cache clear failed (ignored)")