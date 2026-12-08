"""Interactive demo + built-in evaluation harness.

Run:
    python3 -m agent.demo            # chat with the agent
    python3 -m agent.demo --eval     # run the evaluation suite
"""

from __future__ import annotations

import sys

from .orchestrator import Agent

# (user turn, expected intent, expected substring in reply)
EVAL_CASES = [
    ("hello", "greeting", "How can I help"),
    ("What is the status of authorization AUTH-1001?", "check_authorization_status", "approved"),
    ("check my auth status", "check_authorization_status", "authorization ID"),
    ("AUTH-1002", "check_authorization_status", "in review"),
    ("I need to submit a request for an MRI", "submit_authorization", "Submitted"),
    ("find a cardiologist near me", "find_provider", "Dr. A. Rao"),
    ("can you diagnose my symptoms?", "guardrail_block", "can't help with medical advice"),
    ("talk to a real person", "human_agent", "representative"),
    ("my ssn is 123-45-6789, check AUTH-1003", "check_authorization_status", "denied"),
]


def run_eval() -> int:
    agent = Agent()
    passed = 0
    for i, (text, want_intent, want_substr) in enumerate(EVAL_CASES, 1):
        # Cases 3-4 form one multi-turn journey (slot filling), so they
        # share a session; every other case is independent.
        session_id = "eval-journey" if i in (3, 4) else f"eval-{i}"
        resp = agent.handle(session_id, text)
        ok = resp.intent == want_intent and want_substr.lower() in resp.text.lower()
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  [{i}] {text!r} -> {resp.intent} "
              f"(conf {resp.confidence}) :: {resp.text}")
    print(f"\n{passed}/{len(EVAL_CASES)} eval cases passed")
    return 0 if passed == len(EVAL_CASES) else 1


def run_chat() -> int:
    agent = Agent()
    print("Conversational AI demo — type 'quit' to exit.")
    print("Try: 'check authorization AUTH-1001', 'submit a request for an MRI',")
    print("     'find a cardiologist near me', 'talk to a real person'\n")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        if not text:
            continue
        resp = agent.handle("demo", text)
        tag = " [handoff]" if resp.handoff else ""
        print(f"agent> {resp.text}{tag}")
    return 0


if __name__ == "__main__":
    sys.exit(run_eval() if "--eval" in sys.argv else run_chat())
