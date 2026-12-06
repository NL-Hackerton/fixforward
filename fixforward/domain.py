"""Shared data types: tickets from the generator, agent outputs, fixes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Segment = Literal["learn", "validate", "unknown"]
Team = Literal["billing", "api"]


@dataclass
class Ticket:
    id: str
    seq: int
    lang: str
    segment: Segment
    customer: str
    subject: str
    body: str
    true_root_cause: str | None  # None for "unknown" tickets
    team: Team
    # Diagnostic observations the simulator returns for this ticket: tool name -> text.
    observations: dict[str, str] = field(default_factory=dict)
    after_drift: bool = False
    # Scenario flags used by the reviewer simulator and the ablations.
    inject_wrong_fix: bool = False


@dataclass
class Fix:
    id: str
    root_cause: str
    summary: str
    steps: list[str]
    source_agent: str
    source_ticket: str
    memory_id: str | None = None
    runbook_hash: str | None = None
    status: str = "active"
    superseded_by: str | None = None
    reuse_count: int = 0
    success_count: int = 0
    reopen_count: int = 0
    graduated: bool = False
    symptoms: str = ""

    @property
    def success_rate(self) -> float:
        """Laplace-smoothed share of reuses that were not reopened."""
        return (self.success_count + 1) / (self.reuse_count + 2)

    def memory_text(self) -> str:
        steps = " ".join(f"({i}) {s}" for i, s in enumerate(self.steps, 1))
        return (f"[FIX {self.id}] Symptoms: {self.symptoms} Root cause: {self.root_cause}. {self.summary} Steps: {steps} "
                f"(learned by {self.source_agent} on ticket {self.source_ticket})")


# --- LLM output schemas ---------------------------------------------------------------------


class TriageResult(BaseModel):
    team: Team = Field(description="Which specialist owns this ticket")
    language: str = Field(description="ISO 639-1 code of the customer's language")
    summary: str = Field(description="One-sentence English restatement of the customer's problem")
    reasoning: str = Field(description="Why this team, citing ticket words or retrieved context")


class ToolRequest(BaseModel):
    tool: str
    reason: str


class DiagnosisStep(BaseModel):
    """One step of the specialist loop: either call a diagnostic tool or conclude."""

    thought: str
    action: Literal["call_tool", "conclude"]
    tool: str | None = None
    root_cause: str | None = Field(default=None, description="Root-cause id from the catalog when concluding, or 'unknown'")
    reused_fix_id: str | None = Field(default=None, description="Id of the remembered fix this conclusion reuses, if any")
    fix_summary: str | None = None
    fix_steps: list[str] = Field(default_factory=list)
    customer_reply: str | None = None

    @model_validator(mode="after")
    def _complete_conclusion(self):
        if self.action == "conclude" and self.root_cause not in (None, "unknown"):
            if not self.customer_reply or len(self.customer_reply.strip()) < 80:
                raise ValueError("customer_reply must be a complete answer to the customer (at least a few sentences)")
            if not self.fix_steps:
                raise ValueError("fix_steps must list the resolution steps")
        return self


class GapDoc(BaseModel):
    title: str
    body_markdown: str
    covers_queries: list[str]
