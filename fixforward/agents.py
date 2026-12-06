"""The four support agents and the context they work from.

Triage and the specialists read context; only the curator writes it (AD-2). In `meko`
mode the context comes from Meko (`context_search`, knowledge base, artifacts) and is
re-ranked with fix outcomes from Postgres; in `baseline` mode the specialists receive
the full product documentation in every prompt and start from scratch.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any

from .domain import DiagnosisStep, Fix, Ticket, TriageResult
from .events import EventBus
from .llm import LLM, SchemaError, Usage
from .meko import MekoClient, MekoError
from .rerank import Candidate as Hit, rerank
from .store import Candidate, Step, Store
from .tools_sim import DiagnosticTools

FIX_RE = re.compile(r"\[FIX (?P<id>F-[\w-]+)\]")
MAX_DIAGNOSIS_STEPS = 6


@dataclass
class Options:
    """Switches for the main run and the ablations (SC-004)."""

    governance: str = "review"   # review | store_all (mem0-cookbook style) | last_writer (Letta block style) | none
    rerank: bool = True
    demotion: bool = True
    reviewer_error: float = 0.0  # share of wrong candidates a simulated reviewer approves
    graduate_after: int = 3
    human_review: bool = False   # wait for the dashboard instead of the simulator
    audit: bool = True           # write conversation turns and token records (off for repeat benchmark runs)
    fast_lane: bool = True       # skip routing and pre-run the verification tool when a proven fix matches
    inject_errors: bool = True   # benchmark only: apply the scenario's injected wrong diagnoses
    seed: int = 7


@dataclass
class TicketResult:
    ticket_id: str
    team: str
    predicted_root_cause: str | None
    reused_fix_id: str | None
    reuse_source: dict | None
    tool_calls: int
    usage: Usage
    meko_calls: int
    seconds: float
    time_to_answer: float
    reply: str
    correct: bool
    reopened: bool
    wrong_reuse: bool
    candidate_decision: str | None
    stored_fix_id: str | None
    retrieval: dict = field(default_factory=dict)


@dataclass
class Env:
    mode: str                     # baseline | meko
    llm: LLM
    store: Store
    bus: EventBus
    run_id: str
    taxonomy: str
    tools_spec: list[dict]
    docs_text: str = ""           # baseline only
    catalog: dict[str, dict] = field(default_factory=dict)
    meko: MekoClient | None = None
    options: Options = field(default_factory=Options)
    fixes: dict[str, Fix] = field(default_factory=dict)
    review_queue: Any = None      # web.ReviewQueue when options.human_review
    staging_conversation: str | None = None
    conversations: dict[tuple[str, str], str] = field(default_factory=dict)
    _conv_tasks: dict[tuple[str, str], Any] = field(default_factory=dict)
    pending: list = field(default_factory=list)

    @property
    def run_tag(self) -> str:
        return self.run_id[-4:]

    def later(self, coro) -> None:
        """Run audit writes (conversation turns, token records) off the critical path."""
        self.pending.append(asyncio.ensure_future(coro))

    async def flush(self) -> None:
        tasks, self.pending = self.pending, []
        for result in await asyncio.gather(*tasks, return_exceptions=True):
            if isinstance(result, Exception):
                await self.step(None, "pipeline", "error", {"error": f"{type(result).__name__}: {result}"[:300]})

    async def conv(self, ticket: Ticket, agent: str) -> str | None:
        """Meko conversations belong to the agent that created them: one per (ticket, agent)."""
        if self.meko is None:
            return None
        key = (ticket.id, agent)
        if key in self.conversations:
            return self.conversations[key]
        if key not in self._conv_tasks:
            self._conv_tasks[key] = asyncio.ensure_future(self.meko.new_conversation(
                agent, f"{ticket.id} · {agent} · {ticket.subject}"[:120],
                metadata={"ticket": ticket.id, "customer": ticket.customer, "run": self.run_id}, run_id=self.run_id))
        cid = await self._conv_tasks[key]
        self.conversations[key] = cid
        return cid

    def prefetch(self, ticket: Ticket, agents: tuple[str, ...] = ("triage", "curator")) -> None:
        """Open the next ticket's conversations while the current ticket is still being handled."""
        if self.meko is None:
            return
        for agent in agents:
            key = (ticket.id, agent)
            if key not in self.conversations and key not in self._conv_tasks:
                self._conv_tasks[key] = asyncio.ensure_future(self.meko.new_conversation(
                    agent, f"{ticket.id} · {agent} · {ticket.subject}"[:120],
                    metadata={"ticket": ticket.id, "customer": ticket.customer, "run": self.run_id},
                    run_id=self.run_id))

    async def step(self, ticket: Ticket | None, agent: str, kind: str, detail: dict, usage: Usage | None = None,
                   latency_ms: int = 0) -> None:
        await self.bus.emit(Step(
            ticket_id=ticket.id if ticket else None, agent=agent, kind=kind, detail=detail,
            input_tokens=usage.input_tokens if usage else 0, output_tokens=usage.output_tokens if usage else 0,
            latency_ms=usage.latency_ms if usage else latency_ms,
        ))

    async def track(self, conversation_id: str | None, name: str, usage: Usage) -> None:
        if self.meko is None or conversation_id is None or usage.calls == 0:
            return
        try:
            await self.meko.call("track_token_usage", agent_id=name.split(".", 1)[0], conversation_id=conversation_id,
                                 name=name, input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
                                 total_tokens=usage.input_tokens + usage.output_tokens, model=self.llm.model)
        except MekoError:
            pass  # accounting must never break ticket handling


