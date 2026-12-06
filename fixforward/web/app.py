"""FixForward dashboard (FR-019): live trace, review queue, metrics."""

from __future__ import annotations

import asyncio
import json
from contextlib import AsyncExitStack
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from ..agents import Options
from ..config import ROOT, load_settings
from ..gaps import run_gap_loop
from ..run import DATA, RESULTS, open_env, run_stream
from ..store import Candidate
from ..tools_sim import load_tickets

HERE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=HERE / "templates")


class ReviewQueue:
    """Candidates wait here until a person approves, edits or rejects them in the dashboard."""

    def __init__(self) -> None:
        self.pending: dict[str, tuple[Candidate, asyncio.Future]] = {}
        self.gap_pending: dict[str, tuple[dict, asyncio.Future]] = {}

    async def wait(self, cand: Candidate) -> tuple[str, str]:
        fut = asyncio.get_running_loop().create_future()
        self.pending[cand.id] = (cand, fut)
        try:
            return await fut
        finally:
            self.pending.pop(cand.id, None)

    def decide(self, cand_id: str, decision: str, note: str, summary: str | None = None) -> None:
        if cand_id not in self.pending:
            raise KeyError(cand_id)
        cand, fut = self.pending[cand_id]
        if summary:
            cand.summary = summary
        if not fut.done():
            fut.set_result((decision, note))

    async def approve_gap(self, doc, gap) -> tuple[bool, str]:
        fut = asyncio.get_running_loop().create_future()
        key = f"G-{len(self.gap_pending) + 1}"
        self.gap_pending[key] = ({"title": doc.title, "body": doc.body_markdown, "query": gap["query"]}, fut)
        try:
            return await fut
        finally:
            self.gap_pending.pop(key, None)


class Runner:
    def __init__(self) -> None:
        self.queue = ReviewQueue()
        self.task: asyncio.Task | None = None
        self.env = None
        self.rows: list[dict] = []
        self.label = ""
        self.subscribers: set[asyncio.Queue] = set()
        self.backlog: list[dict] = []

    def broadcast(self, event: dict) -> None:
        self.backlog.append(event)
        del self.backlog[:-800]
        for q in list(self.subscribers):
            if not q.full():
                q.put_nowait(event)

    async def start(self, mode: str, limit: int, human: bool, start_at: int = 1) -> None:
        if self.task and not self.task.done():
            raise RuntimeError("a run is already in progress")
        self.rows, self.backlog = [], []
        self.task = asyncio.create_task(self._run(mode, limit, human, start_at))

    async def _run(self, mode: str, limit: int, human: bool, start_at: int) -> None:
        settings = load_settings()
        tickets = [t for t in load_tickets(DATA / "tickets.jsonl") if t.seq >= start_at]
        if limit:
            tickets = tickets[:limit]
        try:
            async with AsyncExitStack() as stack:
                env = await open_env(stack, settings, mode, Options(human_review=human, inject_errors=False))
                env.review_queue = self.queue
                self.env = env
                self.label = f"demo-{env.run_id}"
                q = env.bus.subscribe()
                pump = asyncio.create_task(self._pump(q))
                try:
                    await run_stream(env, tickets, RESULTS / self.label, on_result=self._on_result)
                finally:
                    pump.cancel()
        except Exception as exc:  # surface failures in the dashboard instead of dying silently
            self.broadcast({"kind": "error", "agent": "runner", "detail": {"error": f"{type(exc).__name__}: {exc}"}})
            raise

    async def _pump(self, q: asyncio.Queue) -> None:
        while True:
            self.broadcast(await q.get())

    def _on_result(self, row: dict) -> None:
        self.rows.append(row)
        self.broadcast({"kind": "result", "agent": "pipeline", "ticket_id": row["ticket"], "detail": row})


runner = Runner()
app = FastAPI(title="FixForward")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


@app.post("/api/run")
async def start_run(payload: dict):
    try:
        await runner.start(payload.get("mode", "meko"), int(payload.get("limit", 6)), bool(payload.get("human", True)),
                           int(payload.get("start_at", 1)))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return {"started": True}


@app.post("/api/gaps")
async def gaps(payload: dict | None = None):
    env = runner.env
    if env is None or env.meko is None:
        raise HTTPException(409, "start a Meko run first")
    conv = await env.meko.new_conversation("gap-finder", "self-learning loop", metadata={"run": env.run_id})
    result = await run_gap_loop(env, conv, approve=runner.queue.approve_gap)
    return {"gaps": result}


@app.get("/api/events")
async def events():
    q: asyncio.Queue = asyncio.Queue(maxsize=2000)
    runner.subscribers.add(q)

    async def stream():
        try:
            for e in list(runner.backlog):
                yield f"data: {json.dumps(e, default=str, ensure_ascii=False)}\n\n"
            while True:
                try:
                    e = await asyncio.wait_for(q.get(), timeout=15)
                    yield f"data: {json.dumps(e, default=str, ensure_ascii=False)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            runner.subscribers.discard(q)

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/review")
async def review_list():
    cands = [asdict(c) for c, _ in runner.queue.pending.values()]
    gap_docs = [{"id": k, **d} for k, (d, _) in runner.queue.gap_pending.items()]
    return {"candidates": cands, "gap_docs": gap_docs}


@app.post("/api/review/{cand_id}")
async def review_decide(cand_id: str, payload: dict):
    decision = payload.get("decision")
    if decision not in {"approved", "rejected", "edited"}:
        raise HTTPException(400, "decision must be approved, rejected or edited")
    if cand_id.startswith("G-"):
        entry = runner.queue.gap_pending.get(cand_id)
        if not entry:
            raise HTTPException(404, cand_id)
        if not entry[1].done():
            entry[1].set_result((decision != "rejected", payload.get("note", "")))
        return {"ok": True}
    try:
        runner.queue.decide(cand_id, decision, payload.get("note", "Reviewed in dashboard"), payload.get("summary"))
    except KeyError:
        raise HTTPException(404, cand_id)
    return {"ok": True}


@app.get("/api/metrics")
async def metrics():
    summary = RESULTS / "summary.json"
    quota = ROOT / ".fixforward" / "quota.json"
    return {
        "summary": json.loads(summary.read_text()) if summary.exists() else None,
        "quota": json.loads(quota.read_text()) if quota.exists() else {},
        "live": runner.rows,
    }
