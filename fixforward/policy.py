"""Per-agent datapack allow-lists (FR-017).

Meko isolates data per datapack. FixForward gives each agent only the datapacks it
needs: candidates waiting for review sit in a staging datapack nobody searches, and
billing records sit in a datapack only the billing specialist and the curator reach.
"""

from __future__ import annotations

from dataclasses import dataclass

SHARED = "shared"
STAGING = "staging"
BILLING = "billing"

ALLOWED: dict[str, frozenset[str]] = {
    "triage": frozenset({SHARED}),
    "api-specialist": frozenset({SHARED}),
    "billing-specialist": frozenset({SHARED, BILLING}),
    "reviewer": frozenset({SHARED, STAGING}),
    "curator": frozenset({SHARED, STAGING, BILLING}),
    "gap-finder": frozenset({SHARED}),
    "setup": frozenset({SHARED, STAGING, BILLING}),
}

# Tools that change shared context; only the curator (and setup) may call them (AD-2).
WRITE_TOOLS = frozenset({
    "memory_add", "memory_update", "memory_promote", "memory_delete_by_id", "memory_delete_all",
    "artifact_put", "knowledgebase_upload_document", "knowledgebase_delete_document",
})
WRITERS = frozenset({"curator", "setup"})


class PolicyViolation(PermissionError):
    pass


@dataclass(frozen=True)
class Datapacks:
    """Maps the logical datapack roles to the Meko datapack ids of this deployment."""

    shared: str
    staging: str
    billing: str

    def id_for(self, role: str) -> str:
        return {SHARED: self.shared, STAGING: self.staging, BILLING: self.billing}[role]

    def role_of(self, datapack_id: str) -> str | None:
        for role in (SHARED, STAGING, BILLING):
            if self.id_for(role) == datapack_id:
                return role
        return None


def check(agent_id: str, tool: str, datapack_role: str | None) -> None:
    base = agent_id.split(":", 1)[0]
    allowed = ALLOWED.get(base)
    if allowed is None:
        raise PolicyViolation(f"unknown agent {agent_id!r}")
    if datapack_role is not None and datapack_role not in allowed:
        raise PolicyViolation(f"{agent_id} may not use the {datapack_role} datapack")
    if tool in WRITE_TOOLS and base not in WRITERS:
        raise PolicyViolation(f"{agent_id} may not call {tool}; only the curator writes shared context")
