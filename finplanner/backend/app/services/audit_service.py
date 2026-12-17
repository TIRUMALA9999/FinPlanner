"""Append-only audit log: who did what to the corpus, when."""

import logging
from datetime import datetime, timezone

from app.db.opensearch import client

logger = logging.getLogger(__name__)

AUDIT_INDEX = "audit_log"


def _safe_log(value) -> str:
    """Strip newlines so user input cannot forge extra log lines."""
    return str(value).replace("\r", " ").replace("\n", " ")


def record(action: str, filename: str, user_email: str, details=None) -> None:
    try:
        client.index(
            index=AUDIT_INDEX,
            body={
                "action": action,
                "filename": filename,
                "user_email": user_email,
                "details": details or {},
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            refresh=True,
        )
    except Exception:
        # Audit failure must not break ingestion/deletion
        logger.exception(
            "Audit log write failed action=%s file=%s",
            _safe_log(action),
            _safe_log(filename),
        )