"""Run events (AD-5): one stream feeds the dashboard (SSE) and the Postgres `steps` table."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from typing import Any

from .meko import MekoCall
from .store import Step, Store

MAX_BACKLOG = 500


def summarize(value: Any, limit: int = 600) -> Any:
    """Keep payloads small for the dashboard and the steps table."""
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + "…"
    if isinstance(value, dict):
        return {k: summarize(v, limit // 2 if isinstance(v, (dict, list)) else limit) for k, v in list(value.items())[:20]}
    if isinstance(value, list):
        return [summarize(v, limit // 2) for v in value[:8]] + (["…"] if len(value) > 8 else [])
    return value


class EventBus:
    def __init__(self, store: Store | None = None, run_id: str | None = None):
        self.store = store
        self.run_id = run_id
        self.backlog: list[dict] = []
        self._subscribers: set[asyncio.Queue] = set()
        self.current_ticket: str | None = None
        self._writes: asyncio.Queue | None = None
        self._writer: asyncio.Task | None = None

    async def _write_loop(self) -> None:
        while True:
            item = await self._writes.get()
            try:
                if isinstance(item, Step):
                    await self.store.add_step(self.run_id, item)
                else:
                    await item
            except Exception:  # a lost trace row must not stop ticket handling
                pass
            finally:
                self._writes.task_done()

    def defer(self, coro) -> None:
        """Queue a store write behind earlier ones, off the critical path."""
        self._ensure_writer()
        self._writes.put_nowait(coro)

    def _ensure_writer(self) -> None:
        if self._writer is None:
            self._writes = asyncio.Queue()
            self._writer = asyncio.create_task(self._write_loop())

    async def drain(self) -> None:
        """Wait until every step has been written to the store."""
        if self._writes is not None:
            await self._writes.join()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    async def emit(self, step: Step) -> None:
        event = asdict(step)
        event["run_id"] = self.run_id
        self.backlog.append(event)
        del self.backlog[:-MAX_BACKLOG]
        for q in list(self._subscribers):
            if not q.full():
                q.put_nowait(event)
        if self.store is not None and self.run_id is not None:
            self._ensure_writer()
            self._writes.put_nowait(step)  # Postgres writes happen off the ticket's critical path

    async def on_meko_call(self, call: MekoCall) -> None:
        """MekoClient listener: every Meko tool call becomes a step."""
        args = {k: v for k, v in call.arguments.items() if k not in {"content_base64", "content_head_base64"}}
        await self.emit(Step(
            ticket_id=self.current_ticket,
            agent=(call.agent_id or "setup"),
            kind="meko",
            detail={"tool": call.tool, "args": summarize(args), "result": summarize(call.result),
                    "ok": call.ok, "error": call.error},
            latency_ms=call.latency_ms,
            meko_tool=call.tool,
        ))