# --- retrieval ----------------------------------------------------------------------------


def _bucket_hits(result: dict) -> list[dict]:
    res = (result or {}).get("results") or {}
    hits: list[dict] = []
    for m in res.get("memory") or []:
        hits.append({"source": "memory", "text": m.get("memory", ""), "score": float(m.get("score") or 0),
                     "memory_id": m.get("id"), "agent_id": m.get("agent_id")})
    for k in res.get("knowledge_base") or []:
        text = k.get("chunk_text") or k.get("text") or k.get("content") or k.get("chunk") or ""
        hits.append({"source": "knowledge", "text": text, "score": float(k.get("score") or k.get("similarity") or k.get("relevance") or 0.5),
                     "document_id": k.get("document_id")})
    conv = res.get("conversation") or {}
    for c in conv.get("hits") or []:
        text = c.get("content") or c.get("text") or c.get("output") or ""
        hits.append({"source": "conversation", "text": text, "score": float(c.get("rerank_score") or c.get("score") or 0),
                     "conversation_id": (c.get("conversation_id") or "").replace("-", "")})
    return hits


async def retrieve(env: Env, ticket: Ticket, agent: str, conversation_id: str, query: str) -> dict:
    """context_search + re-rank remembered fixes by Postgres outcomes (FR-012)."""
    assert env.meko is not None
    raw = await env.meko.call("context_search", agent_id=agent, conversation_id=conversation_id,
                              query=query[:1500], limit=12)
    hits = _bucket_hits(raw)
    # Only this run's context counts: the datapack also holds earlier benchmark runs.
    run_convs = {cid.replace("-", "") for (tid, _), cid in env.conversations.items() if tid != ticket.id}
    fix_hits: list[Hit] = []
    other: list[dict] = []
    for h in hits:
        m = FIX_RE.search(h["text"])
        if m:
            if m.group("id") in env.fixes:
                fix = env.fixes[m.group("id")]
                fix_hits.append(Hit(fix=fix, relevance=h["score"], source=h["source"], text=h["text"]))
        elif h["source"] == "conversation":
            if h.get("conversation_id") in run_convs and len(other) < 4:
                other.append(h)
        elif h["source"] == "knowledge":
            other.append(h)
        # Any other memory is unreviewed (for example facts Meko extracted from saved conversation turns):
        # only approved [FIX …] memories written by the curator count as shared knowledge.
    ranked = rerank(fix_hits, use_outcomes=env.options.rerank and env.options.demotion)
    return {"match_quality": raw.get("match_quality"), "agent_hint": raw.get("agent_hint"),
            "fixes": ranked, "other": other[:4], "token_savings": raw.get("token_savings")}


