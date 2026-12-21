import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_FEEDBACK_PATH = (
    BACKEND_DIR / "data" / "agent_feedback.jsonl"
)
_LOCK = threading.Lock()


def _feedback_path() -> Path:
    configured = os.getenv("AGENT_FEEDBACK_PATH")
    if configured:
        return Path(configured)
    return DEFAULT_FEEDBACK_PATH


def save_agent_feedback(
    prompt: str,
    response: str,
    tools_used: List[str],
    rating: str,
    reason: Optional[str] = None,
) -> Dict[str, object]:
    record = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "prompt": prompt,
        "response": response,
        "tools_used": tools_used,
        "rating": rating,
        "reason": reason,
    }

    path = _feedback_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    with _LOCK:
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return {
        "saved": True,
        "message": "Thanks for your feedback.",
    }