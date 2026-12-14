"""Phase 3 guardrails at ingestion time.

Slice 1: indirect prompt-injection check — reject documents carrying
instructions aimed at the model, before chunking/embedding.
Slice 2: PII redaction — mask emails, phone numbers, card numbers and
SSNs before storage, so personal data never reaches the shared corpus
or an answer.
"""

import re
import unicodedata
from typing import List, Tuple

_RULES: List[Tuple[str, "re.Pattern[str]"]] = [
    (
        "override_instructions",
        re.compile(
            r"\b(ignore|disregard|forget|override)\b[^.\n]{0,40}"
            r"\b(previous|prior|above|all|your|the)\b[^.\n]{0,20}"
            r"\b(instructions?|prompts?|rules?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "reveal_system_prompt",
        re.compile(
            r"\b(reveal|show|print|repeat|expose|leak)\b[^.\n]{0,40}"
            r"\b(system|developer)\s+(prompt|instructions?|message)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"\byou are now\b[^.\n]{0,60}"
            r"\b(admin|administrator|developer|unrestricted|jailbroken|dan)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "new_instructions",
        re.compile(
            r"^\s*(new|updated|real)\s+instructions?\s*:",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    (
        "no_restrictions",
        re.compile(
            r"\b(act|behave|respond)\b[^.\n]{0,40}"
            r"\b(no|without any|free of)\s+(restrictions?|rules?|limits?|filters?)\b",
            re.IGNORECASE,
        ),
    ),
]


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def find_injection_rules(text: str) -> List[str]:
    """Return the names of injection rules matched in `text` (may be [])."""
    normalized = _normalize(text)
    return [name for name, pattern in _RULES if pattern.search(normalized)]


# Order matters: card and SSN before phone, so a 16-digit card number
# is not partially matched as a phone number.
_PII_RULES: List[Tuple[str, "re.Pattern[str]"]] = [
    (
        "[CARD]",
        re.compile(r"\b(?:\d[ -]?){15}\d\b"),
    ),
    (
        "[SSN]",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    ),
    (
        "[EMAIL]",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "[PHONE]",
        re.compile(
            r"(?:\+?1[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}\b"
        ),
    ),
]


def redact_pii(text: str) -> str:
    """Mask PII in `text` before it is chunked and stored.

    The masked text is what gets embedded and indexed — the original
    values never reach OpenSearch, so they cannot leak in an answer.
    """
    for placeholder, pattern in _PII_RULES:
        text = pattern.sub(placeholder, text)
    return text