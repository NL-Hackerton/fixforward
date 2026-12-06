"""Checks for the deterministic Ledgerline data generator (data/generate.py) and the tool simulator."""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

from fixforward.domain import Ticket
from fixforward.tools_sim import DiagnosticTools, load_catalog, load_tickets, load_tools

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _load_generator():
    spec = importlib.util.spec_from_file_location("ff_data_generate", DATA_DIR / "generate.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gen = _load_generator()
from content import catalog as C  # noqa: E402  (data/ is on sys.path after loading the generator)

TOOL_NAMES = {"account_status", "api_key_scopes", "webhook_delivery_logs", "recent_api_errors", "invoice_history",
              "payment_method_status", "rate_limit_usage", "region_settings"}
CLOCK, V2 = "webhook_clock_skew", "webhook_sig_v2_required"


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("generated")
    assert gen.main(["--seed", "7", "--out", str(path)]) == 0
    return path


@pytest.fixture(scope="module")
def tickets(out) -> list[Ticket]:
    return load_tickets(out / "tickets.jsonl")


@pytest.fixture(scope="module")
def catalog(out) -> dict[str, dict]:
    return {c["id"]: c for c in load_catalog(out / "catalog.json")}


def test_ticket_fields_match_domain(out):
    expected = [f.name for f in dataclasses.fields(Ticket)]
    for line in (out / "tickets.jsonl").read_text(encoding="utf-8").splitlines():
        assert list(json.loads(line)) == expected


def test_counts_per_segment_and_lang(tickets):
    assert [t.seq for t in tickets] == list(range(1, 81))
    assert [t.id for t in tickets] == [f"T-{i:03d}" for i in range(1, 81)]
    by = Counter((t.segment, t.lang) for t in tickets)
    assert by == {("learn", "en"): 36, ("learn", "ko"): 12, ("validate", "en"): 12, ("validate", "ko"): 12,
                  ("unknown", "en"): 4, ("unknown", "ko"): 4}
    for t in tickets:
        expected = "learn" if t.seq <= 48 else "validate" if t.seq <= 72 else "unknown"
        assert t.segment == expected
        assert (t.true_root_cause is None) == (t.segment == "unknown")
        assert t.customer and t.subject and t.body


def test_korean_tickets_are_korean(tickets):
    for t in tickets:
        hangul = len(re.findall(r"[\uac00-\ud7a3]", t.subject + t.body))
        assert (hangul > 20) == (t.lang == "ko"), t.id


def test_body_length_and_no_cause_ids(tickets, catalog):
    for t in tickets:
        sentences = [s for s in re.split(r"(?<=[.?!다요])\s+", t.body.strip()) if s]
        assert 2 <= len(sentences) <= 6, (t.id, t.body)
        text = (t.subject + " " + t.body).lower()
        assert not [cid for cid in catalog if cid in text], t.id


def test_learn_cause_frequencies(tickets):
    learn = Counter(t.true_root_cause for t in tickets if t.segment == "learn")
    assert set(learn) == {c["id"] for c in C.ROOT_CAUSES} | {V2}
    assert all(n >= 3 for n in learn.values())
    assert all(3 <= learn[c["id"]] <= 5 for c in C.ROOT_CAUSES)
    for cause in learn:  # every repeat comes after a first occurrence in learn
        seqs = [t.seq for t in tickets if t.segment == "learn" and t.true_root_cause == cause]
        assert seqs == sorted(seqs) and len(seqs) >= 3


def test_validate_uses_learn_causes_with_unseen_phrasing(tickets):
    learn = [t for t in tickets if t.segment == "learn"]
    validate = [t for t in tickets if t.segment == "validate"]
    assert {t.true_root_cause for t in validate} <= {t.true_root_cause for t in learn}
    learn_bodies = {t.body for t in learn}
    learn_subjects = {t.subject for t in learn}
    for t in validate:
        assert t.body not in learn_bodies and t.subject not in learn_subjects
    assert any(t.true_root_cause == V2 and t.after_drift for t in validate)


def test_drift_preconditions(tickets):
    assert sum(t.true_root_cause == CLOCK for t in tickets if t.seq < 33) >= 4
    assert not [t.id for t in tickets if t.seq >= 33 and t.true_root_cause == CLOCK]
    assert sum(t.true_root_cause == V2 for t in tickets if 33 <= t.seq <= 48) >= 3
    assert not [t.id for t in tickets if t.seq < 33 and t.true_root_cause == V2]
    for t in tickets:
        assert t.after_drift == (t.true_root_cause == V2)
        if t.after_drift:
            obs = t.observations["webhook_delivery_logs"]
            assert "v1 signatures were retired" in obs and "No signatures found matching" in obs


def test_inject_wrong_fix_on_first_occurrences(tickets):
    injected = [t for t in tickets if t.inject_wrong_fix]
    assert len(injected) == 3
    assert len({t.true_root_cause for t in injected}) == 3
    for t in injected:
        assert t.segment == "learn"
        same = [u.seq for u in tickets if u.true_root_cause == t.true_root_cause]
        assert t.seq == min(same) and len(same) > 1 and max(same) > t.seq


def test_all_observations_present(tickets, out):
    tools = load_tools(out / "tools.json")
    assert {t["name"] for t in tools} == TOOL_NAMES and len(tools) == 8
    for t in tickets:
        assert set(t.observations) == TOOL_NAMES, t.id
        assert all(isinstance(v, str) and len(v) > 40 for v in t.observations.values())
        assert "{" not in "".join(t.observations.values()).replace("{id}", "")


def _marker(template: str) -> str:
    """Longest literal chunk of a signature template; it appears only when the signature is shown."""
    return max(re.split(r"\{[^{}]*\}", template), key=len).strip()


def test_signature_tools_reveal_cause_and_siblings_look_normal(tickets, catalog):
    for t in tickets:
        cause = t.true_root_cause or next(
            c["id"] for c in C.UNKNOWN_CAUSES if _marker(c["signature_template"]) in t.observations[c["signature_tool"]])
        spec = catalog[cause]
        assert _marker(spec["signature_template"]) in t.observations[spec["signature_tool"]], t.id
        for other in catalog.values():
            if other["id"] != cause and other["cluster"] == spec["cluster"]:
                assert _marker(other["signature_template"]) not in t.observations[other["signature_tool"]], (t.id, other["id"])


def test_unknown_tickets_cover_each_unknown_cause(tickets, catalog):
    unknown = [t for t in tickets if t.segment == "unknown"]
    found = []
    for t in unknown:
        hits = [c for c in C.UNKNOWN_CAUSES if _marker(c["signature_template"]) in t.observations[c["signature_tool"]]]
        assert len(hits) == 1, t.id
        found.append(hits[0]["id"])
        assert hits[0]["cluster"] in {c["cluster"] for c in C.ROOT_CAUSES}
        assert t.team == hits[0]["team"]
    assert sorted(found) == sorted(c["id"] for c in C.UNKNOWN_CAUSES)


def test_catalog_and_taxonomy(out, catalog):
    known = [catalog[c["id"]] for c in C.ROOT_CAUSES]
    assert len(known) == 12
    assert Counter(c["team"] for c in known) == {"billing": 6, "api": 6}
    assert sorted(Counter(c["cluster"] for c in known).values()) == [3, 3, 3, 3]
    assert sum(not c["documented"] for c in known) == 3
    assert catalog[V2]["documented"] and catalog[V2]["cluster"] == catalog[CLOCK]["cluster"]
    unknown = [c for c in catalog if c.startswith("unknown_")]
    assert len(unknown) == 8 and len(catalog) == 21
    for c in catalog.values():
        assert set(c) == {"id", "team", "cluster", "title", "symptoms", "signature_tool", "signature_template",
                          "fix_summary", "fix_steps", "documented"}
        assert c["signature_tool"] in TOOL_NAMES and c["fix_steps"]
    lines = (out / "taxonomy.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 13
    ids = [re.match(r"- ([a-z0-9_]+): \S", line).group(1) for line in lines]
    assert set(ids) == {c["id"] for c in known} | {V2}


def test_docs_do_not_explain_undocumented_causes(out, catalog):
    undocumented = [c["id"] for c in catalog.values() if c["id"] in {x["id"] for x in C.ROOT_CAUSES} and not c["documented"]]
    assert sorted(undocumented) == sorted(C.UNDOCUMENTED_KEYWORDS)
    for folder in ("docs", "docs_large"):
        for path in (out / folder).glob("*.md"):
            text = path.read_text(encoding="utf-8").lower()
            for cause in undocumented:
                assert cause not in text, (path.name, cause)
                for kw in C.UNDOCUMENTED_KEYWORDS[cause]:
                    assert kw.lower() not in text, (path.name, cause, kw)


def test_docs_sets(out):
    core = sorted(p.name for p in (out / "docs").glob("*.md"))
    large = sorted(p.name for p in (out / "docs_large").glob("*.md"))
    assert len(core) == 12 and len(large) == 60 and set(core) <= set(large)
    for name in core:
        text = (out / "docs" / name).read_text(encoding="utf-8")
        words = sum(1 for w in text.split() if re.search(r"[A-Za-z0-9]", w))
        assert 300 <= words <= 900, (name, words)
    troubleshooting = (out / "docs" / "troubleshooting.md").read_text(encoding="utf-8")
    assert "Timestamp outside the tolerance zone" in troubleshooting and "v2" in troubleshooting
    assert "2026-11-16" in (out / "docs" / "changelog.md").read_text(encoding="utf-8")


def test_billing_records(out):
    records = [json.loads(line) for line in (out / "billing_records.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(records) == 30 and len({r["customer"] for r in records}) == 30
    for r in records:
        assert {"customer", "plan", "invoices", "refund_exceptions"} <= set(r)


def test_manifest_hashes_and_determinism(out, tmp_path):
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["seed"] == 7
    assert manifest["counts"]["segment"] == {"learn": 48, "unknown": 8, "validate": 24}
    for rel, digest in manifest["files"].items():
        assert hashlib.sha256((out / rel).read_bytes()).hexdigest() == digest
    assert len(manifest["files"]) == 5 + 12 + 60
    again = gen.generate(7, tmp_path / "again")
    assert again["files"] == manifest["files"]
    assert (tmp_path / "again" / "manifest.json").read_bytes() == (out / "manifest.json").read_bytes()
    other = gen.generate(8, tmp_path / "other")
    assert other["files"]["tickets.jsonl"] != manifest["files"]["tickets.jsonl"]


def test_diagnostic_tools(tickets, out):
    ticket = tickets[0]
    tools = DiagnosticTools(load_tools(out / "tools.json"), ticket)
    assert set(tools.names()) == TOOL_NAMES
    assert len(tools.describe().splitlines()) == 8
    assert tools.call("region_settings") == ticket.observations["region_settings"]
    assert tools.call("no_such_tool").startswith("ERROR: unknown tool")
    assert tools.calls == ["region_settings", "no_such_tool"]
