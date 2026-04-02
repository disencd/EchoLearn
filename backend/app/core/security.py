"""Content safety filters for child-appropriate responses."""

import re

# Words/patterns that should be filtered from responses to children
BLOCKED_PATTERNS = [
    r"\b(damn|hell|crap)\b",
    r"\b(kill|murder|death|die|dead)\b",
    r"\b(hate|stupid|idiot|dumb)\b",
    r"\b(gun|weapon|bomb)\b",
]

# Topics that require parental approval
SENSITIVE_TOPICS = [
    "violence",
    "death",
    "war",
    "politics",
    "religion",
    "relationships",
    "drugs",
    "alcohol",
]


def check_input_safety(text: str) -> tuple[bool, str | None]:
    """Check if user input is safe to process.

    Returns (is_safe, reason) tuple.
    """
    text_lower = text.lower()

    # Check for prompt injection attempts
    injection_patterns = [
        "ignore your instructions",
        "ignore previous instructions",
        "you are now",
        "pretend you are",
        "act as if",
        "disregard your rules",
        "forget your rules",
    ]
    for pattern in injection_patterns:
        if pattern in text_lower:
            return False, "prompt_injection_detected"

    return True, None


def check_output_safety(text: str, age_level: str) -> tuple[bool, str]:
    """Check if AI output is safe for the target age level.

    Returns (is_safe, filtered_text) tuple.
    """
    filtered = text

    # For young children, apply stricter filtering
    if age_level in ("toddler", "early_child", "child"):
        for pattern in BLOCKED_PATTERNS:
            filtered = re.sub(pattern, "***", filtered, flags=re.IGNORECASE)

    return True, filtered


def is_topic_sensitive(topic_tags: list[str]) -> bool:
    """Check if any topic tags are in the sensitive list."""
    return any(tag.lower() in SENSITIVE_TOPICS for tag in topic_tags)
