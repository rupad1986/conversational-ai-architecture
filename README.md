# Conversational AI Architecture

Reference architecture patterns for production conversational AI — Dialogflow CX, Vertex AI, and GCP. This repository pairs the architecture write-up with a small, runnable Python agent that demonstrates the same patterns in code.

## Run the demo

No dependencies — Python 3.10+ standard library only.

```bash
python3 -m agent.demo          # chat with the agent
python3 -m agent.demo --eval   # run the built-in evaluation suite
python3 -m unittest discover tests -v
```

Try: `check authorization AUTH-1001`, `submit a request for an MRI`,
`find a cardiologist near me`, `talk to a real person`.

## What the code demonstrates

| Pattern | Where |
|---|---|
| Intent routing with confidence + entities | `agent/intents.py` |
| Multi-step journeys, session state, slot filling | `agent/orchestrator.py` |
| Guardrails: PII redaction, scope control, output policy | `agent/guardrails.py` |
| API-first tool integration (webhook/MCP-style seam) | `agent/tools.py` |
| Evaluation harness (golden cases, pass/fail gates) | `agent/demo.py --eval`, `tests/` |
| Human handoff on low confidence or request | `agent/orchestrator.py` |

## Architecture patterns (production)

### Bot / skill orchestration
Decompose a virtual agent into skills with clear entry/exit conditions and shared session state. Multi-step journeys (e.g., authorization flows) need explicit state, failure handling, and graceful recovery when backend systems are slow or unavailable — the agent should never strand a member mid-request.

### API-first integration
Every enterprise capability sits behind a versioned API or webhook fulfillment layer. The conversational layer orchestrates; systems of record decide. This keeps the bot replaceable and the integrations testable.

### Guardrails and evaluation
Quality is proven continuously, not at launch: intent/entity tuning across varied member language, automated regression tests, telemetry-driven quality gates, and evaluation loops that catch regressions before members do. Responsible-AI controls — security, privacy, governance, HIPAA-appropriate handling — belong in platform defaults, with clear boundaries for autonomous vs. human-handled steps.

### Observability
Production agents emit structured telemetry for every turn: intent, confidence, tool calls, latency, and outcome. Dashboards and alerts (Splunk, OpenTelemetry, Cloud Logging) turn that telemetry into quality gates and release decisions.

### Platform foundations
Cloud Run / GKE for serving, Terraform for infrastructure as code, Kafka for event streaming, Vertex AI / Gemini for generative capabilities, Dialogflow CX for managed conversational orchestration.

## Background

These patterns come from owning 8 production Dialogflow CX / Vertex AI agents handling 50k–86k monthly sessions and reaching 200k+ members in a U.S. healthcare payer environment, leading cross-country teams of up to 10.

## License

MIT
