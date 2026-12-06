"""Single entry point for every Meko call (AD-1).

`MekoClient` adds `conversation_id`, `agent_id` and `datapack_id` to each tool call,
meters the Free-plan lifetime quotas, refuses tools the selected backend does not
register, and reports every call to the event bus so the dashboard and the
Postgres `steps` table see the same trace.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable, Protocol

from . import policy

# Free-plan lifetime allowances (docs: reference/mcp-server "Usage quotas").
FREE_QUOTAS: dict[str, int] = {
    "conversation_add_message": 1000,
    "memory_add": 10000,
    "memory_search": 1000,
    "knowledgebase_search": 1000,
    "context_search": 1000,
}

# Tools the open-source local server does not register (yugabyte/meko tools.go).
LOCAL_UNAVAILABLE = frozenset(
    {
        "track_token_usage",
        "selflearning_status",
        "selflearning_query_log",
        "selflearning_shortfalls",
        "selflearning_verify",
    }
    | {f"amp_{n}" for n in (
        "cluster_create", "cluster_list", "cluster_get", "cluster_delete",
        "branch_create", "branch_list", "branch_get", "branch_delete",
        "compute_create", "compute_list", "compute_get", "compute_delete",
        "compute_resize", "core_budget",
    )}
)

# Tools whose schema has no agent_id parameter (Meko rejects unexpected arguments).
NO_AGENT_ARG = frozenset(
    {"datapack_create", "datapack_delete", "datapack_describe", "datapack_list", "datapack_search",
     "datapack_update", "knowledgebase_delete_document", "track_token_usage"}
    | {n for n in LOCAL_UNAVAILABLE if n.startswith(("amp_", "selflearning_"))}
)
PROJECT_PREFIX = "project_"

# The only tool that works without a conversation; every other Meko tool requires one.
NO_CONVERSATION = frozenset({"conversation_create"})


class MekoError(RuntimeError):
    """A tool returned an error payload or the transport failed."""


class QuotaExceeded(MekoError):
    """The local meter stopped a call before it could exhaust a lifetime quota."""


class ToolUnavailable(MekoError):
    """The selected backend does not register this tool."""


class Transport(Protocol):
    async def call(self, name: str, arguments: dict[str, Any]) -> Any: ...


@dataclass
class MekoCall:
    tool: str
    agent_id: str | None
    conversation_id: str | None
    arguments: dict[str, Any]
    result: Any
    latency_ms: int
    ok: bool
    error: str | None = None


Listener = Callable[[MekoCall], Awaitable[None] | None]


class QuotaMeter:
    """Counts metered calls; persisted so the lifetime allowance survives restarts."""

    def __init__(self, path: Path | None, limits: dict[str, int] | None = None, stop_ratio: float = 0.8):
        self.path = path
        self.limits = dict(FREE_QUOTAS if limits is None else limits)
        self.stop_ratio = stop_ratio
        self.used: dict[str, int] = {}
        if path and path.exists():
            self.used = {k: int(v) for k, v in json.loads(path.read_text()).items()}

    def check(self, tool: str) -> None:
        limit = self.limits.get(tool)
        if limit is None:
            return
        if self.used.get(tool, 0) + 1 > int(limit * self.stop_ratio):
            raise QuotaExceeded(
                f"{tool}: {self.used.get(tool, 0)} of {limit} lifetime calls used; "
                f"meter stops at {self.stop_ratio:.0%}"
            )

    def record(self, tool: str) -> None:
        if tool not in self.limits:
            return
        if self.path and self.path.exists():
            # Re-read first: several runs may share the meter file.
            on_disk = {k: int(v) for k, v in json.loads(self.path.read_text()).items()}
            self.used = {k: max(v, self.used.get(k, 0)) for k, v in on_disk.items()} | {
                k: v for k, v in self.used.items() if k not in on_disk}
        self.used[tool] = self.used.get(tool, 0) + 1
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.used, indent=1, sort_keys=True))

    def snapshot(self) -> dict[str, dict[str, int]]:
        return {k: {"used": self.used.get(k, 0), "limit": v} for k, v in self.limits.items()}


def parse_tool_result(result: dict) -> Any:
    """Turn an MCP `tools/call` result object into plain JSON data.

    Meko wraps results as a JSON string in `structuredContent.result`; some servers only
    return the same JSON in the first text content block.
    """
    structured = result.get("structuredContent")
    payload: Any = None
    if isinstance(structured, dict) and "result" in structured:
        payload = structured["result"]
    elif structured is not None:
        payload = structured
    else:
        for block in result.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "text":
                payload = block.get("text")
                break
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            pass
    if result.get("isError"):
        raise MekoError(f"tool error: {payload}")
    return payload


def error_of(payload: Any) -> str | None:
    """Meko reports many failures as a successful call whose payload carries `error`."""
    if isinstance(payload, dict) and payload.get("error"):
        detail = payload.get("detail") or payload.get("message") or ""
        return f"{payload['error']}: {detail}".strip(": ")
    if isinstance(payload, str) and ("validation error" in payload or payload.startswith("Error")):
        return payload
    return None


def _decode_rpc(body: str, request_id: int) -> dict:
    """A Streamable-HTTP response is either one JSON object or an SSE stream of them."""
    text = body.strip()
    if text.startswith("{"):
        return json.loads(text)
    for line in text.splitlines():
        if line.startswith("data:"):
            data = line[5:].strip()
            if data:
                msg = json.loads(data)
                if msg.get("id") == request_id:
                    return msg
    raise MekoError(f"no JSON-RPC response for request {request_id}")


class McpTransport:
    """Minimal Streamable-HTTP MCP client for Meko Cloud and the local Meko server.

    Meko needs only `initialize` and `tools/call`; a direct JSON-RPC client works with both the
    Cloud server and the open-source local server, which the MCP SDK 2.x session did not.
    """

    PROTOCOL = "2025-06-18"

    def __init__(self, url: str, api_key: str, user_agent: str = "fixforward/0.1"):
        self.url = url
        self.api_key = api_key
        self.user_agent = user_agent
        self._http = None
        self._session_id: str | None = None
        self._next_id = 0

    async def __aenter__(self) -> "McpTransport":
        import httpx2

        headers = {"User-Agent": self.user_agent, "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        self._http = httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(30.0, read=360.0))
        init = await self._request("initialize", {"protocolVersion": self.PROTOCOL, "capabilities": {},
                                                  "clientInfo": {"name": "fixforward", "version": "0.1"}})
        if "error" in init:
            raise MekoError(f"initialize failed: {init['error']}")
        await self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return self

    async def __aexit__(self, *exc) -> None:
        if self._http is not None:
            await self._http.aclose()
        self._http = None

    async def _post(self, body: dict):
        headers = {"Mcp-Session-Id": self._session_id} if self._session_id else {}
        resp = await self._http.post(self.url, json=body, headers=headers)
        if resp.headers.get("mcp-session-id"):
            self._session_id = resp.headers["mcp-session-id"]
        if resp.status_code >= 400:
            raise MekoError(f"HTTP {resp.status_code}: {resp.text[:300]}")
        return resp

    async def _request(self, method: str, params: dict) -> dict:
        self._next_id += 1
        rid = self._next_id
        resp = await self._post({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        return _decode_rpc(resp.text, rid)

    async def call(self, name: str, arguments: dict[str, Any]) -> Any:
        if self._http is None:
            raise MekoError("transport is not open")
        msg = await self._request("tools/call", {"name": name, "arguments": arguments})
        if "error" in msg:
            raise MekoError(f"{msg['error'].get('message')}: {msg['error'].get('data')}")
        return parse_tool_result(msg["result"])

    async def list_tools(self) -> list[dict]:
        msg = await self._request("tools/list", {})
        return msg.get("result", {}).get("tools", [])


@dataclass
class MekoClient:
    transport: Transport
    datapack_id: str = ""
    backend: str = "cloud"
    meter: QuotaMeter | None = None
    datapacks: policy.Datapacks | None = None
    listeners: list[Listener] = field(default_factory=list)
    calls: list[MekoCall] = field(default_factory=list)

    def available(self, tool: str) -> bool:
        return not (self.backend == "local" and tool in LOCAL_UNAVAILABLE)

    async def call(
        self,
        tool: str,
        *,
        agent_id: str | None = None,
        conversation_id: str | None = None,
        datapack: str | None = None,
        **arguments: Any,
    ) -> Any:
        """Call one Meko tool.

        `datapack` is a logical role (`shared`, `staging`, `billing`); it is mapped to the
        deployment's datapack id and checked against the agent's allow-list (FR-017).
        """
        if not self.available(tool):
            raise ToolUnavailable(f"{tool} is not registered on the {self.backend} backend")
        args = {k: v for k, v in arguments.items() if v is not None}
        role: str | None = None
        if "datapack_id" not in args and tool not in {"datapack_create", "datapack_list", "datapack_search"}:
            if self.datapacks is not None:
                role = datapack or policy.SHARED
                args["datapack_id"] = self.datapacks.id_for(role)
            elif self.datapack_id:
                args["datapack_id"] = self.datapack_id
        elif self.datapacks is not None:
            role = self.datapacks.role_of(args["datapack_id"])
        caller = args.pop("agent_id", None) or agent_id
        if caller is not None and tool not in NO_AGENT_ARG and not tool.startswith(PROJECT_PREFIX):
            args["agent_id"] = caller
        if conversation_id is not None:
            args["conversation_id"] = conversation_id
        elif tool not in NO_CONVERSATION:
            raise MekoError(f"{tool} needs a conversation_id")
        if "metadata" in args and not isinstance(args["metadata"], str):
            args["metadata"] = json.dumps(args["metadata"], ensure_ascii=False)
        if self.datapacks is not None:
            policy.check(caller or "setup", tool, role)
        if self.meter and self.backend == "cloud":
            self.meter.check(tool)
        started = time.perf_counter()
        error: str | None = None
        payload: Any = None
        try:
            payload = await self.transport.call(tool, args)
            error = error_of(payload)
        except MekoError as exc:
            error = str(exc)
        except Exception as exc:  # transport failures surface as MekoError
            error = f"{type(exc).__name__}: {exc}"
        latency = int((time.perf_counter() - started) * 1000)
        if self.meter and self.backend == "cloud":
            self.meter.record(tool)
        record = MekoCall(tool, caller, args.get("conversation_id"), args, payload, latency, error is None, error)
        self.calls.append(record)
        for listener in self.listeners:
            out = listener(record)
            if hasattr(out, "__await__"):
                await out
        if error:
            raise MekoError(f"{tool}: {error}")
        return payload

    # --- conveniences used by the agents -------------------------------------------------

    async def new_conversation(self, agent_id: str, title: str, metadata: dict | None = None,
                               run_id: str | None = None) -> str:
        res = await self.call("conversation_create", agent_id=agent_id, title=title,
                              metadata=metadata or {}, run_id=run_id)
        return res.get("id") or res["conversation_id"]

    async def add_turn(self, conversation_id: str, agent_id: str, *, input: str, output: str,
                       reasoning: str | None = None, plan: list[str] | None = None,
                       metadata: dict | None = None) -> dict:
        return await self.call("conversation_add_message", agent_id=agent_id, conversation_id=conversation_id,
                               input=input, output=output, reasoning=reasoning, plan=plan, metadata=metadata)
