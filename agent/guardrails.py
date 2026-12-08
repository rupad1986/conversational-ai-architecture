"""Guardrails: input and output checks that run on every turn.

Production systems layer these around the model: PII redaction, scope
control (the bot only handles in-scope journeys), and output policy.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_PII_PATTERNS = {
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
}

_OUT_OF_SCOPE = ["diagnose", "prescribe", "medical advice", "dosage"]


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""
    redacted_text: str = ""


def check_input(text: str) -> GuardrailResult:
    """Block out-of-scope requests; redact PII before it reaches tools/logs."""
    lowered = text.lower()
    for phrase in _OUT_OF_SCOPE:
        if phrase in lowered:
            return GuardrailResult(
                allowed=False,
                reason="out_of_scope",
                redacted_text=text,
            )
    redacted = text
    for label, pattern in _PII_PATTERNS.items():
        redacted = pattern.sub(f"[{label.upper()}_REDACTED]", redacted)
    return GuardrailResult(allowed=True, redacted_text=redacted)


def check_output(text: str) -> GuardrailResult:
    """Never let the agent promise a coverage decision it cannot make."""
    lowered = text.lower()
    forbidden_promises = ["guaranteed approved", "definitely covered", "100% covered"]
    for phrase in forbidden_promises:
        if phrase in lowered:
            return GuardrailResult(allowed=False, reason="unsafe_promise")
    return GuardrailResult(allowed=True, redacted_text=text)
