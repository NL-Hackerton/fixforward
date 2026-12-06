"""Knowledge-base upload through Meko's presigned S3 POST (knowledgebase_upload_document)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import tempfile
from pathlib import Path

import httpx2

from .meko import MekoClient


async def upload_document(meko: MekoClient, *, agent_id: str, conversation_id: str, filename: str,
                          data: bytes, datapack: str | None = None, wait: bool = True,
                          timeout_s: float = 300, path: "Path | None" = None) -> dict:
    """Upload one file to a datapack's knowledge base and (optionally) wait until it is indexed.

    Returns the final status payload, or the upload response when the content was already present.
    """
    if meko.backend == "local":
        # The local server reads files from disk itself (knowledgebase_upload_file).
        if path is None:
            path = Path(tempfile.mkdtemp()) / filename
            path.write_bytes(data)
        ticket = await meko.call("knowledgebase_upload_file", agent_id=agent_id, conversation_id=conversation_id,
                                 datapack=datapack, path=str(path.resolve()))
        return await _wait_indexed(meko, ticket, agent_id, conversation_id, datapack, wait, timeout_s)
    ticket = await meko.call(
        "knowledgebase_upload_document", agent_id=agent_id, conversation_id=conversation_id, datapack=datapack,
        filename=filename, size=len(data), content_hash=hashlib.sha256(data).hexdigest(),
        content_head_base64=base64.b64encode(data[:3072]).decode(),
    )
    if ticket.get("already_uploaded"):
        return {"state": "completed", "already_uploaded": True, **ticket}
    url, fields = ticket["url"], ticket.get("fields") or {}
    files = {"file": (filename, data)}
    async with httpx2.AsyncClient(timeout=60) as http:
        resp = await http.post(url, data=fields, files=files)
    if resp.status_code >= 300:
        raise RuntimeError(f"upload of {filename} failed: HTTP {resp.status_code} {resp.text[:300]}")
    return await _wait_indexed(meko, ticket, agent_id, conversation_id, datapack, wait, timeout_s)


async def _wait_indexed(meko: MekoClient, ticket: dict, agent_id: str, conversation_id: str, datapack: str | None,
                        wait: bool, timeout_s: float) -> dict:
    if ticket.get("already_uploaded") or ticket.get("state") == "completed":
        return {"state": "completed", **ticket}
    key = ticket.get("key") or ticket.get("document_key")
    if not wait or not key:
        return {"state": "uploaded", "key": key}
    deadline = asyncio.get_running_loop().time() + timeout_s
    status: dict = {}
    while asyncio.get_running_loop().time() < deadline:
        status = await meko.call("knowledgebase_document_status", agent_id=agent_id, conversation_id=conversation_id,
                                 datapack=datapack, document_key=key)
        if status.get("state") in {"completed", "failed", "abandoned", "oversized"}:
            break
        await asyncio.sleep(5)
    status.setdefault("key", key)
    return status
