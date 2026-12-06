"""Real-world replay (FR-018): do agents find the earlier answer when real users ask again?

Public GitHub issues closed as duplicates are paired with the issue they duplicate. The
original issue and its maintainer answer become an approved fix in a dedicated Meko
datapack; each duplicate is then answered by an agent that either searches Meko
(`meko`) or receives the whole list of known issues in its prompt (`baseline`).
Issue text is downloaded at run time into .cache/ and is not stored in the repository.

python scripts/replay_github.py [--repos astral-sh/uv astral-sh/ruff] [--pairs 40] [--modes baseline meko]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fixforward.config import ROOT, load_settings  # noqa: E402
from fixforward.llm import LLM, OpenAIBackend, Usage  # noqa: E402
from fixforward.meko import McpTransport, MekoClient  # noqa: E402

CACHE = ROOT / ".cache" / "replay"
OUT = ROOT / "results" / "replay"
REF = re.compile(r"(?:duplicate of|dupe of|tracked (?:in|under|by)|see|same as)?\s*(?:https://github\.com/([\w.-]+/[\w.-]+)/issues/|#)(\d+)", re.I)


def gh(*args: str) -> object:
    out = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def collect(repo: str, want: int) -> list[dict]:
    cache = CACHE / f"{repo.replace('/', '__')}.json"
    if cache.exists():
        return json.loads(cache.read_text())[:want]
    pairs: list[dict] = []
    page = 1
    while len(pairs) < want and page <= 5:
        found = gh("-X", "GET", "search/issues", "-f", f"q=repo:{repo} is:issue is:closed reason:duplicate",
                   "-f", "per_page=50", "-f", f"page={page}")
        for item in found.get("items", []):
            comments = gh(f"repos/{repo}/issues/{item['number']}/comments")
            target = None
            for c in comments:
                for m in REF.finditer(c.get("body") or ""):
                    other_repo, num = m.group(1), int(m.group(2))
                    if (other_repo in (None, repo)) and num != item["number"] and num < item["number"]:
                        target = num
                        break
                if target:
                    break
            if not target:
                continue
            try:
                orig = gh(f"repos/{repo}/issues/{target}")
            except subprocess.CalledProcessError:
                continue
            if orig.get("pull_request"):
                continue
            orig_comments = gh(f"repos/{repo}/issues/{target}/comments")
            answer = next((c["body"] for c in orig_comments
                           if c.get("author_association") in {"MEMBER", "OWNER", "COLLABORATOR"}), "")
            pairs.append({"repo": repo, "dup": item["number"], "dup_title": item["title"],
                          "dup_body": (item.get("body") or "")[:1500], "orig": target, "orig_title": orig["title"],
                          "orig_body": (orig.get("body") or "")[:1500], "orig_answer": (answer or "")[:1200]})
            if len(pairs) >= want:
                break
            time.sleep(0.3)
        page += 1
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(pairs, indent=1))
    return pairs


class Match(BaseModel):
    known_issue: str  # "R-<repo>-<number>" or "none"
    reasoning: str


SYSTEM = ("You triage a new GitHub issue. Decide which known issue (if any) it duplicates. Answer with the known "
          "issue id exactly as written, or 'none'.")


def known_text(p: dict) -> str:
    return (f"[FIX R-{p['repo']}-{p['orig']}] {p['orig_title']}. {p['orig_body'][:600]} "
            f"Maintainer answer: {p['orig_answer'][:400]}")


async def run(modes: list[str], pairs: list[dict]) -> dict:
    settings = load_settings()
    llm = LLM(OpenAIBackend(settings.llm_base_url, settings.llm_api_key, settings.llm_reasoning_effort), settings.llm_model)
    originals = {f"R-{p['repo']}-{p['orig']}": p for p in pairs}
    results: dict = {}
    if "baseline" in modes:
        catalog = "\n".join(known_text(p) for p in originals.values())
        rows = []
        for p in pairs:
            m, u = await llm.structured(SYSTEM, f"Known issues:\n{catalog}\n\nNew issue: {p['dup_title']}\n{p['dup_body']}",
                                        Match, max_tokens=400)
            rows.append(_row(p, m.known_issue, u, None))
        results["baseline"] = rows
    if "meko" in modes:
        state = json.loads(settings.state_file.read_text()) if settings.state_file.exists() else {}
        async with McpTransport(settings.meko_url, settings.meko_api_key) as transport:
            meko = MekoClient(transport, backend=settings.meko_backend)
            conv = await meko.new_conversation("curator", "GitHub duplicate replay")
            dp = state.get("replay_datapack")
            if not dp:
                dp = (await meko.call("datapack_create", conversation_id=conv, name=f"{settings.datapack_name}-replay"))["datapack_id"]
                state["replay_datapack"] = dp
                settings.state_file.write_text(json.dumps(state, indent=1))
                for key, p in originals.items():
                    await meko.call("memory_add", agent_id="curator", conversation_id=conv, datapack_id=dp,
                                    text=known_text(p)[:1800], metadata={"kind": "replay", "issue": key})
                await asyncio.sleep(10)
            rows = []
            for p in pairs:
                res = await meko.call("context_search", agent_id="triage", conversation_id=conv, datapack_id=dp,
                                      query=f"{p['dup_title']}\n{p['dup_body'][:1000]}", limit=5, force_source="memory")
                hits = [(h.get("memory") or "") for h in (res.get("results") or {}).get("memory") or []]
                ranked = [m.group(1) for h in hits for m in [re.search(r"\[FIX (R-[\w./-]+-\d+)\]", h)] if m]
                context = "\n".join(hits)
                m, u = await llm.structured(SYSTEM, f"Known issues retrieved from shared memory:\n{context}\n\n"
                                            f"New issue: {p['dup_title']}\n{p['dup_body']}", Match, max_tokens=400)
                rows.append(_row(p, m.known_issue, u, ranked))
            results["meko"] = rows
    return results


def _row(p: dict, answer: str, u: Usage, ranked: list[str] | None) -> dict:
    gold = f"R-{p['repo']}-{p['orig']}"
    found = re.search(r"R-[\w.-]+/[\w.-]+-\d+", answer)
    picked = found.group(0) if found else "none"
    row = {"dup": f"{p['repo']}#{p['dup']}", "gold": gold, "answer": picked, "correct": picked == gold,
           "input_tokens": u.input_tokens, "output_tokens": u.output_tokens}
    if ranked is not None:
        row["hit@1"] = ranked[:1] == [gold]
        row["hit@3"] = gold in ranked[:3]
    return row


def summarize(results: dict) -> dict:
    out = {}
    for mode, rows in results.items():
        n = len(rows)
        out[mode] = {"n": n, "accuracy": sum(r["correct"] for r in rows) / n,
                     "input_tokens": sum(r["input_tokens"] for r in rows) / n}
        if mode == "meko":
            out[mode]["hit@1"] = sum(r["hit@1"] for r in rows) / n
            out[mode]["hit@3"] = sum(r["hit@3"] for r in rows) / n
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", default=["astral-sh/uv", "astral-sh/ruff"])
    ap.add_argument("--pairs", type=int, default=40)
    ap.add_argument("--modes", nargs="+", default=["baseline", "meko"])
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    per_repo = a.pairs // len(a.repos)
    pairs = [p for repo in a.repos for p in collect(repo, per_repo)]
    print(f"{len(pairs)} duplicate pairs")
    results = asyncio.run(run(a.modes, pairs))
    OUT.mkdir(parents=True, exist_ok=True)
    tag = a.label or time.strftime("%Y%m%dT%H%M%S")
    (OUT / f"{tag}.json").write_text(json.dumps({"summary": summarize(results), "rows": results}, indent=1))
    print(json.dumps(summarize(results), indent=1))


if __name__ == "__main__":
    main()
