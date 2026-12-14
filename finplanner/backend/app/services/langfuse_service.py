"""Phase 5: LangFuse tracing for the chat endpoint.

Fail-open: if LangFuse is down or keys are missing, tracing is a
no-op and the chat still works. PII is redacted before sending.
SDK pin: uv add "langfuse>=2,<3"  (v2 server needs SDK v2)
"""

import logging
from typing import Any, Dict, List, Optional

from app.core.config import LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY
from app.services.guardrail_service import redact_pii

logger = logging.getLogger(__name__)

_client = None
_client_tried = False


def _get_client():
    global _client, _client_tried
    if _client_tried:
        return _client
    _client_tried = True
    if not LANGFUSE_PUBLIC_KEY or not LANGFUSE_SECRET_KEY:
        logger.info("LangFuse keys not set; tracing disabled")
        return None
    try:
        from langfuse import Langfuse

        _client = Langfuse(
            public_key=LANGFUSE_PUBLIC_KEY,
            secret_key=LANGFUSE_SECRET_KEY,
            host=LANGFUSE_HOST,
        )
    except Exception:
        logger.exception("LangFuse init failed; tracing disabled")
        _client = None
    return _client


def _safe(text):
    if text is None:
        return None
    try:
        return redact_pii(text)
    except Exception:
        return text


class _Observation:
    def __init__(self, observation=None):
        self._observation = observation

    def end(self, output=None, metadata=None):
        if self._observation is None:
            return
        try:
            if isinstance(output, str):
                output = _safe(output)
            self._observation.end(output=output, metadata=metadata or {})
        except Exception:
            logger.exception("LangFuse observation end failed (ignored)")


class ChatTrace:
    def __init__(self, trace=None):
        self._trace = trace

    def span(self, name, input=None):
        if self._trace is None:
            return _Observation()
        try:
            if isinstance(input, str):
                input = _safe(input)
            return _Observation(self._trace.span(name=name, input=input))
        except Exception:
            logger.exception("LangFuse span failed (ignored)")
            return _Observation()

    def generation(self, name, model, input=None):
        if self._trace is None:
            return _Observation()
        try:
            if isinstance(input, str):
                input = _safe(input)
            return _Observation(
                self._trace.generation(name=name, model=model, input=input)
            )
        except Exception:
            logger.exception("LangFuse generation failed (ignored)")
            return _Observation()

    def finish(self, outcome, output=None, metadata=None, tags=None):
        if self._trace is None:
            return
        try:
            self._trace.update(
                output=_safe(output),
                metadata={"outcome": outcome, **(metadata or {})},
                tags=tags or [outcome],
            )
        except Exception:
            logger.exception("LangFuse trace update failed (ignored)")
        client = _get_client()
        if client is not None:
            try:
                client.flush()
            except Exception:
                logger.exception("LangFuse flush failed (ignored)")


def start_chat_trace(trace_id, question, user_email=None, name="chat-stream"):
    client = _get_client()
    if client is None:
        return ChatTrace()
    try:
        trace = client.trace(
            id=trace_id,
            name=name,
            user_id=user_email,
            input=_safe(question),
        )
        return ChatTrace(trace)
    except Exception:
        logger.exception("LangFuse trace start failed (ignored)")
        return ChatTrace()