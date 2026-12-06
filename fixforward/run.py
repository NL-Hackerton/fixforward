"""Build an environment from settings and run a ticket stream; write results/."""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import uuid
from contextlib import AsyncExitStack
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .agents import Env, Options, TicketResult
from .config import ROOT, Settings, load_settings
from .events import EventBus
from .llm import LLM, OpenAIBackend
from .meko import McpTransport, MekoClient, QuotaMeter
from .pipeline import process_ticket
from .policy import Datapacks
from .store import MemoryStore, PgStore
from .tools_sim import load_catalog, load_tickets, load_tools

DATA = ROOT / "data" / "generated"
RESULTS = ROOT / "results"


def load_state(settings: Settings) -> dict:
    return json.loads(settings.state_file.read_text()) if settings.state_file.exists() else {}


def docs_text(folder: Path) -> str:
    return "\n\n".join(f"## {p.stem}\n{p.read_text()}" for p in sorted(folder.glob("*.md")))


async def open_env(stack: AsyncExitStack, settings: Settings, mode: str, options: Options, *,
                   docs: str = "docs", use_db: bool = True, run_id: str | None = None) -> Env:
    run_id = run_id or f"{mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:4]}"
    store = MemoryStore()
    if use_db and settings.database_url:
        store = await PgStore(settings.database_url).open()
        stack.push_async_callback(store.close)
    bus = EventBus(store, run_id)
    llm = LLM(OpenAIBackend(settings.llm_base_url, settings.llm_api_key, settings.llm_reasoning_effort), settings.llm_model)
    catalog = {c["id"]: c for c in load_catalog(DATA / "catalog.json")}
    env = Env(mode=mode, llm=llm, store=store, bus=bus, run_id=run_id,
              taxonomy=(DATA / "taxonomy.md").read_text(), tools_spec=load_tools(DATA / "tools.json"),
              catalog=catalog, options=options)
    if mode == "baseline":
        env.docs_text = docs_text(DATA / docs)
    else:
        state = load_state(settings)
        dps = state.get("datapacks") or {}
        if not all(k in dps for k in ("shared", "staging", "billing")):
            raise SystemExit("Run `make setup` first: datapacks are not provisioned.")
        transport = await stack.enter_async_context(McpTransport(settings.meko_url, settings.meko_api_key))
        meter = QuotaMeter(ROOT / ".fixforward" / "quota.json", stop_ratio=settings.quota_stop_ratio)
        meko = MekoClient(transport, backend=settings.meko_backend, meter=meter,
                          datapacks=Datapacks(dps["shared"], dps["staging"], dps["billing"]))
        meko.listeners.append(bus.on_meko_call)
        env.meko = meko
        env.staging_conversation = await meko.new_conversation("curator", f"staging {run_id}",
                                                               metadata={"run": run_id})
    await store.start_run(run_id, mode, settings.meko_backend if mode != "baseline" else "none",
                          settings.llm_model, asdict(options))
    return env


def result_row(t, r: TicketResult) -> dict:
    return {
        "ticket": r.ticket_id, "seq": t.seq, "segment": t.segment, "lang": t.lang, "after_drift": t.after_drift,
        "true_root_cause": t.true_root_cause, "predicted": r.predicted_root_cause, "correct": r.correct,
        "reopened": r.reopened, "reused_fix": r.reused_fix_id, "reuse_source_agent": (r.reuse_source or {}).get("agent"),
        "wrong_reuse": r.wrong_reuse, "tool_calls": r.tool_calls, "llm_calls": r.usage.calls,
        "input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens, "meko_calls": r.meko_calls,
        "seconds": round(r.seconds, 2), "time_to_answer": round(r.time_to_answer, 2), "decision": r.candidate_decision, "stored_fix": r.stored_fix_id,
        "inject_wrong_fix": t.inject_wrong_fix, "match_quality": r.retrieval.get("match_quality"),
        "reply": r.reply[:2000],
    }


async def run_stream(env: Env, tickets, out_dir: Path, on_result=None) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tickets.jsonl").unlink(missing_ok=True)
    rows = []
    for i, t in enumerate(tickets):
        if i + 1 < len(tickets):
            env.prefetch(tickets[i + 1])
        r = await process_ticket(env, t)
        row = result_row(t, r)
        rows.append(row)
        if on_result:
            on_result(row)
        with open(out_dir / "tickets.jsonl", "a") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    await env.bus.drain()
    await env.store.finish_run(env.run_id)
    with open(out_dir / "tickets.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    meta = {"run_id": env.run_id, "mode": env.mode, "model": env.llm.model, "options": asdict(env.options),
            "backend": env.meko.backend if env.meko else "none",
            "quota": env.meko.meter.snapshot() if env.meko and env.meko.meter else None,
            "fixes": [asdict(f) for f in env.fixes.values()]}
    (out_dir / "run.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str))
    return rows


async def main_async(args) -> None:
    settings = load_settings()
    options = Options(governance=args.governance, rerank=not args.no_rerank, demotion=not args.no_demotion,
                      reviewer_error=args.reviewer_error, seed=args.seed, audit=not args.no_audit,
                      graduate_after=args.graduate_after)
    tickets = load_tickets(DATA / "tickets.jsonl")
    if args.segment:
        tickets = [t for t in tickets if t.segment == args.segment]
    if args.limit:
        tickets = tickets[: args.limit]
    async with AsyncExitStack() as stack:
        env = await open_env(stack, settings, args.mode, options, docs=args.docs, use_db=not args.no_db)
        out = RESULTS / (args.label or env.run_id)
        rows = await run_stream(env, tickets, out, on_result=lambda r: print(
            f"{r['ticket']} {r['segment']:<8} pred={r['predicted']} ok={r['correct']} reuse={r['reused_fix']} "
            f"tools={r['tool_calls']} tok={r['input_tokens']}", flush=True))
    print(f"wrote {out} ({len(rows)} tickets)")


def main() -> None:
    p = argparse.ArgumentParser(description="Run FixForward on the generated ticket stream")
    p.add_argument("--mode", choices=["baseline", "meko"], default="meko")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--segment", choices=["learn", "validate", "unknown"], default=None)
    p.add_argument("--label", default="")
    p.add_argument("--docs", default="docs", choices=["docs", "docs_large"])
    p.add_argument("--governance", default="review", choices=["review", "store_all", "last_writer", "none"])
    p.add_argument("--no-rerank", action="store_true")
    p.add_argument("--no-demotion", action="store_true")
    p.add_argument("--reviewer-error", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--graduate-after", type=int, default=3, help="clean reuses before memory_promote")
    p.add_argument("--no-db", action="store_true")
    p.add_argument("--no-audit", action="store_true", help="skip conversation turns (saves Meko conversation-turn quota)")
    asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__":
    main()
