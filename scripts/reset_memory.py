"""Delete FixForward's memories from its datapacks before a fresh benchmark run.

Knowledge documents stay. Memories that Meko extracted from saved conversation turns are
removed too (they live in the namespace of the agent that wrote the turn).

python scripts/reset_memory.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fixforward.config import load_settings  # noqa: E402
from fixforward.meko import McpTransport, MekoClient  # noqa: E402

AGENTS = ["curator", "triage", "api-specialist", "billing-specialist", "reviewer", "gap-finder", "setup", "meko_agent"]


async def main() -> None:
    settings = load_settings()
    state = json.loads(settings.state_file.read_text())
    async with McpTransport(settings.meko_url, settings.meko_api_key) as transport:
        meko = MekoClient(transport, backend=settings.meko_backend)
        conv = await meko.new_conversation("setup", "memory reset")
        for role, dp in state["datapacks"].items():
            for agent in AGENTS:
                total = 0
                for _ in range(20):
                    res = await meko.call("memory_delete_all", agent_id=agent, conversation_id=conv, datapack_id=dp)
                    total += int(res.get("deleted_count") or 0)
                    if res.get("complete", True):
                        break
                if total:
                    print(f"{role}: deleted {total} memories of {agent}")


if __name__ == "__main__":
    asyncio.run(main())
