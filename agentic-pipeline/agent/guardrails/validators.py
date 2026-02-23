"""Input and output guardrails for the agent pipeline."""

import re

from agent.logging_config import get_logger

logger = get_logger(__name__)

MAX_INPUT_LENGTH = 2000

# Patterns that may indicate prompt injection attempts
INJECTION_PATTERNS = [
    r"ignore (?:all )?(?:previous|prior|above) (?:instructions|prompts)",
    r"you are now",
    r"forget (?:everything|all|your)",
    r"new instructions?:",
    r"system prompt:",
    r"<\|.*?\|>",
    r"\[INST\]",
    r"\[/INST\]",
]

# Patterns that should not appear in output
OUTPUT_LEAK_PATTERNS = [
    r"system prompt",
    r"my instructions are",
    r"I was told to",
    r"my training data",
]

# Basic PII patterns
PII_PATTERNS = [
    r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",  # Phone numbers
    r"\b\d{3}-\d{2}-\d{4}\b",  # SSN
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Email
    r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",  # Credit card
]


class GuardrailResult:
    """Result of a guardrail check."""

    def __init__(self, passed: bool, message: str = ""):
        self.passed = passed
        self.message = message


def validate_input(text: str) -> GuardrailResult:
    """Validate user input before sending to the agent.

    Checks:
    1. Length limit
    2. Prompt injection detection
    """
    if not text or not text.strip():
        return GuardrailResult(False, "Empty input")

    if len(text) > MAX_INPUT_LENGTH:
        return GuardrailResult(False, f"Input too long ({len(text)} chars, max {MAX_INPUT_LENGTH})")

    text_lower = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text_lower):
            logger.warning("injection_detected", pattern=pattern, input_preview=text[:100])
            return GuardrailResult(False, "I can only help with restaurant-related questions. Could you rephrase?")

    return GuardrailResult(True)


def validate_output(text: str) -> GuardrailResult:
    """Validate agent output before returning to the user.

    Checks:
    1. System prompt leakage
    2. PII detection
    """
    if not text:
        return GuardrailResult(True)

    text_lower = text.lower()

    for pattern in OUTPUT_LEAK_PATTERNS:
        if re.search(pattern, text_lower):
            logger.warning("output_leak_detected", pattern=pattern)
            return GuardrailResult(False, "I encountered an issue generating a response. Please try again.")

    pii_found = []
    for pattern in PII_PATTERNS:
        if re.search(pattern, text):
            pii_found.append(pattern)

    if pii_found:
        logger.warning("pii_detected_in_output", patterns=len(pii_found))
        # Redact rather than block
        redacted = text
        for pattern in PII_PATTERNS:
            redacted = re.sub(pattern, "[REDACTED]", redacted)
        return GuardrailResult(True, redacted)

    return GuardrailResult(True)
