"""C5 Registry component: seeded identities, status honesty, the
no-LIVE_CONNECTED invariant, and persistence.

The seed is the Connect record as it stands: Muse issued Dec 2,
2026; Zelator reviewer key issued/pinned Dec 17, 2026 per founder
ruling. Both seed LOCALLY_REGISTERED (Zelator's ceiling); nothing
here claims a live connection for anyone.
"""
import json

import pytest

from mqconnect import AgentRegistry
from mqconnect.connect_registry import (
    KEY_ISSUED,
    KEY_UNISSUED,
    LIVE_CONNECTED,
    LOCALLY_REGISTERED,
    SPECIFIED,
    ConnectRegistry,
    ConnectRegistryError,
)

# A syntactically valid fingerprint (SHA-256 hex) used only as fixture
# data for a hypothetical third identity — it is not any agent's key.
FIXTURE_FINGERPRINT = "a" * 64


def _seeded(tmp_path):
    return ConnectRegistry.seeded(tmp_path / "registry.json")


def test_seed_holds_exactly_the_two_established_identities(tmp_path):
    reg = _seeded(tmp_path)
    assert {r["agent_id"] for r in reg.all()} == {"muse", "zelator"}


def test_seed_muse_is_locally_registered_with_the_real_issued_key(tmp_path):
    reg = _seeded(tmp_path)
    muse = reg.get("muse")
    assert muse["connection_status"] == LOCALLY_REGISTERED
    assert muse["registered"] is True
    assert muse["key_status"] == KEY_ISSUED
    # The fingerprint is the real one: it matches both the issued-keys
    # record the roster registry loads and a fresh recomputation is
    # enforced inside seeded() itself.
    roster = AgentRegistry()
    assert muse["public_key_fingerprint"] == roster.agents["muse"].public_key_fingerprint
    assert muse["public_key_fingerprint"] == (
        "8126a2cbf63a9b224c7ec68f834d540faf184e5e3fe387769b5c8782c26d57f0"
    )
    assert reg.is_registered("muse")
    assert reg.by_fingerprint(muse["public_key_fingerprint"])["agent_id"] == "muse"


def test_seed_zelator_is_locally_registered_reviewer_ceiling(tmp_path):
    reg = _seeded(tmp_path)
    zelator = reg.get("zelator")
    assert zelator["connection_status"] == LOCALLY_REGISTERED
    assert zelator["key_status"] == KEY_ISSUED
    assert zelator["public_key_fingerprint"] == (
        "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528")
    assert zelator["registered"] is True
    assert reg.is_registered("zelator") is True


def test_nothing_is_live_connected_in_the_seed(tmp_path):
    reg = _seeded(tmp_path)
    assert not any(r["connection_status"] == LIVE_CONNECTED for r in reg.all())


def test_add_specified_and_lookup(tmp_path):
    reg = _seeded(tmp_path)
    rec = reg.add_specified("grok", "Marketing Drafts & Research",
                            source="Team Charter roster, Nov 2026")
    assert rec["connection_status"] == SPECIFIED
    assert rec["registered"] is False
    assert reg.get("grok")["role"] == "Marketing Drafts & Research"
    assert reg.get("nobody") is None
    assert reg.is_registered("nobody") is False
    with pytest.raises(ConnectRegistryError):
        reg.add_specified("grok", "Duplicate", source="again")


def test_register_local_requires_a_real_fingerprint_and_evidence(tmp_path):
    reg = _seeded(tmp_path)
    reg.add_specified("grok", "Marketing Drafts & Research",
                      source="Team Charter roster, Nov 2026")
    with pytest.raises(ConnectRegistryError):
        reg.register_local("grok", "Marketing Drafts & Research",
                           public_key_fingerprint="not-a-fingerprint",
                           evidence="packet arrived via founder relay")
    with pytest.raises(ConnectRegistryError):
        reg.register_local("grok", "Marketing Drafts & Research",
                           public_key_fingerprint=FIXTURE_FINGERPRINT,
                           evidence="")
    rec = reg.register_local("grok", "Marketing Drafts & Research",
                             public_key_fingerprint=FIXTURE_FINGERPRINT,
                             evidence="public key carried in the agent's own "
                                      "packet via the founder relay (fixture)")
    assert rec["connection_status"] == LOCALLY_REGISTERED
    assert rec["key_status"] == KEY_ISSUED
    assert reg.is_registered("grok")
    assert reg.by_fingerprint(FIXTURE_FINGERPRINT)["agent_id"] == "grok"
    with pytest.raises(ConnectRegistryError):
        reg.register_local("grok", "Marketing Drafts & Research",
                           public_key_fingerprint=FIXTURE_FINGERPRINT,
                           evidence="registering twice")


def test_live_connected_cannot_be_recorded(tmp_path):
    reg = _seeded(tmp_path)
    for slug in ("muse", "zelator"):
        with pytest.raises(ConnectRegistryError):
            reg.set_connection_status(slug, LIVE_CONNECTED,
                                      evidence="we feel connected")
    # And the refused attempts changed nothing.
    assert reg.get("muse")["connection_status"] == LOCALLY_REGISTERED
    assert reg.get("zelator")["connection_status"] == LOCALLY_REGISTERED


def test_status_change_requires_key_for_local_registration(tmp_path):
    reg = _seeded(tmp_path)
    # A SPECIFIED identity with no key cannot be LOCALLY_REGISTERED.
    reg.add_specified("grok", "Marketing", source="roster (fixture)")
    with pytest.raises(ConnectRegistryError):
        reg.set_connection_status("grok", LOCALLY_REGISTERED,
                                  evidence="wishful thinking")
    # Downgrading Muse to SPECIFIED is recordable with evidence.
    rec = reg.set_connection_status("muse", SPECIFIED,
                                    evidence="founder order (fixture)")
    assert rec["connection_status"] == SPECIFIED
    assert rec["registered"] is False


def test_persistence_round_trip(tmp_path):
    path = tmp_path / "registry.json"
    reg = ConnectRegistry.seeded(path)
    reg.add_specified("grok", "Marketing Drafts & Research",
                      source="Team Charter roster, Nov 2026")
    reg.register_local("grok", "Marketing Drafts & Research",
                       public_key_fingerprint=FIXTURE_FINGERPRINT,
                       evidence="public key carried via founder relay (fixture)")
    before = {r["agent_id"]: r for r in reg.all()}
    reloaded = ConnectRegistry(path)
    after = {r["agent_id"]: r for r in reloaded.all()}
    assert after == before
    assert reloaded.get("muse")["connection_status"] == LOCALLY_REGISTERED
    assert reloaded.get("zelator")["key_status"] == KEY_ISSUED


def test_load_fails_closed_on_a_live_connected_claim(tmp_path):
    path = tmp_path / "registry.json"
    ConnectRegistry.seeded(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["records"][0]["connection_status"] = LIVE_CONNECTED
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ConnectRegistryError):
        ConnectRegistry(path)


def test_seed_refuses_to_overwrite_an_existing_registry(tmp_path):
    path = tmp_path / "registry.json"
    ConnectRegistry.seeded(path)
    with pytest.raises(ConnectRegistryError):
        ConnectRegistry.seeded(path)