def render_context(ctx: dict) -> str:
    lines = [f"Meko match quality: {ctx.get('match_quality')} ({ctx.get('agent_hint')})"]
    if ctx["fixes"]:
        lines.append("Remembered fixes approved by the support lead (highest first):")
        for h in ctx["fixes"][:3]:
            f = h.fix
            lines.append(f"- {f.id} root_cause={f.root_cause} relevance={h.relevance:.2f} weight={h.weight:.2f} "
                         f"reused={f.reuse_count} reopened={f.reopen_count} learned_by={f.source_agent} on {f.source_ticket}: "
                         f"{f.summary} Verify first; steps: {' / '.join(f.steps)}")
    else:
        lines.append("No remembered fix matched.")
    if ctx["other"]:
        lines.append("Other context:")
        for h in ctx["other"]:
            lines.append(f"- [{h['source']}] {h['text'][:500]}")
    return "\n".join(lines)


# --- agents -------------------------------------------------------------------------------

FAST_LANE_RELEVANCE = 0.6


def fast_lane(env: Env, ctx: dict | None) -> "Hit | None":
    """The top remembered fix when it is relevant enough and has held up at least once."""
    if not ctx or not ctx["fixes"] or not env.options.fast_lane:
        return None
    top = ctx["fixes"][0]
    if top.relevance >= FAST_LANE_RELEVANCE and top.fix.status == "active" and top.fix.success_count >= 1:
        return top
    return None


TRIAGE_SYSTEM = (
    "You are the triage agent of the Ledgerline support desk (a payments API). Decide which specialist "
    "team owns the ticket: 'billing' (charges, refunds, payouts, invoices, plans, payment methods) or 'api' "
    "(API keys, webhooks, errors, rate limits, regions, SDKs). Restate the problem in one English sentence."
)


async def triage(env: Env, ticket: Ticket) -> tuple[TriageResult, Usage, dict | None]:
    conversation_id = await env.conv(ticket, "triage")
    ctx = None
    context_text = ""
    if env.meko is not None and conversation_id:
        ctx = await retrieve(env, ticket, "triage", conversation_id, f"{ticket.subject}\n{ticket.body}")
        context_text = "\n\nShared context from Meko:\n" + render_context(ctx)
    user = f"Ticket {ticket.id} from {ticket.customer}\nSubject: {ticket.subject}\n\n{ticket.body}{context_text}"
    lane = fast_lane(env, ctx)
    if lane is not None:
        # A proven, highly relevant fix already names the owning team: no routing call needed.
        team = "billing" if lane.fix.source_agent.startswith("billing") else "api"
        result = TriageResult(team=team, language=ticket.lang, summary=ticket.subject,
                              reasoning=f"Fast lane: matches remembered fix {lane.fix.id} "
                                        f"(relevance {lane.relevance:.2f}, {lane.fix.success_count} clean reuses) "
                                        f"learned by {lane.fix.source_agent}.")
        usage = Usage()
    else:
        result, usage = await env.llm.structured(TRIAGE_SYSTEM, user, TriageResult, max_tokens=1200)
    await env.step(ticket, "triage", "decision", {"team": result.team, "summary": result.summary,
                                                  "reasoning": result.reasoning, "fast_lane": lane is not None}, usage)
    if env.meko is not None and conversation_id and env.options.audit:
        env.later(env.meko.add_turn(conversation_id, "triage", input=user[:4000],
                                    output=f"Routed to {result.team}: {result.summary}", reasoning=result.reasoning,
                                    plan=["context_search", "classify", f"route:{result.team}"]))
        env.later(env.track(conversation_id, "triage.classify", usage))
    return result, usage, ctx


