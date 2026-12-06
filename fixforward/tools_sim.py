"""Diagnostic tool simulator: returns the generator's per-ticket observations for each tool call."""

from __future__ import annotations

import json
from pathlib import Path

from fixforward.domain import Ticket


class DiagnosticTools:
    """The eight diagnostic tools for one ticket. Every call is recorded in ``calls``."""

    def __init__(self, tools: list[dict], ticket: Ticket):
        self.tools = tools
        self.ticket = ticket
        self.calls: list[str] = []

    def names(self) -> list[str]:
        return [t["name"] for t in self.tools]

    def describe(self) -> str:
        return "\n".join(f"- {t['name']}: {t['description']}" for t in self.tools)

    def call(self, name: str) -> str:
        self.calls.append(name)
        if name not in self.names():
            return f"ERROR: unknown tool '{name}'. Available tools: {', '.join(self.names())}."
        observation = self.ticket.observations.get(name)
        if observation is None:
            return f"ERROR: tool '{name}' returned no data for ticket {self.ticket.id}."
        return observation


def load_tickets(path: str | Path) -> list[Ticket]:
    with Path(path).open(encoding="utf-8") as f:
        return [Ticket(**json.loads(line)) for line in f if line.strip()]


def load_catalog(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_tools(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
