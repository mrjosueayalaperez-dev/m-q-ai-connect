"""C6 Audit Chain component: typed event recording over the
hash-chained log, CHAIN-INTACT / CHAIN-BROKEN verdicts, tamper
detection, and persistence across instances.

The chain records local component events only. Nothing here is a
live connection record.
"""
import json

import pytest

from mqconnect import validate_envelope
from mqconnect.connect_audit import (
    CHAIN_BROKEN,
    CHAIN_INTACT,
    ConnectAuditChain,
)
from mqconnect.connect_registry import ConnectRegistry
from conftest import make_envelope


def test_records_all_three_event_classes_and_verifies(tmp_path):
    chain = ConnectAuditChain(tmp_path / "audit.jsonl")
    chain.record_registry_change(agent_id="muse", action="SEEDED",
                                 detail={"connection_status": "LOCALLY_REGISTERED"})
    chain.record_envelope_validation(message_id="MUSE-TEST-1", author="Muse",
                                     addressee="Zelator", valid=True)
    chain.record_verdict(message_id="ZELATOR-TEST-1", verdict="PASS",
                         reviewer="Zelator", in_reply_to="MUSE-TEST-1")
    records = chain.records()
    assert [r["event"] for r in records] == [
        "REGISTRY_CHANGE", "ENVELOPE_VALIDATION", "VERDICT",
    ]
    assert records[0]["prev_hash"] == "0" * 64
    assert records[1]["prev_hash"] == records[0]["hash"]
    assert records[2]["prev_hash"] == records[1]["hash"]
    result = chain.verify()
    assert result["verdict"] == CHAIN_INTACT
    assert result["first_bad_seq"] is None


def test_records_a_real_envelope_validation_outcome(tmp_path):
    chain = ConnectAuditChain(tmp_path / "audit.jsonl")
    envelope = make_envelope()
    result = validate_envelope(envelope)
    assert result.ok
    chain.record_envelope_validation(
        message_id=envelope["message_id"], author=envelope["author"],
        addressee=envelope["addressee"], valid=result.ok,
        errors=list(result.schema_errors) + list(result.semantic),
    )
    bad = dict(envelope, author="Nobody")
    bad_result = validate_envelope(bad)
    assert not bad_result.ok
    chain.record_envelope_validation(
        message_id=bad["message_id"], author=bad["author"],
        addressee=bad["addressee"], valid=bad_result.ok,
        errors=list(bad_result.schema_errors) + list(bad_result.semantic),
    )
    records = chain.records()
    assert records[0]["data"]["valid"] is True
    assert records[1]["data"]["valid"] is False
    assert records[1]["data"]["errors"]
    assert chain.verify()["verdict"] == CHAIN_INTACT


def test_tampered_history_is_chain_broken_at_the_break_point(tmp_path):
    path = tmp_path / "audit.jsonl"
    chain = ConnectAuditChain(path)
    chain.record_registry_change(agent_id="muse", action="SEEDED")
    chain.record_verdict(message_id="ZELATOR-TEST-1", verdict="PASS",
                         reviewer="Zelator")
    chain.record_registry_change(agent_id="zelator", action="SEEDED")
    lines = path.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[1])
    rec["data"]["verdict"] = "CERTIFIED"  # rewrite history
    lines[1] = json.dumps(rec)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = ConnectAuditChain(path).verify()
    assert result["verdict"] == CHAIN_BROKEN
    assert result["first_bad_seq"] == 2


def test_deleted_entry_is_chain_broken(tmp_path):
    path = tmp_path / "audit.jsonl"
    chain = ConnectAuditChain(path)
    for i in range(3):
        chain.record_registry_change(agent_id="muse", action=f"CHANGE_{i}")
    lines = path.read_text(encoding="utf-8").splitlines()
    del lines[1]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert ConnectAuditChain(path).verify()["verdict"] == CHAIN_BROKEN


def test_chain_persists_across_instances(tmp_path):
    path = tmp_path / "audit.jsonl"
    first = ConnectAuditChain(path)
    first.record_registry_change(agent_id="muse", action="SEEDED")
    first.record_verdict(message_id="ZELATOR-TEST-1", verdict="PASS",
                         reviewer="Zelator")
    # A new instance over the same file continues the same chain.
    second = ConnectAuditChain(path)
    second.record_envelope_validation(message_id="MUSE-TEST-2",
                                      author="Muse", addressee="Zelator",
                                      valid=True)
    records = second.records()
    assert len(records) == 3
    assert records[2]["prev_hash"] == records[1]["hash"]
    assert second.verify()["verdict"] == CHAIN_INTACT


def test_registry_mutations_are_recorded_in_the_chain(tmp_path):
    chain = ConnectAuditChain(tmp_path / "audit.jsonl")
    reg = ConnectRegistry.seeded(tmp_path / "registry.json", audit=chain)
    reg.add_specified("grok", "Marketing Drafts & Research",
                      source="Team Charter roster, Nov 2026")
    events = [(r["data"]["agent_id"], r["data"]["action"]) for r in chain.records()]
    assert events == [
        ("muse", "SEEDED"),
        ("zelator", "SEEDED"),
        ("grok", "ADDED_SPECIFIED"),
    ]
    assert chain.verify()["verdict"] == CHAIN_INTACT


def test_empty_chain_verifies_intact(tmp_path):
    chain = ConnectAuditChain(tmp_path / "audit.jsonl")
    result = chain.verify()
    assert result["verdict"] == CHAIN_INTACT
    assert result["first_bad_seq"] is None
