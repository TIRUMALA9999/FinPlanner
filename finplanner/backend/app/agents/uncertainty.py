from typing import Dict, Optional

PARTIAL_PHRASES = (
    "may be incomplete",
    "might be incomplete",
    "partial result",
    "only part of",
    "truncated",
)

UNVERIFIED_PHRASES = (
    "could not check",
    "could not verify",
    "unable to check",
    "unable to verify",
    "not found in the documents",
    "no matching document",
    "i am not sure",
    "i'm not sure",
    "not fully sure",
)


def detect_uncertainty(
    result: Dict[str, object],
) -> Optional[Dict[str, str]]:
    stopped_reason = str(result.get("stopped_reason", ""))
    response = str(result.get("response", "")).lower()

    if stopped_reason in {
        "max_steps",
        "duplicate_tool_call",
        "deadline",
        "watchdog",
    }:
        return {
            "level": "low",
            "reason": (
                "The agent stopped before completing every check, "
                "so this answer may be incomplete."
            ),
        }

    if stopped_reason == "llm_error":
        return {
            "level": "low",
            "reason": (
                "The agent could not produce a fully verified answer."
            ),
        }

    if any(phrase in response for phrase in PARTIAL_PHRASES):
        return {
            "level": "medium",
            "reason": (
                "Only part of the available information could be "
                "checked, so the result may be incomplete."
            ),
        }

    if any(phrase in response for phrase in UNVERIFIED_PHRASES):
        return {
            "level": "medium",
            "reason": (
                "The agent could not fully verify this answer from "
                "the available information."
            ),
        }

    return None


def add_uncertainty(result: Dict[str, object]) -> Dict[str, object]:
    updated = dict(result)
    updated["uncertainty"] = detect_uncertainty(result)
    return updated