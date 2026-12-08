"""Conversational AI reference agent.

A small, runnable skeleton that demonstrates the production patterns from the
README: intent routing, multi-step journey orchestration with session state,
guardrails, API-first tool integration, and an evaluation harness.

Stdlib only — runs anywhere with Python 3.10+:

    python3 -m agent.demo
    python3 -m pytest tests/ -q      # or: python3 -m unittest discover tests
"""

from .orchestrator import Agent, AgentResponse
from .guardrails import GuardrailResult, check_input, check_output

__all__ = ["Agent", "AgentResponse", "GuardrailResult", "check_input", "check_output"]
