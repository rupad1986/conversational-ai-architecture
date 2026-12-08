"""Intent routing.

In production this layer is Dialogflow CX / an LLM classifier. Here a
transparent keyword scorer stands in so the whole project runs offline,
while the interface (text -> Intent with confidence + entities) matches
what a managed NLU service returns.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Intent:
    name: str
    confidence: float
    entities: dict = field(default_factory=dict)


# intent -> (keywords, entity extractors)
_PATTERNS: dict[str, tuple[list[str], dict[str, str]]] = {
    "check_authorization_status": (
        ["authorization", "auth status", "approved", "pending approval", "prior auth"],
        {"auth_id": r"\bAUTH-\d+\b"},
    ),
    "submit_authorization": (
        ["submit", "request authorization", "new authorization", "need approval for"],
        {"procedure": r"\b(MRI|CT scan|X-ray|physical therapy|surgery)\b"},
    ),
    "find_provider": (
        ["find a doctor", "provider", "near me", "specialist", "clinic"],
        {"specialty": r"\b(cardiologist|dermatologist|pediatrician|orthopedist)\b"},
    ),
    "human_agent": (
        ["human", "agent", "representative", "talk to someone", "real person"],
        {},
    ),
    "greeting": (["hello", "hi", "hey", "good morning"], {}),
    "goodbye": (["bye", "goodbye", "thanks, that's all", "that's all"], {}),
}


def detect_intent(text: str) -> Intent:
    lowered = text.lower()
    # A bare authorization ID is a strong signal on its own.
    auth_match = re.search(r"\bAUTH-\d+\b", text, re.IGNORECASE)
    if auth_match and not any(kw in lowered for kw in ("submit", "request authorization", "new authorization")):
        return Intent("check_authorization_status", 0.9, {"auth_id": auth_match.group(0).upper()})
    best_name, best_score, best_entities = "fallback", 0.0, {}
    for name, (keywords, extractors) in _PATTERNS.items():
        hits = sum(1 for kw in keywords if kw in lowered)
        if hits == 0:
            continue
        score = min(0.55 + 0.15 * hits, 0.98)
        entities = {}
        for entity, pattern in extractors.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                entities[entity] = match.group(0)
        if score > best_score:
            best_name, best_score, best_entities = name, score, entities
    if best_name == "fallback":
        return Intent("fallback", 0.30, {})
    return Intent(best_name, round(best_score, 2), best_entities)
