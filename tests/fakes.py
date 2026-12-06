"""Deterministic stand-ins for Meko and the LLM used by the unit tests."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any

from fixforward.domain import Ticket
from fixforward.llm import Completion, Usage


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9_]+", text.lower()) if len(w) > 2}


@dataclass
class FakeMeko:
    """In-memory Meko transport: datapacks, memories, knowledge, artifacts, conversations."""

    memories: dict[str, dict] = field(default_factory=dict)
    knowledge: list[dict] = field(default_factory=list)
    artifacts: dict[str, str] = field(default_factory=dict)
    conversations: dict[str, list[dict]] = field(default_factory=dict)
    calls: list[tuple[str, dict]] = field(default_factory=list)
    _n: int = 0

    def _id(self, prefix: str) -> str:
        self._n += 1
        return f"{prefix}-{self._n}"

    async def call(self, name: str, args: dict[str, Any]) -> Any:
        self.calls.append((name, dict(args)))
        dp = args.get("datapack_id")
        if name == "conversation_create":
            cid = self._id("conv")
            self.conversations[cid] = []
            return {"id": cid}
        if name == "conversation_add_message":
            self.conversations.setdefault(args["conversation_id"], []).append(args)
            return {"status": "accepted", "message_id": self._id("msg")}
        if name == "memory_add":
            mid = self._id("mem")
            self.memories[mid] = {"id": mid, "memory": args["text"], "datapack": dp, "agent_id": args.get("agent_id"),
                                  "promoted": False}
            return {"results": [{"id": mid, "memory": args["text"], "event": "ADD"}]}
        if name == "memory_update":
            m = self.memories[args["memory_id"]]
            if m["promoted"]:
                return {"error": "memory_is_promoted", "detail": "promoted memories are immutable"}
            m["memory"] = args["text"]
            return {"message": "updated"}
        if name == "memory_delete_by_id":
            self.memories.pop(args["memory_id"], None)
            return {"message": "deleted"}
        if name == "memory_promote":
            for mid in args["memory_ids"]:
                m = self.memories.pop(mid)
                m["promoted"] = True
                self.knowledge.append({"text": m["memory"], "datapack": m["datapack"], "document_id": mid})
            return {"inserted_ids": args["memory_ids"]}
        if name == "artifact_put":
            import base64

            content = base64.b64decode(args["content_base64"]).decode()
            h = hashlib.sha256(content.encode()).hexdigest()
            self.artifacts[h] = content
            return {"content_hash": h}
        if name == "artifact_get":
            return {"content": self.artifacts[args["content_hash"]]}
        if name in {"context_search", "knowledgebase_search", "memory_search"}:
            q = _tokens(args["query"])

            def score(text: str) -> float:
                t = _tokens(text)
                return round(min(1.0, 2 * len(q & t) / (len(q) or 1)), 3)

            mem = [dict(m, score=score(m["memory"])) for m in self.memories.values() if m["datapack"] == dp]
            mem = sorted([m for m in mem if m["score"] > 0.3], key=lambda m: -m["score"])[:5]
            kb = [dict(k, score=score(k["text"])) for k in self.knowledge if k["datapack"] == dp]
            kb = sorted([k for k in kb if k["score"] > 0.3], key=lambda k: -k["score"])[:5]
            if name == "knowledgebase_search":
                return {"results": kb}
            if name == "memory_search":
                return {"results": mem}
            best = max([m["score"] for m in mem] + [k["score"] for k in kb] + [0])
            band = "high" if best > 0.7 else "mid" if best > 0.4 else "low"
            return {"results": {"memory": mem, "knowledge_base": kb, "conversation": {"hits": [], "thread": []}},
                    "match_quality": band, "agent_hint": "fake"}
        if name == "track_token_usage":
            return {"recorded": True}
        if name.startswith("selflearning_"):
            return {"todos": [], "outcome": "improved"}
        raise AssertionError(f"FakeMeko does not implement {name}")

    def called(self) -> set[str]:
        return {n for n, _ in self.calls}


class FakeChat:
    """Rule-based model: follows remembered fixes, otherwise probes tools in a fixed order."""

    def __init__(self, tool_order: list[str]):
        self.tool_order = tool_order
        self.calls = 0

    async def complete(self, messages, *, model, json_mode, max_tokens) -> Completion:
        self.calls += 1
        system, user = messages[0]["content"], messages[-1]["content"]
        size = sum(len(m["content"]) for m in messages) // 4
        if "triage agent" in system:
            team = "billing" if re.search(r"refund|invoice|charge|payout", user, re.I) else "api"
            out = {"team": team, "language": "en", "summary": user.splitlines()[1][:120], "reasoning": "keywords"}
            return Completion(json.dumps(out), Usage(size, 20, 1, 1), model)
        observed = dict(re.findall(r"^(\w+): (.*)$", user.split("Observations so far:")[-1], re.M)) \
            if "Observations so far:" in user else {}
        for tool, text in observed.items():
            m = re.search(r"SIGNAL:(\w+)", text)
            if m:
                rc = m.group(1)
                fix = re.search(rf"- (F-[\w-]+) root_cause={rc} ", user)
                out = {"thought": f"{tool} shows {rc}", "action": "conclude", "root_cause": rc,
                       "reused_fix_id": fix.group(1) if fix else None, "fix_summary": f"Resolve {rc}",
                       "fix_steps": [f"apply remedy for {rc}"], "customer_reply": f"We found the cause ({rc}) and applied the remedy; please retry the failing request and tell us if anything still fails."}
                return Completion(json.dumps(out), Usage(size, 30, 1, 1), model)
        fix_line = re.search(r"- (F-[\w-]+) root_cause=(\w+) .*?steps: Verify with (\w+)", user)
        if fix_line and fix_line.group(3) not in observed:
            out = {"thought": "verify remembered fix", "action": "call_tool", "tool": fix_line.group(3)}
            return Completion(json.dumps(out), Usage(size, 15, 1, 1), model)
        for tool in self.tool_order:
            if tool not in observed:
                out = {"thought": "probe", "action": "call_tool", "tool": tool}
                return Completion(json.dumps(out), Usage(size, 15, 1, 1), model)
        out = {"thought": "no signal", "action": "conclude", "root_cause": "unknown", "customer_reply": "Escalating."}
        return Completion(json.dumps(out), Usage(size, 15, 1, 1), model)


TOOLS = [{"name": n, "description": n} for n in ("account_status", "api_key_scopes", "webhook_delivery_logs",
                                                  "recent_api_errors", "invoice_history")]
CATALOG = {
    "webhook_clock_skew": {"cluster": "webhooks", "signature_tool": "webhook_delivery_logs"},
    "webhook_tls_expired": {"cluster": "webhooks", "signature_tool": "recent_api_errors"},
    "refund_window_closed": {"cluster": "refunds", "signature_tool": "invoice_history"},
}


def ticket(tid: str, seq: int, rc: str | None, signal_tool: str, *, inject: bool = False,
           text: str = "Webhooks stopped arriving and deliveries fail with signature errors") -> Ticket:
    obs = {t["name"]: "normal" for t in TOOLS}
    if rc:
        obs[signal_tool] = f"anomaly SIGNAL:{rc}"
    return Ticket(id=tid, seq=seq, lang="en", segment="learn", customer="Acme", subject="Webhooks failing",
                  body=text, true_root_cause=rc, team="api", observations=obs, inject_wrong_fix=inject)
