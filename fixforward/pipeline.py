"""Ticket flow: triage → specialist → (curator + reviewer) → outcome (FR-009)."""

from __future__ import annotations

import asyncio
import time

from .agents import Env, TicketResult, curate, record_outcome, specialist, triage
from .domain import Ticket
from .llm import Usage
from .meko import MekoError


def is_correct(ticket: Ticket, predicted: str | None) -> bool:
    if ticket.true_root_cause is None:
        return predicted in (None, "unknown")
    return predicted == ticket.true_root_cause


async def process_ticket(env: Env, ticket: Ticket) -> TicketResult:
    started = time.perf_counter()
    env.bus.current_ticket = ticket.id
    meko_calls_before = len(env.meko.calls) if env.meko else 0
    env.bus.defer(env.store.save_ticket(env.run_id, ticket, status="new"))
    if env.meko is not None:
        triage_conv, _ = await asyncio.gather(env.conv(ticket, "triage"), env.conv(ticket, "curator"))
        env.bus.defer(env.store.save_ticket(env.run_id, ticket, conversation_id=triage_conv))

    usage = Usage()
    tri, u, tri_ctx = await triage(env, ticket)
    usage.add(u)
    env.bus.defer(env.store.save_ticket(env.run_id, ticket, status="triaged"))

    conclusion, u, retrieval = await specialist(env, ticket, tri.team, tri.summary, tri_ctx)
    usage.add(u)
    time_to_answer = time.perf_counter() - started
    predicted = conclusion.root_cause
    if env.options.inject_errors and ticket.inject_wrong_fix and predicted == ticket.true_root_cause:
        predicted = _sibling(env, ticket.true_root_cause)
        conclusion.root_cause = predicted
        conclusion.fix_summary = f"(injected error) Treat as {predicted}."
        await env.step(ticket, f"{tri.team}-specialist", "injected_error", {"root_cause": predicted})
    env.bus.defer(env.store.save_ticket(env.run_id, ticket, status="proposed", predicted_root_cause=predicted,
                                reused_fix_id=conclusion.reused_fix_id, reply=conclusion.customer_reply))

    correct = is_correct(ticket, predicted)
    reopened = ticket.true_root_cause is not None and not correct
    wrong_reuse = bool(conclusion.reused_fix_id) and not correct
    reuse_source = None
    if conclusion.reused_fix_id:
        f = env.fixes[conclusion.reused_fix_id]
        reuse_source = {"fix": f.id, "agent": f.source_agent, "ticket": f.source_ticket, "memory_id": f.memory_id}
        await record_outcome(env, ticket, f.id, reopened)

    stored, decision = None, None
    try:
        stored, decision = await curate(env, ticket, tri.team, conclusion, symptoms=f"{ticket.subject}. {tri.summary}")
    except MekoError as exc:
        await env.step(ticket, "curator", "error", {"error": str(exc)[:300]})

    await env.flush()
    status = "reopened" if reopened else ("escalated" if predicted in (None, "unknown") else "resolved")
    env.bus.defer(env.store.save_ticket(env.run_id, ticket, status=status))
    await env.step(ticket, "pipeline", "outcome", {
        "status": status, "predicted": predicted, "true": ticket.true_root_cause, "correct": correct,
        "reused_fix": conclusion.reused_fix_id, "reuse_source": reuse_source, "stored_fix": stored,
        "tokens_in": usage.input_tokens, "tokens_out": usage.output_tokens,
    })
    env.bus.current_ticket = None
    return TicketResult(
        ticket_id=ticket.id, team=tri.team, predicted_root_cause=predicted, reused_fix_id=conclusion.reused_fix_id,
        reuse_source=reuse_source, tool_calls=len(retrieval.get("tool_calls", [])), usage=usage,
        meko_calls=(len(env.meko.calls) - meko_calls_before) if env.meko else 0,
        seconds=time.perf_counter() - started, time_to_answer=time_to_answer, reply=conclusion.customer_reply or "", correct=correct,
        reopened=reopened, wrong_reuse=wrong_reuse, candidate_decision=decision, stored_fix_id=stored,
        retrieval={k: v for k, v in retrieval.items() if k != "tool_calls"},
    )


def _sibling(env: Env, root_cause: str) -> str:
    cluster = env.catalog.get(root_cause, {}).get("cluster")
    for rc, info in sorted(env.catalog.items()):
        if rc != root_cause and info.get("cluster") == cluster and not rc.startswith("unknown"):
            return rc
    return "unknown"
