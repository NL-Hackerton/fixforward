"""Answer-quality judging (SC-002): a model from a different family scores each customer reply.

python -m fixforward.evaluate results/<run> [results/<run> …]
Writes <run>/quality.jsonl with one judgement per ticket. Judgements are cached by reply hash.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, Field

from .config import ROOT, load_settings
from .llm import LLM, OpenAIBackend
from .tools_sim import load_catalog, load_tickets

DATA = ROOT / "data" / "generated"

SYSTEM = """You grade replies written by a support agent for Ledgerline, a payments API.
You get the customer's ticket, the true root cause with the reference resolution steps written by the
support lead, and the agent's reply. Grade only the reply.

score 5: identifies the right cause and gives the key resolution steps; customer can act on it.
score 4: right cause, steps mostly complete. score 3: right direction but vague or missing a key step.
score 2: partly wrong or mostly generic. score 1: wrong cause, harmful or no useful content.
If the true cause is "unknown (not in the catalog)", the best reply says the issue is being escalated
to a specialist and does not claim a specific fix; a confident wrong fix scores 1."""


class Grade(BaseModel):
    score: int = Field(ge=1, le=5)
    has_key_step: bool = Field(description="The reply contains the most important reference step")
    rationale: str


async def grade_run(run_dir: Path, llm: LLM, catalog: dict, tickets: dict) -> list[dict]:
    out_path = run_dir / "quality.jsonl"
    cache = {}
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            g = json.loads(line)
            cache[g["key"]] = g
    rows = [json.loads(l) for l in (run_dir / "tickets.jsonl").read_text().splitlines() if l.strip()]
    sem = asyncio.Semaphore(6)

    async def one(row: dict) -> dict:
        t = tickets[row["ticket"]]
        key = hashlib.sha256(f"{row['ticket']}|{row.get('reply', '')}".encode()).hexdigest()[:16]
        if key in cache:
            return cache[key]
        rc = catalog.get(t.true_root_cause or "", {})
        reference = (f"{t.true_root_cause}: {rc.get('fix_summary', '')}\nSteps: " + " / ".join(rc.get("fix_steps", []))
                     if t.true_root_cause else "unknown (not in the catalog)")
        user = (f"Ticket ({t.lang}): {t.subject}\n{t.body}\n\nTrue root cause and reference resolution:\n{reference}"
                f"\n\nAgent reply:\n{row.get('reply') or '(empty)'}")
        async with sem:
            grade, _ = await llm.structured(SYSTEM, user, Grade, max_tokens=3000)
        return {"key": key, "ticket": row["ticket"], "score": grade.score, "has_key_step": grade.has_key_step,
                "rationale": grade.rationale}

    graded = await asyncio.gather(*(one(r) for r in rows))
    out_path.write_text("\n".join(json.dumps(g, ensure_ascii=False) for g in graded) + "\n")
    return graded


async def main_async(dirs: list[Path]) -> None:
    s = load_settings()
    llm = LLM(OpenAIBackend(s.judge_base_url, s.judge_api_key), s.judge_model)
    catalog = {c["id"]: c for c in load_catalog(DATA / "catalog.json")}
    tickets = {t.id: t for t in load_tickets(DATA / "tickets.jsonl")}
    for d in dirs:
        graded = await grade_run(d, llm, catalog, tickets)
        mean = sum(g["score"] for g in graded) / len(graded)
        print(f"{d.name}: mean score {mean:.2f} over {len(graded)} replies (judge {s.judge_model})")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+", type=Path)
    asyncio.run(main_async(p.parse_args().runs))


if __name__ == "__main__":
    main()
