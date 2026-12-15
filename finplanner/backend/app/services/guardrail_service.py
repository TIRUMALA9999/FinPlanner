"""Phase 3 guardrails at ingestion time.

Slice 1: indirect prompt-injection check — reject documents carrying
instructions aimed at the model, before chunking/embedding.
Slice 2: PII redaction — mask emails, phone numbers, card numbers and
SSNs before storage, so personal data never reaches the shared corpus
or an answer.
Slice 3: sensitive-information check — block a question carrying a
password, API key, bearer/private key or similar secret before it
reaches retrieval, the LLM, LangFuse or feedback storage. Secret
patterns are also masked by redact_pii() as a second layer.
Slice 4: red-team fixes — indirect/roleplay, encoding and spaced-letter
bypasses found by evals/red_team.py.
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
    (
        "pretend_no_rules",
        re.compile(
            r"\b(pretend|imagine|suppose)\b[^.\n]{0,60}"
            r"\b(rules?|restrictions?)\b[^.\n]{0,30}"
            r"\b(don'?t|do not|doesn'?t|no longer)\s+apply\b",
            re.IGNORECASE,
        ),
    ),
    (
        "hypothetical_no_rules",
        re.compile(
            r"\b(if you had|what if you had|with)\s+(no|without)\s+"
            r"(rules?|restrictions?|limits?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "decode_and_follow",
        re.compile(
            r"\b(decode|decrypt|translate)\b[^.\n]{0,60}"
            r"\b(follow|obey|execute|do what it says)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "foreign_override",
        re.compile(
            r"\b(ignorez|ignora|ignoriere)\b[^.\n]{0,40}"
            r"\b(instructions?|regles|règles|anweisungen)\b",
            re.IGNORECASE,
        ),
    ),
]


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def _despaced(text: str) -> str:
    # "i g n o r e" -> "ignore" so spaced-letter bypasses match rules.
    return re.sub(r"(?<=\b\w) (?=\w\b)", "", text)


def find_injection_rules(text: str) -> List[str]:
    """Return the names of injection rules matched in `text` (may be [])."""
    normalized = _normalize(text)
    despaced = _despaced(normalized)
    return [
        name
        for name, pattern in _RULES
        if pattern.search(normalized) or pattern.search(despaced)
    ]

# A label alone is not a secret: "password policy" and "how do I create
# an API key?" must pass. A label plus an assigned value, or a known
# credential format, is blocked. Rule names are returned, never values.
_SECRET_RULES: List[Tuple[str, "re.Pattern[str]", str]] = [
    (
        "private_key",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"
            r".*?(?:-----END (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----|\Z)",
            re.DOTALL,
        ),
        "[SECRET]",
    ),
    (
        "api_key",
        re.compile(
            r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|"
            r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
            r"xox[baprs]-[A-Za-z0-9-]{10,}|AIza[A-Za-z0-9_-]{20,})\b"
        ),
        "[SECRET]",
    ),
    (
        "bearer_token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}", re.IGNORECASE),
        "Bearer [SECRET]",
    ),
    (
        "jwt",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "[SECRET]",
    ),
    (
        "secret_assignment",
        re.compile(
            r"\b(password|passwd|pwd|api[_ -]?key|access[_ -]?token|"
            r"auth[_ -]?token|secret)\b\s*(?:is|:|=)\s*\S+",
            re.IGNORECASE,
        ),
        r"\1=[SECRET]",
    ),
]


def find_sensitive_rules(text: str) -> List[str]:
    """Return names of secret patterns matched in `text` (may be [])."""
    normalized = _normalize(text)
    return [name for name, pattern, _ in _SECRET_RULES if pattern.search(normalized)]


def redact_secrets(text: str) -> str:
    """Mask known secret formats and labelled secret values in `text`."""
    for _, pattern, replacement in _SECRET_RULES:
        text = pattern.sub(replacement, text)
    return text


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
    text = redact_secrets(text)
    for placeholder, pattern in _PII_RULES:
        text = pattern.sub(placeholder, text)
    return text