SPECIALIST_SYSTEM = """You are the {team} specialist of the Ledgerline support desk. Find the root cause of the
customer's problem and answer the customer.

Diagnostic tools (call one per step):
{tools}

Root-cause catalog (answer with one of these ids, or 'unknown' if none fits and the ticket must go to a human):
{taxonomy}

Rules:
- If a remembered fix is listed, call its verification tool once. If the observation matches the fix, conclude with
  that root cause and set reused_fix_id to the fix id. If it does not match, ignore that fix and keep diagnosing.
- Otherwise call the tools most likely to separate the candidate causes; conclude as soon as one observation
  clearly identifies the cause. Never invent observations.
- Conclude 'unknown' when the evidence does not match any catalog id.
- fix_steps are short imperative steps the customer or support can follow; customer_reply is in the customer's language."""


async def specialist(env: Env, ticket: Ticket, team: str, summary: str,
                     triage_ctx: dict | None) -> tuple[DiagnosisStep, Usage, dict]:
    agent = f"{team}-specialist"
    conversation_id = await env.conv(ticket, agent)
    tools = DiagnosticTools(env.tools_spec, ticket)
    usage = Usage()
    retrieval: dict = {}
    context_text = ""
    runbook_text = ""
    if env.meko is not None and conversation_id:
        if triage_ctx and triage_ctx["fixes"]:
            ctx = triage_ctx  # triage already found remembered fixes; no second search needed
        else:
            ctx = await retrieve(env, ticket, agent, conversation_id, f"{summary}\n{ticket.body}")
        top = ctx["fixes"][0] if ctx["fixes"] else None
        retrieval = {"match_quality": ctx["match_quality"], "top_fix": top.fix.id if top else None,
                     "top_weight": round(top.weight, 3) if top else None,
                     "candidates": [h.fix.id for h in ctx["fixes"][:3]]}
        if top and top.fix.runbook_hash:
            try:
                art = await env.meko.call("artifact_get", agent_id=agent, conversation_id=conversation_id,
                                          content_hash=top.fix.runbook_hash)
                runbook_text = _artifact_text(art)[:1500]
            except MekoError:
                runbook_text = ""
        if team == "billing":
            try:
                rec = await env.meko.call("knowledgebase_search", agent_id=agent, conversation_id=conversation_id,
                                          datapack="billing", query=ticket.customer, limit=2)
                ctx["other"].append({"source": "billing-records", "text": json.dumps(rec)[:600], "score": 0})
            except MekoError:
                pass
        context_text = "Shared context from Meko:\n" + render_context(ctx)
        if runbook_text:
            context_text += f"\n\nRunbook artifact for {top.fix.id}:\n{runbook_text}"
    else:
        context_text = "Product documentation:\n" + env.docs_text

    system = SPECIALIST_SYSTEM.format(team=team, tools=tools.describe(), taxonomy=env.taxonomy)
    transcript: list[str] = []
    if env.meko is not None and env.options.fast_lane:
        # Run the best remembered fix's verification tool up front so the model can confirm (or rule
        # out) it and usually conclude in one call.
        checked: set[str] = set()
        for fid in retrieval.get("candidates", [])[:1]:
            fix = env.fixes[fid]
            verify = next((s_[len("Verify with "):] for s_ in fix.steps if s_.startswith("Verify with ")), None)
            if verify in tools.names() and verify not in checked:
                checked.add(verify)
                observation = tools.call(verify)
                transcript.append(f"{verify}: {observation}")
                await env.step(ticket, agent, "tool", {"tool": verify, "thought": f"Verify remembered fix {fix.id}",
                                                       "observation": observation[:400], "prefetched": True})
    final: DiagnosisStep | None = None
    for i in range(MAX_DIAGNOSIS_STEPS):
        user = (f"Ticket {ticket.id} ({ticket.customer}, language {ticket.lang})\nSubject: {ticket.subject}\n"
                f"{ticket.body}\n\nTriage summary: {summary}\n\n{context_text}\n\n"
                + ("Observations so far:\n" + "\n".join(transcript) if transcript else "No tool called yet.")
                + ("\n\nThis is the last step: conclude now." if i == MAX_DIAGNOSIS_STEPS - 1 else ""))
        try:
            step, u = await env.llm.structured(system, user, DiagnosisStep, max_tokens=2000)
        except SchemaError as exc:
            await env.step(ticket, agent, "error", {"error": str(exc)[:300]})
            step, u = DiagnosisStep(thought="Model output did not validate; escalating.", action="conclude",
                                    root_cause="unknown", customer_reply=""), Usage()
        usage.add(u)
        if step.action == "call_tool" and step.tool and i < MAX_DIAGNOSIS_STEPS - 1:
            observation = tools.call(step.tool)
            transcript.append(f"{step.tool}: {observation}")
            await env.step(ticket, agent, "tool", {"tool": step.tool, "thought": step.thought,
                                                   "observation": observation[:400]}, u)
            continue
        final = step
        await env.step(ticket, agent, "conclusion", {"root_cause": step.root_cause, "reused_fix_id": step.reused_fix_id,
                                                     "thought": step.thought}, u)
        break
    assert final is not None
    if final.reused_fix_id and final.reused_fix_id not in env.fixes:
        final.reused_fix_id = None
    if not final.reused_fix_id and final.root_cause and env.meko is not None:
        # The model reached a cause that a remembered fix in its context already names: that is reuse.
        for fid in retrieval.get("candidates", []):
            if env.fixes[fid].root_cause == final.root_cause:
                final.reused_fix_id = fid
                break
    if env.meko is not None and conversation_id and env.options.audit:
        plan = [f"call:{t.split(':', 1)[0]}" for t in transcript] + [f"conclude:{final.root_cause}"]
        reasoning = final.thought
        if final.reused_fix_id:
            f = env.fixes[final.reused_fix_id]
            reasoning += f" Reused {f.id} learned by {f.source_agent} on {f.source_ticket}."
        env.later(env.meko.add_turn(conversation_id, agent, input=f"Diagnose {ticket.id}: {summary}",
                                    output=(final.customer_reply or "")[:3000], reasoning=reasoning, plan=plan,
                                    metadata={"root_cause": final.root_cause, "reused_fix_id": final.reused_fix_id,
                                              "tool_calls": len(tools.calls)}))
        env.later(env.track(conversation_id, f"{agent}.diagnose", usage))
    retrieval["tool_calls"] = list(tools.calls)
    return final, usage, retrieval


