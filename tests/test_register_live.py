"""register_live: LIVE_CONNECTED only with AUTHENTICATED evidence
(hardened Dec 13 + Dec 14, 2026 per Zelator CONDITIONAL PASSes:
detached founder + reviewer signatures verified against pinned trust
anchors, reload revalidation). Synthetic test identities only; no
real agent registered live; Zelator ceiling LOCALLY_REGISTERED, cannot self-review."""
import hashlib
import json
import os

import pytest

from mqconnect.connect_registry import (
    LIVE_CONNECTED, LOCALLY_REGISTERED, SPECIFIED, ConnectRegistry,
    ConnectRegistryError, founder_authorization_signing_bytes,
    pop_signing_bytes, verdict_signing_bytes,
)
from mqconnect.identity import (
    b64e, ed25519_public_key, ed25519_sign, public_key_fingerprint,
)

SEED = bytes(range(32))  # synthetic test key only
PUBLIC = ed25519_public_key(SEED)
FP = public_key_fingerprint(PUBLIC)
CHALLENGE = "test-challenge-0123456789abcdef"
FOUNDER_SEED = bytes(range(32, 64))  # synthetic founder key only
REVIEWER_SEED = bytes(range(64, 96))  # synthetic reviewer key only
REVIEWER = "test-reviewer"
TRUSTED = {
    "founder_public_key": b64e(ed25519_public_key(FOUNDER_SEED)),
    "reviewer_public_keys": {
        REVIEWER: b64e(ed25519_public_key(REVIEWER_SEED))},
}


def _artifact(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text)
    return {"ref": name, "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _evidence(tmp_path, agent="test-agent"):
    verdict = _artifact(tmp_path, "verdict.md", "independent verdict")
    verdict.update(
        verdict="PASS", reviewer=REVIEWER,
        signature=b64e(ed25519_sign(REVIEWER_SEED, verdict_signing_bytes(
            agent, FP, "PASS", REVIEWER, verdict["sha256"]))))
    founder = _artifact(
        tmp_path, "founder.md", f"founder authorizes {agent} live")
    founder["signature"] = b64e(ed25519_sign(
        FOUNDER_SEED, founder_authorization_signing_bytes(
            agent, FP, founder["sha256"])))
    return dict(
        public_key_b64=b64e(PUBLIC),
        verdict=verdict,
        proof_of_possession={
            "challenge": CHALLENGE,
            "signature": b64e(ed25519_sign(
                SEED, pop_signing_bytes(agent, FP, CHALLENGE))),
        },
        founder_authorization=founder,
    )


@pytest.fixture()
def registry(tmp_path):
    reg = ConnectRegistry.seeded(tmp_path / "connect_registry.json",
                                 trusted_keys=TRUSTED)
    reg.register_local("test-agent", "Test Role",
                       public_key_fingerprint=FP,
                       evidence="synthetic test key channel")
    return reg


def test_register_live_happy_path_and_reload(registry, tmp_path):
    rec = registry.register_live("test-agent", **_evidence(tmp_path))
    assert rec["connection_status"] == LIVE_CONNECTED
    assert rec["live_evidence"]["proof_of_possession"]["verified"] is True
    reloaded = ConnectRegistry(registry.path, trusted_keys=TRUSTED)
    assert reloaded.get("test-agent")["connection_status"] == LIVE_CONNECTED


def test_register_live_refuses_specified(registry, tmp_path):
    registry.add_specified("specified-agent", "Specified Role",
                           source="fixture")
    with pytest.raises(ConnectRegistryError):
        registry.register_live("specified-agent",
                               **_evidence(tmp_path, "specified-agent"))


def test_register_live_refuses_unknown(registry, tmp_path):
    with pytest.raises(ConnectRegistryError):
        registry.register_live("nobody", **_evidence(tmp_path, "nobody"))


def test_bare_string_evidence_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["verdict"] = "test verdict ref"
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)
    assert registry.get("test-agent")["connection_status"] == LOCALLY_REGISTERED


