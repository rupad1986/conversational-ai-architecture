"""API-first tool integration.

Tools are plain functions behind a small registry — the same seam a
webhook fulfillment layer (Dialogflow CX) or MCP tool server exposes.
Each tool returns structured data; the orchestrator turns it into language.
"""

from __future__ import annotations

# In-memory stand-ins for enterprise systems of record.
_AUTHORIZATIONS = {
    "AUTH-1001": {"status": "approved", "procedure": "MRI", "valid_until": "2027-03-31"},
    "AUTH-1002": {"status": "in_review", "procedure": "physical therapy", "eta_days": 3},
    "AUTH-1003": {"status": "denied", "procedure": "surgery", "reason": "documentation"},
}

_PROVIDERS = {
    "cardiologist": ["Dr. A. Rao — Downtown Clinic", "Dr. M. Lee — Heart Center"],
    "dermatologist": ["Dr. S. Patel — Skin Care Center"],
    "pediatrician": ["Dr. J. Kim — Kids First Pediatrics"],
    "orthopedist": ["Dr. R. Gomez — OrthoCare"],
}


def get_authorization_status(auth_id: str) -> dict:
    record = _AUTHORIZATIONS.get(auth_id.upper())
    if record is None:
        return {"found": False, "auth_id": auth_id}
    return {"found": True, "auth_id": auth_id.upper(), **record}


def submit_authorization(procedure: str) -> dict:
    new_id = f"AUTH-{1000 + len(_AUTHORIZATIONS) + 1}"
    _AUTHORIZATIONS[new_id] = {"status": "in_review", "procedure": procedure, "eta_days": 5}
    return {"auth_id": new_id, "status": "in_review", "eta_days": 5}


def find_providers(specialty: str) -> dict:
    return {"specialty": specialty, "providers": _PROVIDERS.get(specialty.lower(), [])}


TOOLS = {
    "get_authorization_status": get_authorization_status,
    "submit_authorization": submit_authorization,
    "find_providers": find_providers,
}
