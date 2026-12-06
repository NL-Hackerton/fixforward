"""Self-learning loop (FR-014): find weak searches, write the missing doc, get it approved, verify.

selflearning_status → selflearning_shortfalls → draft a knowledge article from approved
fixes → human (or simulated) approval → knowledgebase_upload_document → wait for
indexing → selflearning_verify on the original weak search.
"""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from .agents import Env
from .domain import GapDoc
from .kb import upload_document
from .meko import MekoError

GAP_SYSTEM = (
    "You write short internal knowledge-base articles for the Ledgerline support desk. Use ONLY the approved fixes "
    "given to you; do not invent behaviour. Title the article with the customer-visible symptom, then explain how "
    "to tell the causes apart and how to resolve each."
)

Approver = Callable[[GapDoc, dict], Awaitable[tuple[bool, str]]]


def _items(payload: Any, *keys: str) -> list[dict]:
    if isinstance(payload, list):
        return [p for p in payload if isinstance(p, dict)]
    if isinstance(payload, dict):
        for k in keys:
            v = payload.get(k)
            if isinstance(v, list):
                return [p for p in v if isinstance(p, dict)]
    return []


async def find_shortfalls(env: Env, conversation_id: str, limit: int = 3) -> list[dict]:
    meko = env.meko
    assert meko is not None
    status = await meko.call("selflearning_status", agent_id="gap-finder", conversation_id=conversation_id)
    todos = [t for t in _items(status, "todos") if t.get("state") != "done" and t.get("group") != "setup"]
    await env.step(None, "gap-finder", "selflearning_status",
                   {"quality": (status or {}).get("quality"), "open_todos": [t.get("id") for t in todos]})
    found: list[dict] = []
    for todo in todos:
        if todo.get("id") not in {"add_context", "clarify_prompts"} and not todo.get("searches"):
            continue
        rows = await meko.call("selflearning_shortfalls", agent_id="gap-finder", conversation_id=conversation_id,
                               todo_id=todo["id"])
        for row in _items(rows, "shortfalls", "searches", "items", "results"):
            query = row.get("query") or row.get("prompt") or row.get("text")
            if query and row.get("state", row.get("status", "open")) != "verified":
                found.append({"todo_id": todo["id"], "query": query, "log_id": row.get("log_id") or row.get("id"),
                              "band": row.get("band") or row.get("match_quality")})
        if len(found) >= limit:
            break
    return found[:limit]


async def close_gap(env: Env, conversation_id: str, gap: dict, approve: Approver) -> dict:
    meko = env.meko
    assert meko is not None
    gap_id = await env.store.save_gap(env.run_id, gap)
    fixes = [f for f in env.fixes.values() if f.status == "active"]
    facts = "\n".join(f"- {f.id} root_cause={f.root_cause}: {f.summary} Steps: {' / '.join(f.steps)}" for f in fixes)
    doc, usage = await env.llm.structured(GAP_SYSTEM, f"Weak search: {gap['query']}\n\nApproved fixes:\n{facts}",
                                          GapDoc, max_tokens=4000)
    await env.step(None, "gap-finder", "draft", {"query": gap["query"], "title": doc.title}, usage)
    ok, note = await approve(doc, gap)
    await env.store.update_gap(gap_id, doc_title=doc.title, decision="approved" if ok else "rejected")
    await env.step(None, "reviewer", "gap_review", {"title": doc.title, "approved": ok, "note": note})
    if not ok:
        return {"query": gap["query"], "decision": "rejected"}
    slug = "".join(c if c.isalnum() else "-" for c in doc.title.lower()).strip("-")[:60]
    body = f"# {doc.title}\n\n{doc.body_markdown}\n"
    status = await upload_document(meko, agent_id="curator", conversation_id=conversation_id,
                                   filename=f"kb-gap-{slug}.md", data=body.encode())
    await env.store.update_gap(gap_id, doc_key=status.get("key") or status.get("document_key"))
    outcome = None
    if gap.get("log_id"):
        try:
            res = await meko.call("selflearning_verify", agent_id="curator", conversation_id=conversation_id,
                                  log_id=gap["log_id"])
            outcome = (res or {}).get("outcome")
            await env.step(None, "curator", "selflearning_verify", {"query": gap["query"], "result": res})
        except MekoError as exc:
            await env.step(None, "curator", "error", {"error": str(exc)[:300]})
    await env.store.update_gap(gap_id, verify_outcome=outcome)
    return {"query": gap["query"], "decision": "approved", "title": doc.title, "indexed": status.get("state"),
            "verify": outcome}


async def simulated_approval(doc: GapDoc, gap: dict) -> tuple[bool, str]:
    """Approve drafts that cite at least one approved fix; reject empty or speculative ones."""
    cites_fix = "F-" in doc.body_markdown or "root_cause" in doc.body_markdown
    return (cites_fix, "Grounded in approved fixes." if cites_fix else "Not grounded in an approved fix.")


async def run_gap_loop(env: Env, conversation_id: str, approve: Approver = simulated_approval, limit: int = 2) -> list[dict]:
    if env.meko is None or not env.meko.available("selflearning_status"):
        return []
    gaps = await find_shortfalls(env, conversation_id, limit)
    return [await close_gap(env, conversation_id, g, approve) for g in gaps]


async def _main_async(run_dir: str, limit: int) -> None:
    """Close knowledge gaps using the approved fixes of a finished run (simulated approval)."""
    import json as _json
    from contextlib import AsyncExitStack
    from pathlib import Path

    from .agents import Options
    from .config import load_settings
    from .domain import Fix
    from .run import open_env

    meta = _json.loads((Path(run_dir) / "run.json").read_text())
    async with AsyncExitStack() as stack:
        env = await open_env(stack, load_settings(), "meko", Options(), run_id=f"gaps-{meta['run_id'][-4:]}")
        for f in meta["fixes"]:
            env.fixes[f["id"]] = Fix(**f)
        conv = await env.meko.new_conversation("gap-finder", "self-learning loop", metadata={"run": env.run_id})
        results = await run_gap_loop(env, conv, limit=limit)
        await env.bus.drain()
        out = Path(run_dir) / "gaps.json"
        out.write_text(_json.dumps(results, indent=1, ensure_ascii=False))
        print(_json.dumps(results, indent=1, ensure_ascii=False))


def main() -> None:
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="run_dir", required=True, help="results/<run> whose approved fixes ground the articles")
    p.add_argument("--limit", type=int, default=2)
    a = p.parse_args()
    asyncio.run(_main_async(a.run_dir, a.limit))


if __name__ == "__main__":
    main()