def test_forged_pop_signature_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    other = ed25519_sign(os.urandom(32),
                         pop_signing_bytes("test-agent", FP, CHALLENGE))
    ev["proof_of_possession"]["signature"] = b64e(other)
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_wrong_public_key_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["public_key_b64"] = b64e(ed25519_public_key(os.urandom(32)))
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_conditional_pass_verdict_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["verdict"]["verdict"] = "CONDITIONAL PASS"
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_tampered_verdict_artifact_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    (tmp_path / "verdict.md").write_text("forged after hashing")
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_missing_founder_artifact_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    os.remove(tmp_path / "founder.md")
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_founder_artifact_must_name_agent(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["founder_authorization"] = _artifact(
        tmp_path, "founder2.md", "founder authorizes someone-else")
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **ev)


def test_register_live_refuses_twice(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    with pytest.raises(ConnectRegistryError):
        registry.register_live("test-agent", **_evidence(tmp_path))


def test_set_connection_status_still_refuses_live(registry):
    with pytest.raises(ConnectRegistryError):
        registry.set_connection_status(
            "test-agent", LIVE_CONNECTED, evidence="shortcut attempt")


def test_bare_live_claim_in_file_fails_closed(registry):
    payload = json.loads(registry.path.read_text())
    for rec in payload["records"]:
        if rec["agent_id"] == "test-agent":
            rec["connection_status"] = LIVE_CONNECTED
    registry.path.write_text(json.dumps(payload))
    with pytest.raises(ConnectRegistryError):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_tampered_live_evidence_fails_closed(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    payload = json.loads(registry.path.read_text())
    for rec in payload["records"]:
        if rec["agent_id"] == "test-agent":
            rec["live_evidence"]["public_key_fingerprint"] = "b" * 64
    registry.path.write_text(json.dumps(payload))
    with pytest.raises(ConnectRegistryError):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_rollback_live_preserves_history(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    rec = registry.rollback_live("test-agent", evidence="test rollback")
    assert rec["connection_status"] == SPECIFIED
    assert rec["live_evidence"]["rolled_back"] == "test rollback"
    reloaded = ConnectRegistry(registry.path, trusted_keys=TRUSTED)
    assert reloaded.get("test-agent")["connection_status"] == SPECIFIED


def test_rollback_refuses_when_not_live(registry):
    with pytest.raises(ConnectRegistryError):
        registry.rollback_live("test-agent", evidence="nothing to roll back")


def test_zelator_ceiling_locally_registered_not_live(registry):
    z = registry.get("zelator")
    assert z["connection_status"] == LOCALLY_REGISTERED
    assert z["key_status"] == "ISSUED"
    assert z["public_key_fingerprint"] == "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528"


def test_zelator_cannot_self_review_register_live(tmp_path):
    # Synthetic zelator identity + synthetic trusted anchors: even with
    # otherwise-valid evidence, reviewer == agent is refused.
    reg = ConnectRegistry(tmp_path / "reg.json", trusted_keys={
        "founder_public_key": TRUSTED["founder_public_key"],
        "reviewer_public_keys": {
            "zelator": b64e(ed25519_public_key(REVIEWER_SEED))}})
    reg.register_local("zelator", "Strategy & Independent Review",
                       public_key_fingerprint=FP,
                       evidence="synthetic test key channel")
    ev = _evidence(tmp_path, "zelator")
    ev["verdict"]["reviewer"] = "zelator"
    ev["verdict"]["signature"] = b64e(ed25519_sign(
        REVIEWER_SEED, verdict_signing_bytes(
            "zelator", FP, "PASS", "zelator", ev["verdict"]["sha256"])))
    with pytest.raises(ConnectRegistryError, match="independent"):
        reg.register_live("zelator", **ev)
    assert reg.get("zelator")["connection_status"] == LOCALLY_REGISTERED


# -- Dec 14, 2026: authenticated founder + reviewer, reload revalidation --

def test_unsigned_founder_authorization_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    del ev["founder_authorization"]["signature"]
    with pytest.raises(ConnectRegistryError, match="unsigned"):
        registry.register_live("test-agent", **ev)
    assert registry.get("test-agent")["connection_status"] == LOCALLY_REGISTERED


def test_unsigned_verdict_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    del ev["verdict"]["signature"]
    with pytest.raises(ConnectRegistryError, match="unsigned"):
        registry.register_live("test-agent", **ev)


def test_forged_founder_signature_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["founder_authorization"]["signature"] = b64e(ed25519_sign(
        os.urandom(32), founder_authorization_signing_bytes(
            "test-agent", FP, ev["founder_authorization"]["sha256"])))
    with pytest.raises(ConnectRegistryError, match="does not verify"):
        registry.register_live("test-agent", **ev)


def test_forged_reviewer_signature_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["verdict"]["signature"] = b64e(ed25519_sign(
        os.urandom(32), verdict_signing_bytes(
            "test-agent", FP, "PASS", REVIEWER, ev["verdict"]["sha256"])))
    with pytest.raises(ConnectRegistryError, match="does not verify"):
        registry.register_live("test-agent", **ev)


def test_founder_signature_bound_to_agent(registry, tmp_path):
    # A genuine founder signature authorizing a DIFFERENT agent must
    # not register this one, even with a matching artifact hash.
    ev = _evidence(tmp_path)
    ev["founder_authorization"]["signature"] = b64e(ed25519_sign(
        FOUNDER_SEED, founder_authorization_signing_bytes(
            "someone-else", FP, ev["founder_authorization"]["sha256"])))
    with pytest.raises(ConnectRegistryError, match="does not verify"):
        registry.register_live("test-agent", **ev)


def test_verdict_signature_bound_to_verdict_value(registry, tmp_path):
    # Reviewer signed CONDITIONAL PASS; presenting it as PASS fails.
    ev = _evidence(tmp_path)
    ev["verdict"]["signature"] = b64e(ed25519_sign(
        REVIEWER_SEED, verdict_signing_bytes(
            "test-agent", FP, "CONDITIONAL PASS", REVIEWER,
            ev["verdict"]["sha256"])))
    with pytest.raises(ConnectRegistryError, match="does not verify"):
        registry.register_live("test-agent", **ev)


def test_untrusted_reviewer_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["verdict"]["reviewer"] = "unpinned-reviewer"
    with pytest.raises(ConnectRegistryError, match="no trusted"):
        registry.register_live("test-agent", **ev)


def test_self_review_refused(registry, tmp_path):
    ev = _evidence(tmp_path)
    ev["verdict"]["reviewer"] = "test-agent"
    with pytest.raises(ConnectRegistryError, match="independent"):
        registry.register_live("test-agent", **ev)


def test_synthetic_evidence_fails_against_pinned_anchors(tmp_path):
    # Default anchors are the real pinned founder/Zelator keys
    # (Dec 17, 2026): synthetic test signatures / reviewer do not
    # verify against them, so registration fails closed.
    reg = ConnectRegistry.seeded(tmp_path / "connect_registry.json")
    reg.register_local("test-agent", "Test Role",
                       public_key_fingerprint=FP,
                       evidence="synthetic test key channel")
    with pytest.raises(ConnectRegistryError):
        reg.register_live("test-agent", **_evidence(tmp_path))
    assert reg.get("test-agent")["connection_status"] == LOCALLY_REGISTERED


def test_reload_rehashes_artifacts(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    (tmp_path / "founder.md").write_text("tampered after registration")
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_reload_missing_artifact_fails_closed(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    os.remove(tmp_path / "verdict.md")
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_reload_reverifies_pop_signature(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    payload = json.loads(registry.path.read_text())
    for rec in payload["records"]:
        if rec["agent_id"] == "test-agent":
            rec["live_evidence"]["proof_of_possession"]["signature"] = \
                b64e(ed25519_sign(os.urandom(32), pop_signing_bytes(
                    "test-agent", FP, CHALLENGE)))
    registry.path.write_text(json.dumps(payload))
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_reload_reverifies_founder_signature(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    payload = json.loads(registry.path.read_text())
    for rec in payload["records"]:
        if rec["agent_id"] == "test-agent":
            rec["live_evidence"]["founder_authorization"]["signature"] = \
                b64e(ed25519_sign(os.urandom(32),
                                  founder_authorization_signing_bytes(
                                      "test-agent", FP,
                                      rec["live_evidence"]
                                      ["founder_authorization"]["sha256"])))
    registry.path.write_text(json.dumps(payload))
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path, trusted_keys=TRUSTED)


def test_reload_without_trust_anchors_fails_closed(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path)  # default = pinned real anchors


def test_reload_with_wrong_anchor_fails_closed(registry, tmp_path):
    registry.register_live("test-agent", **_evidence(tmp_path))
    wrong = {"founder_public_key": b64e(ed25519_public_key(os.urandom(32))),
             "reviewer_public_keys": TRUSTED["reviewer_public_keys"]}
    with pytest.raises(ConnectRegistryError, match="revalidation"):
        ConnectRegistry(registry.path, trusted_keys=wrong)