def _artifact_text(art: Any) -> str:
    if isinstance(art, dict):
        for key in ("content", "text"):
            if isinstance(art.get(key), str):
                return art[key]
        b64 = art.get("content_base64")
        if isinstance(b64, str):
            return base64.b64decode(b64).decode("utf-8", "replace")
    return str(art)


# --- review and curation ------------------------------------------------------------------


def simulated_review(env: Env, ticket: Ticket, cand: Candidate) -> tuple[str, str]:
    """Supervisor simulator: judges against the ticket's ground truth, with an optional error rate."""
    rng = random.Random(f"{env.options.seed}:{ticket.id}:review")
    if cand.root_cause == ticket.true_root_cause:
        return "approved", "Matches the verified diagnosis."
    if rng.random() < env.options.reviewer_error:
        return "approved", "Approved by mistake (simulated reviewer error)."
    return "rejected", "Diagnosis does not match the evidence."


async def curate(env: Env, ticket: Ticket, team: str, conclusion: DiagnosisStep,
                 symptoms: str = "") -> tuple[str | None, str | None]:
    """Stage a new fix, get it reviewed, and write approved fixes to shared memory (Curator only)."""
    if env.options.governance == "none":  # ablation: Meko retrieval without collective fix memory
        return None, None
    if conclusion.reused_fix_id or not conclusion.root_cause or conclusion.root_cause == "unknown":
        return None, None
    if env.options.governance == "review" and any(
            f.root_cause == conclusion.root_cause and f.status == "active" for f in env.fixes.values()):
        return None, None  # the curator keeps one approved fix per cause; store_all keeps every answer
    cand = Candidate(id=f"C-{ticket.id}", ticket_id=ticket.id, proposed_by=f"{team}-specialist",
                     root_cause=conclusion.root_cause, summary=(conclusion.fix_summary or conclusion.thought)[:500],
                     steps=[s[:200] for s in conclusion.fix_steps[:6]])
    meko = env.meko
    conversation_id = await env.conv(ticket, "curator")
    if env.options.governance == "review":
        if meko is not None and env.staging_conversation:
            res = await meko.call("memory_add", agent_id="curator", conversation_id=env.staging_conversation,
                                  datapack="staging", text=f"CANDIDATE {cand.id} root_cause={cand.root_cause}: {cand.summary}",
                                  metadata={"kind": "candidate", "ticket": ticket.id})
            cand.staging_memory_id = _first_memory_id(res)
        await env.store.save_candidate(env.run_id, cand)
        await env.step(ticket, "curator", "staged", {"candidate": cand.id, "root_cause": cand.root_cause})
        if env.options.human_review and env.review_queue is not None:
            decision, note = await env.review_queue.wait(cand)
        else:
            decision, note = simulated_review(env, ticket, cand)
        cand.decision, cand.reviewer, cand.reviewer_note = decision, "reviewer", note
        await env.store.save_candidate(env.run_id, cand)
        await env.step(ticket, "reviewer", "review", {"candidate": cand.id, "decision": decision, "note": note})
        if meko is not None and cand.staging_memory_id:
            try:
                await meko.call("memory_delete_by_id", agent_id="curator", conversation_id=env.staging_conversation,
                                datapack="staging", memory_id=cand.staging_memory_id)
            except MekoError:
                pass
        if decision not in {"approved", "edited"}:
            if meko is not None and conversation_id and env.options.audit:
                await meko.add_turn(conversation_id, "curator", input=f"Review {cand.id}",
                                    output=f"Rejected: {note}", reasoning="Only approved fixes become shared memory.",
                                    plan=["stage", "review:rejected"])
            return None, decision
    elif env.options.governance == "last_writer":
        for f in list(env.fixes.values()):
            if f.root_cause == cand.root_cause or _same_symptom(env, f.root_cause, cand.root_cause):
                f.status, f.superseded_by = "superseded", f"F-{ticket.id[2:]}-{env.run_tag}"
                await env.store.save_fix(env.run_id, f)
    fix = Fix(id=f"F-{ticket.id[2:]}-{env.run_tag}", root_cause=cand.root_cause, summary=cand.summary, steps=cand.steps,
              source_agent=cand.proposed_by, source_ticket=ticket.id, symptoms=symptoms[:400])
    signature_tool = env.catalog.get(cand.root_cause, {}).get("signature_tool")
    if signature_tool:
        fix.steps = [f"Verify with {signature_tool}"] + fix.steps
    if meko is not None and conversation_id:
        runbook = _runbook(fix, ticket)
        art = await meko.call("artifact_put", agent_id="curator", conversation_id=conversation_id,
                              filename=f"runbook-{fix.id}.md", content_type="text/markdown",
                              content_base64=base64.b64encode(runbook.encode()).decode())
        fix.runbook_hash = (art or {}).get("content_hash") or hashlib.sha256(runbook.encode()).hexdigest()
        res = await meko.call("memory_add", agent_id="curator", conversation_id=conversation_id,
                              text=fix.memory_text() + f" Runbook artifact: {fix.runbook_hash}",
                              metadata={"kind": "fix", "fix_id": fix.id, "root_cause": fix.root_cause,
                                        "source_agent": fix.source_agent, "source_ticket": ticket.id})
        fix.memory_id = _first_memory_id(res)
        if env.options.audit:
            await meko.add_turn(conversation_id, "curator", input=f"Review and store {cand.id}",
                                output=f"Stored {fix.id} as shared memory {fix.memory_id}",
                                reasoning=f"Approved by reviewer ({env.options.governance}); fix becomes available to every agent.",
                                plan=["stage", "review:approved", "artifact_put", "memory_add"])
    env.fixes[fix.id] = fix
    await env.store.save_fix(env.run_id, fix)
    for old in env.fixes.values():
        if old.superseded_by == "pending-rediagnosis" and _same_symptom(env, old.root_cause, fix.root_cause):
            old.superseded_by = fix.id
            await env.store.save_fix(env.run_id, old)
    await env.step(ticket, "curator", "stored", {"fix": fix.id, "memory_id": fix.memory_id, "root_cause": fix.root_cause})
    return fix.id, "approved" if env.options.governance == "review" else env.options.governance


