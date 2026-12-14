"""Shared circuit breaker for Ollama calls (embedding + LLM).

After 3 consecutive failures, fail fast for 30 seconds instead of
making every user wait for a timeout.
"""

import logging
import time

logger = logging.getLogger(__name__)

_FAILURE_THRESHOLD = 3
_COOLDOWN_SECONDS = 30
_consecutive_failures = 0
_open_until = 0.0


def is_open() -> bool:
    return time.monotonic() < _open_until


def record_success():
    global _consecutive_failures
    _consecutive_failures = 0


def record_failure():
    global _consecutive_failures, _open_until
    _consecutive_failures += 1
    if _consecutive_failures >= _FAILURE_THRESHOLD:
        _open_until = time.monotonic() + _COOLDOWN_SECONDS
        logger.warning(
            "Circuit breaker open: %s consecutive failures, failing fast for %ss",
            _consecutive_failures,
            _COOLDOWN_SECONDS,
        )