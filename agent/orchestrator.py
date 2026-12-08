"""Journey orchestrator: session state + multi-step flows + handoff.

Mirrors production practice: every turn runs input guardrails, intent
detection, a stateful journey step, tool calls, then output guardrails.
Low-confidence turns escalate to a human instead of guessing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .guardrails import check_input, check_output
from .intents import detect_intent
from .tools import TOOLS

CONFIDENCE_FLOOR = 0.45


@dataclass
class Session:
    slots: dict = field(default_factory=dict)
    pending: str | None = None  # journey step awaiting a slot
    turns: int = 0


@dataclass
class AgentResponse:
    text: str
    intent: str
    confidence: float
    handoff: bool = False
    tool_used: str | None = None


class Agent:
    def __init__(self) -> None:
        self.sessions: dict[str, Session] = {}

    def _session(self, session_id: str) -> Session:
        return self.sessions.setdefault(session_id, Session())

    def handle(self, session_id: str, user_text: str) -> AgentResponse:
        session = self._session(session_id)
        session.turns += 1

        guard = check_input(user_text)
        if not guard.allowed:
            return AgentResponse(
                "I can't help with medical advice, but I can check an "
                "authorization, submit a request, or find a provider. "
                "Which would you like?",
                intent="guardrail_block",
                confidence=1.0,
            )
        text = guard.redacted_text

        # A pending slot (e.g., we asked for an auth ID) takes priority.
        if session.pending == "auth_id":
            return self._status_with_id(session, text)
        if session.pending == "procedure":
            return self._submit_with_procedure(session, text)
        if session.pending == "specialty":
            return self._providers_with_specialty(session, text)

        intent = detect_intent(text)
        if intent.name == "human_agent" or intent.confidence < CONFIDENCE_FLOOR:
            return AgentResponse(
                "Let me connect you with a representative who can help further.",
                intent=intent.name,
                confidence=intent.confidence,
                handoff=True,
            )

        handler = getattr(self, f"_do_{intent.name}", None)
        if handler is None:
            return AgentResponse(
                "I can check an authorization, submit a request, or find a "
                "provider. Which would you like?",
                intent=intent.name,
                confidence=intent.confidence,
            )
        return self._finish(handler(session, intent))

    # -- journey steps ---------------------------------------------------
    def _do_greeting(self, session: Session, intent) -> AgentResponse:
        return AgentResponse(
            "Hello! I can check an authorization, submit a request, or "
            "find a provider. How can I help?",
            intent.name, intent.confidence,
        )

    def _do_goodbye(self, session: Session, intent) -> AgentResponse:
        return AgentResponse("Thanks for chatting — take care!", intent.name, intent.confidence)

    def _do_check_authorization_status(self, session: Session, intent) -> AgentResponse:
        auth_id = intent.entities.get("auth_id")
        if not auth_id:
            session.pending = "auth_id"
            return AgentResponse(
                "Sure — what's the authorization ID? It looks like AUTH-1001.",
                intent.name, intent.confidence,
            )
        return self._status_with_id(session, auth_id)

    def _status_with_id(self, session: Session, text: str) -> AgentResponse:
        session.pending = None
        auth_id = text.strip().split()[-1].strip(".,")
        result = TOOLS["get_authorization_status"](auth_id)
        if not result["found"]:
            return AgentResponse(
                f"I couldn't find {auth_id}. Please check the ID and try again.",
                "check_authorization_status", 0.9, tool_used="get_authorization_status",
            )
        if result["status"] == "approved":
            msg = (f"{result['auth_id']} for {result['procedure']} is approved, "
                   f"valid until {result['valid_until']}.")
        elif result["status"] == "in_review":
            msg = (f"{result['auth_id']} for {result['procedure']} is in review — "
                   f"expect an update within {result['eta_days']} business days.")
        else:
            msg = (f"{result['auth_id']} for {result['procedure']} was denied "
                   f"({result['reason']}). A representative can review appeal options.")
        return AgentResponse(msg, "check_authorization_status", 0.95,
                             tool_used="get_authorization_status")

    def _do_submit_authorization(self, session: Session, intent) -> AgentResponse:
        procedure = intent.entities.get("procedure")
        if not procedure:
            session.pending = "procedure"
            return AgentResponse(
                "I can submit that. Which procedure is it for — for example, "
                "MRI, CT scan, X-ray, physical therapy, or surgery?",
                intent.name, intent.confidence,
            )
        return self._submit_with_procedure(session, procedure)

    def _submit_with_procedure(self, session: Session, text: str) -> AgentResponse:
        session.pending = None
        procedure = text.strip().strip(".,").lower()
        result = TOOLS["submit_authorization"](procedure)
        return AgentResponse(
            f"Submitted. Your authorization ID is {result['auth_id']} for "
            f"{procedure}; expect an update within {result['eta_days']} business days.",
            "submit_authorization", 0.95, tool_used="submit_authorization",
        )

    def _do_find_provider(self, session: Session, intent) -> AgentResponse:
        specialty = intent.entities.get("specialty")
        if not specialty:
            session.pending = "specialty"
            return AgentResponse(
                "Which specialty — cardiologist, dermatologist, "
                "pediatrician, or orthopedist?",
                intent.name, intent.confidence,
            )
        return self._providers_with_specialty(session, specialty)

    def _providers_with_specialty(self, session: Session, text: str) -> AgentResponse:
        session.pending = None
        specialty = text.strip().strip(".,").lower()
        result = TOOLS["find_providers"](specialty)
        if not result["providers"]:
            return AgentResponse(
                f"I don't have {specialty} listings yet. A representative can help.",
                "find_provider", 0.8, handoff=True, tool_used="find_providers",
            )
        listing = "; ".join(result["providers"])
        return AgentResponse(
            f"Here are {specialty}s near you: {listing}.",
            "find_provider", 0.95, tool_used="find_providers",
        )

    # -- output safety ----------------------------------------------------
    def _finish(self, response: AgentResponse) -> AgentResponse:
        guard = check_output(response.text)
        if not guard.allowed:
            return AgentResponse(
                "I can't confirm coverage outcomes here, but a representative "
                "can review your options.",
                response.intent, response.confidence, handoff=True,
            )
        return response
