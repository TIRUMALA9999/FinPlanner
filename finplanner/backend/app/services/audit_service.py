"""Append-only audit log: who did what to the corpus, when."""

import logging
from datetime import datetime, timezone

from app.db.opensearch import client

logger = logging.getLogger(__name__)

AUDIT_INDEX = "audit_log"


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
        logger.exception("Audit log write failed action=%s file=%s", action, filename)