"""Durable key registration + ladder persistence (synthetic keys only)."""
import base64
import json

import pytest

from mqconnect.identity import public_key_fingerprint
from mqconnect.registry import AgentRegistry, RegistryError

SYNTHETIC_PUBLIC = base64.b64encode(bytes(range(32))).decode()


def test_persist_public_key_writes_issued_keys(tmp_path):
    target = tmp_path / "issued_keys.json"
    reg = AgentRegistry()
    agent = reg.persist_public_key(
        "grok", SYNTHETIC_PUBLIC, evidence="synthetic test channel",
        issued="2026-12-12", channel="test", path=target)
    data = json.loads(target.read_text())
    assert data["grok"]["status"] == "ISSUED"
    assert data["grok"]["fingerprint"] == public_key_fingerprint(bytes(range(32)))
    assert agent.key_status == "ISSUED"


def test_persist_public_key_rejects_bad_key(tmp_path):
    reg = AgentRegistry()
    with pytest.raises(RegistryError):
        reg.persist_public_key(
            "grok", base64.b64encode(b"short").decode(),
            evidence="x", issued="2026-12-12", channel="test",
            path=tmp_path / "issued_keys.json")


def test_ladder_no_rung_skipping():
    reg = AgentRegistry()
    with pytest.raises(RegistryError):
        reg.set_status("zelator", "LIVE-CONNECTED",
                       actor="muse", evidence="shortcut")


def test_ladder_persistence_round_trip(tmp_path):
    target = tmp_path / "ladder_state.json"
    reg = AgentRegistry()
    reg.set_status("zelator", "BUILT", actor="muse",
                   evidence="BUILT: synthetic test evidence")
    reg.save_ladder_state(path=target)
    data = json.loads(target.read_text())
    assert data["zelator"]["status"] == "BUILT"
    assert any("synthetic" in e for e in data["zelator"]["evidence"])


def test_zelator_issued_pinned_by_default():
    reg = AgentRegistry()
    z = reg.by_slug("zelator")
    assert z.key_status == "ISSUED"
    assert z.public_key is not None
    assert z.public_key_fingerprint == "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528"
    assert z.status == "REGISTERED"
