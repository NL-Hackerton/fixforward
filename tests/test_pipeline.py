import pytest

from fixforward.agents import Env, Options
from fixforward.events import EventBus
from fixforward.llm import LLM
from fixforward.meko import MekoClient, MekoError
from fixforward.pipeline import process_ticket
from fixforward.policy import Datapacks
from fixforward.store import MemoryStore

from .fakes import CATALOG, TOOLS, FakeChat, FakeMeko, ticket

ORDER = ["account_status", "api_key_scopes", "recent_api_errors", "invoice_history", "webhook_delivery_logs"]


def make_env(mode="meko", **opts) -> tuple[Env, FakeMeko | None]:
    store = MemoryStore()
    bus = EventBus(store, "run-abcd")
    env = Env(mode=mode, llm=LLM(FakeChat(ORDER), "fake"), store=store, bus=bus, run_id="run-abcd",
              taxonomy="- webhook_clock_skew\n- webhook_tls_expired\n- refund_window_closed", tools_spec=TOOLS,
              docs_text="docs " * 2000, catalog=CATALOG, options=Options(**opts))
    fake = None
    if mode == "meko":
        fake = FakeMeko()
        env.meko = MekoClient(fake, datapacks=Datapacks("dp-shared", "dp-staging", "dp-billing"))
        env.staging_conversation = "conv-staging"
        fake.conversations["conv-staging"] = []
    return env, fake


async def test_second_ticket_reuses_fix_learned_by_first():
    env, fake = make_env()
    first = await process_ticket(env, ticket("T-1", 1, "webhook_clock_skew", "webhook_delivery_logs"))
    assert first.correct and first.stored_fix_id == "F-1-abcd" and first.tool_calls == 5
    second = await process_ticket(env, ticket("T-2", 2, "webhook_clock_skew", "webhook_delivery_logs"))
    assert second.correct
    assert second.reused_fix_id == "F-1-abcd"
    assert second.reuse_source["ticket"] == "T-1"
    assert second.tool_calls == 1  # verified the remembered fix once instead of exploring
    assert second.usage.input_tokens < first.usage.input_tokens


async def test_baseline_explores_every_time_with_full_docs():
    env, _ = make_env(mode="baseline")
    a = await process_ticket(env, ticket("T-1", 1, "webhook_clock_skew", "webhook_delivery_logs"))
    b = await process_ticket(env, ticket("T-2", 2, "webhook_clock_skew", "webhook_delivery_logs"))
    assert a.tool_calls == b.tool_calls == 5
    assert b.reused_fix_id is None


async def test_review_keeps_injected_wrong_fix_out_of_shared_memory():
    env, fake = make_env()
    r = await process_ticket(env, ticket("T-1", 1, "webhook_clock_skew", "webhook_delivery_logs", inject=True))
    assert not r.correct and r.candidate_decision == "rejected" and r.stored_fix_id is None
    shared = [m for m in fake.memories.values() if m["datapack"] == "dp-shared"]
    staging = [m for m in fake.memories.values() if m["datapack"] == "dp-staging"]
    assert shared == [] and staging == []  # candidate was staged, then removed after rejection


async def test_store_all_lets_wrong_fix_in():
    env, fake = make_env(governance="store_all")
    r = await process_ticket(env, ticket("T-1", 1, "webhook_clock_skew", "webhook_delivery_logs", inject=True))
    assert r.stored_fix_id == "F-1-abcd"
    assert env.fixes["F-1-abcd"].root_cause == "webhook_tls_expired"


async def test_reopen_before_graduation_marks_memory_superseded():
    env, fake = make_env()
    await process_ticket(env, ticket("T-1", 1, "webhook_clock_skew", "webhook_delivery_logs"))
    # Same symptoms, different cause: the reused fix does not verify, so a fresh diagnosis follows.
    # Force a wrong reuse by recording a reopen directly.
    from fixforward.agents import record_outcome

    await record_outcome(env, ticket("T-2", 2, "webhook_tls_expired", "recent_api_errors"), "F-1-abcd", True)
    fix = env.fixes["F-1-abcd"]
    assert fix.status == "superseded" and fix.reopen_count == 1
    updates = [a for n, a in fake.calls if n == "memory_update"]
    assert updates and updates[0]["text"].startswith("SUPERSEDED")


async def test_graduated_fix_is_demoted_in_postgres_weights_only():
    env, fake = make_env(graduate_after=2)
    for i in range(1, 4):
        await process_ticket(env, ticket(f"T-{i}", i, "webhook_clock_skew", "webhook_delivery_logs"))
    fix = env.fixes["F-1-abcd"]
    assert fix.graduated and "memory_promote" in fake.called()
    from fixforward.agents import record_outcome

    await record_outcome(env, ticket("T-9", 9, "webhook_tls_expired", "recent_api_errors"), "F-1-abcd", True)
    assert fix.status == "superseded"
    assert not any(n == "memory_update" for n, _ in fake.calls)  # promoted memories are immutable in Meko
    nxt = await process_ticket(env, ticket("T-10", 10, "webhook_clock_skew", "webhook_delivery_logs"))
    assert nxt.reused_fix_id != "F-1-abcd"


async def test_specialists_cannot_write_shared_memory():
    env, _ = make_env()
    with pytest.raises(PermissionError):
        await env.meko.call("memory_add", agent_id="api-specialist", conversation_id="c", text="x")
    with pytest.raises(PermissionError):
        await env.meko.call("knowledgebase_search", agent_id="api-specialist", conversation_id="c",
                            datapack="billing", query="x")


async def test_proven_fix_takes_fast_lane_with_one_model_call():
    env, fake = make_env()
    for i in (1, 2):
        await process_ticket(env, ticket(f"T-{i}", i, "webhook_clock_skew", "webhook_delivery_logs"))
    third = await process_ticket(env, ticket("T-3", 3, "webhook_clock_skew", "webhook_delivery_logs"))
    assert third.reused_fix_id == "F-1-abcd" and third.correct
    assert third.usage.calls == 1  # routing skipped, verification tool pre-run, one call to answer
