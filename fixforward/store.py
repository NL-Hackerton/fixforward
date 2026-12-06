"""Operational store: tickets, steps, fixes, review candidates and knowledge gaps (AD-3).

`PgStore` writes to Postgres (the AMP database inside the shared Meko datapack, or any
DATABASE_URL). `MemoryStore` keeps the same records in process for tests and for quick
local runs without a database.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from .domain import Fix, Ticket

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


@dataclass
class Candidate:
    id: str
    ticket_id: str
    proposed_by: str
    root_cause: str
    summary: str
    steps: list[str]
    staging_memory_id: str | None = None
    decision: str = "pending"
    reviewer: str | None = None
    reviewer_note: str | None = None


@dataclass
class Step:
    ticket_id: str | None
    agent: str
    kind: str
    detail: dict[str, Any]
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    meko_tool: str | None = None
    at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Store(Protocol):
    async def start_run(self, run_id: str, mode: str, backend: str, model: str, options: dict) -> None: ...
    async def finish_run(self, run_id: str) -> None: ...
    async def save_ticket(self, run_id: str, ticket: Ticket, **fields: Any) -> None: ...
    async def add_step(self, run_id: str, step: Step) -> None: ...
    async def save_fix(self, run_id: str, fix: Fix) -> None: ...
    async def fixes(self, run_id: str) -> list[Fix]: ...
    async def save_candidate(self, run_id: str, cand: Candidate) -> None: ...
    async def pending_candidates(self, run_id: str) -> list[Candidate]: ...
    async def save_gap(self, run_id: str, gap: dict) -> int: ...
    async def update_gap(self, gap_id: int, **fields: Any) -> None: ...


class MemoryStore:
    def __init__(self) -> None:
        self.runs: dict[str, dict] = {}
        self.tickets: dict[tuple[str, str], dict] = {}
        self.steps: dict[str, list[Step]] = {}
        self._fixes: dict[str, dict[str, Fix]] = {}
        self.candidates: dict[str, dict[str, Candidate]] = {}
        self.gaps: dict[int, dict] = {}

    async def start_run(self, run_id, mode, backend, model, options):
        self.runs[run_id] = {"mode": mode, "backend": backend, "model": model, "options": options}

    async def finish_run(self, run_id):
        self.runs[run_id]["finished"] = True

    async def save_ticket(self, run_id, ticket, **fields):
        row = self.tickets.setdefault((run_id, ticket.id), {"ticket": ticket})
        row.update(fields)

    async def add_step(self, run_id, step):
        self.steps.setdefault(run_id, []).append(step)

    async def save_fix(self, run_id, fix):
        self._fixes.setdefault(run_id, {})[fix.id] = fix

    async def fixes(self, run_id):
        return list(self._fixes.get(run_id, {}).values())

    async def save_candidate(self, run_id, cand):
        self.candidates.setdefault(run_id, {})[cand.id] = cand

    async def pending_candidates(self, run_id):
        return [c for c in self.candidates.get(run_id, {}).values() if c.decision == "pending"]

    async def save_gap(self, run_id, gap):
        gap_id = len(self.gaps) + 1
        self.gaps[gap_id] = {"run_id": run_id, **gap}
        return gap_id

    async def update_gap(self, gap_id, **fields):
        self.gaps[gap_id].update(fields)


class PgStore:
    """Postgres-backed store. One connection, statements are short and sequential per run."""

    def __init__(self, conninfo: str):
        self.conninfo = conninfo
        self._conn = None

    async def open(self) -> "PgStore":
        import psycopg

        self._conn = await psycopg.AsyncConnection.connect(self.conninfo, autocommit=True, connect_timeout=20)
        await self.migrate()
        return self

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()

    async def migrate(self) -> None:
        await self._conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        done = {r[0] for r in await (await self._conn.execute("SELECT name FROM schema_migrations")).fetchall()}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name in done:
                continue
            async with self._conn.transaction():
                await self._conn.execute(path.read_text())
                await self._conn.execute("INSERT INTO schema_migrations(name) VALUES (%s)", (path.name,))

    async def start_run(self, run_id, mode, backend, model, options):
        await self._conn.execute(
            "INSERT INTO runs(id, mode, backend, model, options) VALUES (%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
            (run_id, mode, backend, model, json.dumps(options)),
        )

    async def finish_run(self, run_id):
        await self._conn.execute("UPDATE runs SET finished_at = now() WHERE id = %s", (run_id,))

    async def save_ticket(self, run_id, ticket, **fields):
        await self._conn.execute(
            """INSERT INTO tickets(run_id, id, seq, lang, segment, customer, subject, body, true_root_cause)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (run_id, id) DO NOTHING""",
            (run_id, ticket.id, ticket.seq, ticket.lang, ticket.segment, ticket.customer, ticket.subject,
             ticket.body, ticket.true_root_cause),
        )
        allowed = {"status", "predicted_root_cause", "reused_fix_id", "reply", "conversation_id"}
        sets = {k: v for k, v in fields.items() if k in allowed}
        if sets:
            cols = ", ".join(f"{k} = %s" for k in sets)
            await self._conn.execute(
                f"UPDATE tickets SET {cols}, updated_at = now() WHERE run_id = %s AND id = %s",
                (*sets.values(), run_id, ticket.id),
            )

    async def add_step(self, run_id, step):
        await self._conn.execute(
            """INSERT INTO steps(run_id, ticket_id, agent, kind, detail, input_tokens, output_tokens, latency_ms, meko_tool)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (run_id, step.ticket_id, step.agent, step.kind, json.dumps(step.detail, ensure_ascii=False, default=str),
             step.input_tokens, step.output_tokens, step.latency_ms, step.meko_tool),
        )

    async def save_fix(self, run_id, fix):
        await self._conn.execute(
            """INSERT INTO fixes(id, run_id, memory_id, root_cause, summary, runbook_hash, source_agent, source_ticket,
                                 status, superseded_by, reuse_count, success_count, reopen_count, graduated_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, CASE WHEN %s THEN now() END)
               ON CONFLICT (id) DO UPDATE SET memory_id = EXCLUDED.memory_id, runbook_hash = EXCLUDED.runbook_hash,
                 status = EXCLUDED.status, superseded_by = EXCLUDED.superseded_by,
                 reuse_count = EXCLUDED.reuse_count, success_count = EXCLUDED.success_count,
                 reopen_count = EXCLUDED.reopen_count,
                 graduated_at = COALESCE(fixes.graduated_at, EXCLUDED.graduated_at)""",
            (fix.id, run_id, fix.memory_id, fix.root_cause, fix.summary, fix.runbook_hash, fix.source_agent,
             fix.source_ticket, fix.status, fix.superseded_by, fix.reuse_count, fix.success_count,
             fix.reopen_count, fix.graduated),
        )

    async def fixes(self, run_id):
        rows = await (await self._conn.execute(
            """SELECT id, memory_id, root_cause, summary, runbook_hash, source_agent, source_ticket, status,
                      superseded_by, reuse_count, success_count, reopen_count, graduated_at IS NOT NULL
               FROM fixes WHERE run_id = %s""", (run_id,))).fetchall()
        return [Fix(id=r[0], memory_id=r[1], root_cause=r[2], summary=r[3], steps=[], runbook_hash=r[4],
                    source_agent=r[5], source_ticket=r[6], status=r[7], superseded_by=r[8], reuse_count=r[9],
                    success_count=r[10], reopen_count=r[11], graduated=r[12]) for r in rows]

    async def save_candidate(self, run_id, cand):
        await self._conn.execute(
            """INSERT INTO fix_candidates(id, run_id, ticket_id, proposed_by, root_cause, summary, steps,
                                          staging_memory_id, decision, reviewer, reviewer_note, decided_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, CASE WHEN %s <> 'pending' THEN now() END)
               ON CONFLICT (id) DO UPDATE SET decision = EXCLUDED.decision, reviewer = EXCLUDED.reviewer,
                 reviewer_note = EXCLUDED.reviewer_note, staging_memory_id = EXCLUDED.staging_memory_id,
                 root_cause = EXCLUDED.root_cause, summary = EXCLUDED.summary, steps = EXCLUDED.steps,
                 decided_at = EXCLUDED.decided_at""",
            (cand.id, run_id, cand.ticket_id, cand.proposed_by, cand.root_cause, cand.summary,
             json.dumps(cand.steps), cand.staging_memory_id, cand.decision, cand.reviewer, cand.reviewer_note,
             cand.decision),
        )

    async def pending_candidates(self, run_id):
        rows = await (await self._conn.execute(
            """SELECT id, ticket_id, proposed_by, root_cause, summary, steps, staging_memory_id
               FROM fix_candidates WHERE run_id = %s AND decision = 'pending' ORDER BY created_at""",
            (run_id,))).fetchall()
        return [Candidate(id=r[0], ticket_id=r[1], proposed_by=r[2], root_cause=r[3], summary=r[4],
                          steps=list(r[5] or []), staging_memory_id=r[6]) for r in rows]

    async def save_gap(self, run_id, gap):
        row = await (await self._conn.execute(
            """INSERT INTO kb_gaps(run_id, query, band, todo_id, log_id, doc_title)
               VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
            (run_id, gap.get("query", ""), gap.get("band"), gap.get("todo_id"), gap.get("log_id"),
             gap.get("doc_title")))).fetchone()
        return int(row[0])

    async def update_gap(self, gap_id, **fields):
        allowed = {"doc_key", "doc_title", "decision", "verify_outcome"}
        sets = {k: v for k, v in fields.items() if k in allowed}
        if sets:
            cols = ", ".join(f"{k} = %s" for k in sets)
            await self._conn.execute(f"UPDATE kb_gaps SET {cols} WHERE id = %s", (*sets.values(), gap_id))


def step_dict(step: Step) -> dict:
    return asdict(step)
