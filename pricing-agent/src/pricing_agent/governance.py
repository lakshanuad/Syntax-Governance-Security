"""Client for the governance permission check API."""

from __future__ import annotations

import os

import httpx


class PermissionDenied(PermissionError):
    """Raised when governance denies a pricing-agent operation."""


def require_permission(tool: str, data_label: str) -> None:
    agent_id = os.getenv("GOVERNANCE_AGENT_ID", "").strip()
    token = os.getenv("GOVERNANCE_SERVICE_TOKEN", "").strip()
    base_url = os.getenv("GOVERNANCE_API_URL", "http://localhost:8000").rstrip("/")
    if not agent_id or not token:
        raise PermissionDenied("Set GOVERNANCE_AGENT_ID and GOVERNANCE_SERVICE_TOKEN to use the pricing agent")
    try:
        response = httpx.post(
            f"{base_url}/api/v1/permissions/check",
            headers={"Authorization": f"Bearer {token}"},
            json={"agent_id": agent_id, "tool": tool, "data_label": data_label},
            timeout=5.0,
        )
        if response.status_code in (401, 403):
            raise PermissionDenied("Governance service credential is invalid, revoked, or belongs to another agent")
        response.raise_for_status()
        result = response.json()
    except PermissionDenied:
        raise
    except httpx.HTTPError as exc:
        raise PermissionDenied("Governance permission service is unavailable; operation blocked") from exc
    if not result.get("allowed"):
        raise PermissionDenied(result.get("reason", "Governance denied this operation"))
