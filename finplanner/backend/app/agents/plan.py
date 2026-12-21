import re
from typing import Dict, List, Tuple

Intent = Tuple[str, str, Tuple[str, ...]]

INTENTS: Tuple[Intent, ...] = (
    (
        "balance",
        "Check your account balances.",
        ("balance", "balances", "how much money do i have"),
    ),
    (
        "spending",
        "Check your spending for the requested period.",
        ("spend", "spent", "spending", "expenses", "expense"),
    ),
    (
        "transactions",
        "Look up the matching transactions.",
        ("transaction", "transactions", "latest payment", "recent payment"),
    ),
    (
        "analysis",
        "Analyze matching transactions and calculate totals.",
        (
            "how much did i receive",
            "how much have i received",
            "total received",
            "breakdown",
            "compare",
            "by company",
            "by category",
            "by tag",
            "invested in",
            "received from",
        ),
    ),
    (
        "documents",
        "Search your documents for relevant information.",
        ("document", "documents", "policy", "file says", "pdf"),
    ),
    (
        "audio",
        "Generate the requested audio.",
        ("generate audio", "create audio", "say:", "speak", "read aloud"),
    ),
    (
        "image",
        "Generate the requested image.",
        ("generate an image", "generate image", "create an image", "draw"),
    ),
)

WRITE_WORDS = (
    "add transaction",
    "create transaction",
    "delete transaction",
    "delete my",
    "update transaction",
    "transfer money",
    "pay ",
    "make a payment",
)

MULTI_STEP_WORDS = (" and ", " then ", " also ", " after that ", " plus ")


def _contains_phrase(text: str, phrase: str) -> bool:
    return phrase in text


def _detected_intents(prompt: str) -> List[Intent]:
    text = " " + re.sub(r"\s+", " ", prompt.strip().lower()) + " "
    detected: List[Intent] = []

    for intent in INTENTS:
        if any(_contains_phrase(text, phrase) for phrase in intent[2]):
            detected.append(intent)

    names = {intent[0] for intent in detected}
    if "analysis" in names and "transactions" in names:
        detected = [intent for intent in detected if intent[0] != "transactions"]

    return detected


def build_agent_plan(prompt: str) -> Dict[str, object]:
    clean_prompt = prompt.strip()
    text = " " + clean_prompt.lower() + " "
    intents = _detected_intents(clean_prompt)
    names = [intent[0] for intent in intents]

    is_write = any(word in text for word in WRITE_WORDS)
    is_media = "audio" in names or "image" in names
    is_multi_intent = len(intents) >= 2
    has_multi_step_word = any(word in text for word in MULTI_STEP_WORDS)
    is_complex = is_write or is_media or is_multi_intent or (
        has_multi_step_word and len(intents) >= 1 and len(clean_prompt) > 80
    )

    if not is_complex:
        return {
            "requires_preview": False,
            "risk_level": "low",
            "steps": [],
            "reason": "Simple read-only request.",
        }

    steps = [intent[1] for intent in intents]

    if is_write:
        steps.append("Show the exact change for your confirmation before saving.")
    if not steps:
        steps.append("Review the request and complete the requested steps.")
    steps.append("Return the final result.")

    if is_write:
        risk_level = "high"
        reason = "This request may change your data."
    elif is_media:
        risk_level = "medium"
        reason = "This request will generate media."
    elif is_multi_intent:
        risk_level = "medium"
        reason = "This request needs more than one check."
    else:
        risk_level = "medium"
        reason = "This request has multiple steps."

    return {
        "requires_preview": True,
        "risk_level": risk_level,
        "steps": steps,
        "reason": reason,
    }