def _same_symptom(env: Env, a: str, b: str) -> bool:
    ca, cb = env.catalog.get(a, {}), env.catalog.get(b, {})
    return bool(ca and cb and ca.get("cluster") == cb.get("cluster"))


def _first_memory_id(res: Any) -> str | None:
    if isinstance(res, dict):
        items = res.get("results") or []
        if items and isinstance(items[0], dict):
            return items[0].get("id")
    return None


def _runbook(fix: Fix, ticket: Ticket) -> str:
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(fix.steps, 1))
    return (f"# Runbook {fix.id}: {fix.root_cause}\n\nLearned by {fix.source_agent} on ticket {ticket.id} "
            f"({ticket.customer}).\n\n## Summary\n{fix.summary}\n\n## Steps\n{steps}\n")


async def record_outcome(env: Env, ticket: Ticket, fix_id: str, reopened: bool) -> None:
    """Update fix statistics after a reuse; graduate or demote (FR-013)."""
    conversation_id = await env.conv(ticket, "curator")
    fix = env.fixes[fix_id]
    fix.reuse_count += 1
    meko = env.meko
    if not reopened:
        fix.success_count += 1
        if (not fix.graduated and fix.reopen_count == 0 and fix.success_count >= env.options.graduate_after
                and meko is not None and conversation_id and fix.memory_id):
            try:
                await meko.call("memory_promote", agent_id="curator", conversation_id=conversation_id,
                                memory_ids=[fix.memory_id])
                fix.graduated = True
                await env.step(ticket, "curator", "graduated", {"fix": fix.id, "memory_id": fix.memory_id})
            except MekoError as exc:
                await env.step(ticket, "curator", "error", {"error": str(exc)[:300]})
        elif not fix.graduated and fix.success_count >= env.options.graduate_after and meko is None:
            fix.graduated = True
    else:
        fix.reopen_count += 1
        if env.options.demotion:
            fix.status = "superseded"
            fix.superseded_by = "pending-rediagnosis"
            if meko is not None and conversation_id and fix.memory_id and not fix.graduated:
                try:
                    await meko.call("memory_update", agent_id="curator", conversation_id=conversation_id,
                                    memory_id=fix.memory_id,
                                    text=f"SUPERSEDED (reopened on {ticket.id}) " + fix.memory_text())
                except MekoError as exc:
                    await env.step(ticket, "curator", "error", {"error": str(exc)[:300]})
            await env.step(ticket, "curator", "demoted", {"fix": fix.id, "graduated": fix.graduated,
                                                          "path": "post-graduation: Postgres weight 0" if fix.graduated
                                                          else "pre-graduation: memory_update SUPERSEDED"})
    await env.store.save_fix(env.run_id, fix)


def now() -> float:
    return time.perf_counter()
