import pytest

from fixforward.domain import Fix
from fixforward.meko import MekoClient, MekoError, QuotaExceeded, QuotaMeter, ToolUnavailable
from fixforward.policy import Datapacks
from fixforward.rerank import Candidate, rerank

from .fakes import FakeMeko


def client(**kw) -> tuple[MekoClient, FakeMeko]:
    fake = FakeMeko()
    return MekoClient(fake, datapacks=Datapacks("dp-s", "dp-st", "dp-b"), **kw), fake


async def test_every_tool_but_conversation_create_needs_a_conversation():
    meko, _ = client()
    with pytest.raises(MekoError):
        await meko.call("context_search", agent_id="triage", query="x")
    assert (await meko.call("conversation_create", agent_id="triage", title="t"))["id"]


async def test_datapack_role_is_mapped_and_agent_id_dropped_where_schema_lacks_it():
    meko, fake = client()
    await meko.call("memory_add", agent_id="curator", conversation_id="c", datapack="staging", text="x")
    await meko.call("track_token_usage", agent_id="curator", conversation_id="c", name="n",
                    input_tokens=1, output_tokens=1, total_tokens=2, model="m")
    add, track = fake.calls
    assert add[1]["datapack_id"] == "dp-st" and add[1]["agent_id"] == "curator"
    assert "agent_id" not in track[1] and track[1]["datapack_id"] == "dp-s"


async def test_meter_stops_before_lifetime_quota(tmp_path):
    meter = QuotaMeter(tmp_path / "q.json", limits={"context_search": 10}, stop_ratio=0.8)
    meko, _ = client(meter=meter)
    for _ in range(8):
        await meko.call("context_search", agent_id="triage", conversation_id="c", query="x")
    with pytest.raises(QuotaExceeded):
        await meko.call("context_search", agent_id="triage", conversation_id="c", query="x")
    assert QuotaMeter(tmp_path / "q.json", limits={"context_search": 10}).used["context_search"] == 8


async def test_local_backend_refuses_cloud_only_tools():
    meko, _ = client(backend="local")
    with pytest.raises(ToolUnavailable):
        await meko.call("selflearning_status", agent_id="gap-finder", conversation_id="c")


async def test_error_payload_raises():
    meko, fake = client()
    mid = (await meko.call("memory_add", agent_id="curator", conversation_id="c", text="x"))["results"][0]["id"]
    await meko.call("memory_promote", agent_id="curator", conversation_id="c", memory_ids=[mid])
    fake.memories[mid] = {"id": mid, "memory": "x", "datapack": "dp-s", "promoted": True}
    with pytest.raises(MekoError, match="memory_is_promoted"):
        await meko.call("memory_update", agent_id="curator", conversation_id="c", memory_id=mid, text="y")


def _fix(fid, reuse=0, ok=0, status="active"):
    return Fix(id=fid, root_cause="rc", summary="", steps=[], source_agent="a", source_ticket="t",
               reuse_count=reuse, success_count=ok, status=status)


def test_rerank_prefers_proven_fixes_and_drops_superseded():
    proven, fresh, dead = _fix("F-1", 4, 4), _fix("F-2"), _fix("F-3", 3, 3, "superseded")
    hits = [Candidate(fresh, 0.80, "memory", ""), Candidate(proven, 0.70, "memory", ""),
            Candidate(dead, 0.95, "knowledge", "")]
    ranked = rerank(hits)
    assert [h.fix.id for h in ranked] == ["F-1", "F-2"]
    assert [h.fix.id for h in rerank(hits, use_outcomes=False)] == ["F-3", "F-2", "F-1"]
