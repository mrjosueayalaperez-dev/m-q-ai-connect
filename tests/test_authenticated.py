"""Authenticated transport: Ed25519 identity, envelope signatures,
signed delivery receipts, bounded retry and dead-lettering.

TEST keys are generated fresh in tmp directories and registered with
evidence strings that label them TEST. They are not any real agent's
key. Zelator's real key is ISSUED/pinned Dec 17, 2026 (asserted below); the
TEST 'zelator' key stands in for the counterparty purely so the
authenticated receive path can be exercised end-to-end locally.
"""
import os
import subprocess
from pathlib import Path

import pytest

from conftest import PAYLOAD, make_envelope
from mqconnect import (
    DEFAULT_KEYS_DIR,
    Exchange,
    FileRelayTransport,
    KeyStore,
    KeyStoreError,
    SimulatedCounterparty,
    ed25519_sign,
    ed25519_verify,
    fingerprint_bytes,
    parse_packet_markdown,
    parse_signature_block,
    render_packet,
    screen_packet,
    sign_packet,
    verify_packet_signature,
)
from mqconnect.audit import read_records
from mqconnect.registry import AgentRegistry
from mqconnect.relay import FailingTransport

REPO = Path(__file__).resolve().parents[1]

TEST_KEY_EVIDENCE = "TEST KEY — local test fixture only; not a real issued key."
TEST_ZELATOR_EVIDENCE = (
    "TEST KEY — simulated counterparty fixture only; NOT Zelator's real "
    "pinned key."
)


def make_auth_exchange(state_dir, keys_dir, *, register_zelator=True):
    ex = Exchange(state_dir, require_signatures=True, keys_dir=keys_dir)
    store = KeyStore(keys_dir)
    ex.registry.register_public_key(
        "muse", store.public_key_b64("muse"), evidence=TEST_KEY_EVIDENCE
    )
    if register_zelator:
        ex.registry.register_public_key(
            "zelator", store.public_key_b64("zelator"),
            evidence=TEST_ZELATOR_EVIDENCE,
        )
    return ex


@pytest.fixture()
def test_keys(tmp_path):
    store = KeyStore(tmp_path / "test-keys")
    store.generate("muse")
    store.generate("zelator")
    return store


@pytest.fixture()
def auth_exchange(tmp_path, test_keys):
    return make_auth_exchange(tmp_path / "auth-state", tmp_path / "test-keys")


class FlakyTransport:
    """Fails its first delivery, then delegates — a transient failure."""

    name = "flaky-test-transport"

    def __init__(self, inner):
        self.inner = inner
        self.calls = 0

    def deliver(self, envelope, payload_bytes, record):
        self.calls += 1
        if self.calls == 1:
            raise IOError("transient failure: outbox briefly unavailable")
        return self.inner.deliver(envelope, payload_bytes, record)


# ---------------- the cryptography itself ----------------------------

def test_ed25519_rfc8032_test_vector():
    # RFC 8032 §7.1, TEST 1 (empty message) — an external vector, not
    # a self-consistency check.
    public = bytes.fromhex(
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    )
    signature = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e0652249015"
        "55fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    assert ed25519_verify(public, b"", signature)
    assert not ed25519_verify(public, b"different message", signature)


def test_ed25519_sign_verify_round_trip_and_determinism(test_keys):
    seed = test_keys.load_seed("muse")
    public = test_keys.public_key("muse")
    sig1 = ed25519_sign(seed, b"hello connect")
    sig2 = ed25519_sign(seed, b"hello connect")
    assert sig1 == sig2  # Ed25519 is deterministic
    assert ed25519_verify(public, b"hello connect", sig1)
    assert not ed25519_verify(public, b"hello connect!", sig1)
    tampered = bytearray(sig1)
    tampered[10] ^= 0x01
    assert not ed25519_verify(public, b"hello connect", bytes(tampered))


def test_keystore_refuses_overwrite_and_sets_0600(tmp_path):
    store = KeyStore(tmp_path / "keys")
    store.generate("muse")
    path = tmp_path / "keys" / "muse.ed25519.seed"
    assert (path.stat().st_mode & 0o777) == 0o600
    with pytest.raises(KeyStoreError):
        store.generate("muse")


# ---------------- registry key states ---------------------------------

def test_registry_key_states_are_honest():
    registry = AgentRegistry()
    claude_agent = registry.by_slug("muse")
    assert claude_agent.key_status == "ISSUED"
    assert claude_agent.public_key_fingerprint is not None
    zelator = registry.by_slug("zelator")
    assert zelator.key_status == "ISSUED"  # pinned Dec 17, 2026
    assert zelator.public_key is not None
    assert zelator.public_key_fingerprint == "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528"
    for agent in registry.agents.values():
        if agent.slug not in ("muse", "moose", "zelator"):
            assert agent.key_status == "UNISSUED"


def test_private_key_material_is_never_tracked():
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files"],
        capture_output=True, text=True, check=True,
    ).stdout
    tracked = out.splitlines()
    assert not any(p.endswith(".seed") or "/.keys/" in p for p in tracked)
    assert ".keys/" in (REPO / ".gitignore").read_text()
    # The default key store lives outside the repository tree.
    assert not str(DEFAULT_KEYS_DIR).startswith(str(REPO))


# ---------------- signed exchange, end to end --------------------------

def test_signed_round_trip_validates_end_to_end(auth_exchange):
    env = make_envelope()
    rec = auth_exchange.create_message(env, payload_bytes=PAYLOAD)
    assert rec["signature"] is not None
    assert rec["authenticated"] is True
    sim = SimulatedCounterparty(auth_exchange, key_store=auth_exchange.key_store)
    verdict = sim.respond(env["message_id"])
    assert verdict["status"] == "VALIDATED"
    assert verdict["authenticated"] is True
    assert verdict["signature"] is not None
    health = auth_exchange.health()
    assert health["signatures_required"] is True
    assert health["authenticated_messages"] >= 2
    assert health["audit_chain_ok"]


def test_relay_packet_carries_verifiable_signature(auth_exchange):
    env = make_envelope()
    rec = auth_exchange.create_message(env, payload_bytes=PAYLOAD)
    text = render_packet(env, PAYLOAD, signature=rec["signature"])
    env2, payload2 = parse_packet_markdown(text)
    assert env2 == env
    assert payload2 == PAYLOAD
    block = parse_signature_block(text)
    assert block == rec["signature"]
    muse = auth_exchange.registry.by_slug("muse")
    assert verify_packet_signature(block, env2, payload2, muse.public_key) == []


def test_forged_signature_rejected(auth_exchange, tmp_path):
    attacker = KeyStore(tmp_path / "attacker-keys")
    attacker.generate("muse")
    env = make_envelope()
    forged = attacker.sign(
        "muse", signer="Muse", envelope=env, payload_bytes=PAYLOAD
    )
    out = auth_exchange.receive(env, payload_bytes=PAYLOAD, signature=forged)
    assert out["status"] == "REJECTED"
    assert any(r.startswith("authentication:") for r in out["reasons"])


def test_wrong_agent_signature_rejected(auth_exchange, test_keys):
    env = make_envelope()  # authored by Muse
    wrong = sign_packet(
        test_keys.load_seed("zelator"), signer="Zelator",
        agent_slug="zelator", envelope=env, payload_bytes=PAYLOAD,
    )
    out = auth_exchange.receive(env, payload_bytes=PAYLOAD, signature=wrong)
    assert out["status"] == "REJECTED"
    assert any("does not match envelope author" in r for r in out["reasons"])


def test_unsigned_packet_rejected_when_signature_required(auth_exchange):
    env = make_envelope()
    out = auth_exchange.receive(env, payload_bytes=PAYLOAD)
    assert out["status"] == "REJECTED"
    assert any("signature required" in r for r in out["reasons"])


def test_sender_with_unpinned_test_key_cannot_be_authenticated(tmp_path, test_keys):
    # Zelator's real key is pinned; a fresh TEST key for the same slug
    # does not match the pinned fingerprint and must be rejected.
    ex = make_auth_exchange(
        tmp_path / "state", tmp_path / "test-keys", register_zelator=False
    )
    env = make_envelope(
        author="Zelator", addressee="Muse", task_type="EVIDENCE",
        subject="Zelator evidence packet (authentication attempt)",
    )
    sig = sign_packet(
        test_keys.load_seed("zelator"), signer="Zelator",
        agent_slug="zelator", envelope=env, payload_bytes=PAYLOAD,
    )
    out = ex.receive(env, payload_bytes=PAYLOAD, signature=sig)
    assert out["status"] == "REJECTED"
    assert any("authentication:" in r for r in out["reasons"])


def test_replayed_signed_packet_rejected_as_duplicate(auth_exchange):
    env = make_envelope()
    rec = auth_exchange.create_message(env, payload_bytes=PAYLOAD)
    out = auth_exchange.receive(
        env, payload_bytes=PAYLOAD, signature=rec["signature"]
    )
    assert out["status"] == "REJECTED"
    assert any("duplicate" in r for r in out["reasons"])


def test_signed_but_out_of_scope_rejected_as_unauthorized(tmp_path, test_keys):
    sender, receiver = _two_sides(tmp_path, test_keys)
    env = make_envelope()
    rec = sender.create_message(env, payload_bytes=PAYLOAD)
    out = receiver.receive(
        env, payload_bytes=PAYLOAD, signature=rec["signature"],
        project_scope="MNQ Scalp Stacks",
    )
    assert out["status"] == "REJECTED"
    assert any(r.startswith("unauthorized:") for r in out["reasons"])
    assert not any(r.startswith("authentication:") for r in out["reasons"])


# ---------------- delivery receipts ------------------------------------

def _two_sides(tmp_path, test_keys):
    sender = make_auth_exchange(tmp_path / "sender", tmp_path / "test-keys")
    receiver = make_auth_exchange(tmp_path / "receiver", tmp_path / "test-keys")
    return sender, receiver


def test_receipt_issued_verified_and_accepted_back(tmp_path, test_keys):
    sender, receiver = _two_sides(tmp_path, test_keys)
    env = make_envelope()
    rec = sender.create_message(env, payload_bytes=PAYLOAD)
    outbox = FileRelayTransport(tmp_path / "outbox")
    sender.send(env["message_id"], outbox)
    packet_file = tmp_path / "outbox" / f"{env['message_id']}.packet.md"
    env_in, payload_in = parse_packet_markdown(packet_file.read_text())
    sig_in = parse_signature_block(packet_file.read_text())
    got = receiver.receive(env_in, payload_bytes=payload_in, signature=sig_in)
    assert got["status"] == "VALIDATED"
    assert got["authenticated"] is True

    receipt = receiver.issue_receipt(env["message_id"])
    assert receipt["signature"] is not None
    assert receipt["in_reply_to"] == env["message_id"]
    ok, reasons = receiver.verify_receipt(receipt["message_id"])
    assert ok, reasons

    back = sender.receive(
        receipt["envelope"],
        payload_bytes=receiver.payload_bytes(receipt["message_id"]),
        in_reply_to=env["message_id"],
        signature=receipt["signature"],
    )
    assert back["status"] == "VALIDATED"
    ok, reasons = sender.verify_receipt(receipt["message_id"])
    assert ok, reasons
    original = sender.get(env["message_id"])
    assert any(h["event"] == "RECEIPT_ISSUED" for h in
               receiver.get(env["message_id"])["history"])


def test_tampered_receipt_rejected(tmp_path, test_keys):
    sender, receiver = _two_sides(tmp_path, test_keys)
    env = make_envelope()
    sender.create_message(env, payload_bytes=PAYLOAD)
    receiver.receive(
        env, payload_bytes=PAYLOAD,
        signature=sender.get(env["message_id"])["signature"],
    )
    receipt = receiver.issue_receipt(env["message_id"])
    bad = dict(receipt["signature"])
    sig_chars = list(bad["signature"])
    sig_chars[20] = "A" if sig_chars[20] != "A" else "B"
    bad["signature"] = "".join(sig_chars)
    out = sender.receive(
        receipt["envelope"],
        payload_bytes=receiver.payload_bytes(receipt["message_id"]),
        in_reply_to=env["message_id"],
        signature=bad,
    )
    assert out["status"] == "REJECTED"
    assert any(r.startswith("authentication:") for r in out["reasons"])


def test_receipt_and_announcement_pass_section6_screen(tmp_path, test_keys):
    sender, receiver = _two_sides(tmp_path, test_keys)
    env = make_envelope()
    sender.create_message(env, payload_bytes=PAYLOAD)
    receiver.receive(
        env, payload_bytes=PAYLOAD,
        signature=sender.get(env["message_id"])["signature"],
    )
    receipt = receiver.issue_receipt(env["message_id"])
    payload = receiver.payload_bytes(receipt["message_id"])
    assert screen_packet(receipt["envelope"], payload) == []

    # Vendored Dec 13, 2026 (Zelator CONDITIONAL PASS): the packet
    # travels with the repo so acceptance never depends on the archive.
    announcement = (
        Path(__file__).resolve().parents[1] / "reference"
        / "MQ-AI-CONNECT-CLAUDE-PUBLIC-KEY-ANNOUNCEMENT-2026-12-02.md"
    )
    assert announcement.exists(), "vendored announcement packet missing"
    env_a, payload_a = parse_packet_markdown(announcement.read_text())
    assert screen_packet(env_a, payload_a) == []
    registry = AgentRegistry()
    sig_a = parse_signature_block(announcement.read_text())
    assert verify_packet_signature(
        sig_a, env_a, payload_a, registry.by_slug("muse").public_key
    ) == []


# ---------------- failure recovery --------------------------------------

def test_retry_succeeds_after_transient_failure(exchange, tmp_path):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    flaky = FlakyTransport(FileRelayTransport(tmp_path / "outbox"))
    rec = exchange.send(env["message_id"], flaky)
    assert rec["status"] == "FAILED"
    assert rec["attempts"] == 1
    rec = exchange.retry(env["message_id"], flaky)
    assert rec["status"] == "SENT"
    assert rec["attempts"] == 2


def test_dead_letter_after_bounded_retries(tmp_path):
    ex = Exchange(tmp_path / "state", max_attempts=2)
    env = make_envelope()
    ex.create_message(env, payload_bytes=PAYLOAD)
    rec = ex.send(env["message_id"], FailingTransport())
    assert rec["status"] == "FAILED"
    rec = ex.retry(env["message_id"], FailingTransport())
    assert rec["status"] == "DEAD-LETTER"
    assert rec["attempts"] == 2
    with pytest.raises(ValueError):
        ex.retry(env["message_id"], FailingTransport())
    assert ex.health()["message_counts"].get("DEAD-LETTER") == 1
    events = [r["event"] for r in read_records(ex.audit.path)]
    assert "MESSAGE_DEAD_LETTER" in events
    assert ex.health()["audit_chain_ok"]


# ---------------- Muse's real key, end to end --------------------------

def test_real_claude_key_signs_and_validates(tmp_path):
    store = KeyStore(DEFAULT_KEYS_DIR)
    if not store.has("muse"):
        # No seed in this environment (e.g. independent reviewer):
        # verify Muse's real identity from the vendored signed
        # announcement instead — a real cryptographic check, no skip.
        announcement = (
            Path(__file__).resolve().parents[1] / "reference"
            / "MQ-AI-CONNECT-CLAUDE-PUBLIC-KEY-ANNOUNCEMENT-2026-12-02.md"
        )
        text = announcement.read_text()
        env_a, payload_a = parse_packet_markdown(text)
        registry = AgentRegistry()
        assert verify_packet_signature(
            parse_signature_block(text), env_a, payload_a,
            registry.by_slug("muse").public_key) == []
        return
    payload = (
        b"# Authenticated transport self-check\n\n"
        b"Signed with Muse's real issued key; received by a second "
        b"exchange instance and verified against the registry.\n"
    )
    env = make_envelope(
        addressee="Founder", task_type="STATUS",
        subject="Authenticated transport self-check (real key)",
        payload_bytes=payload, payload_ref="auth-self-check.md",
    )
    sender = Exchange(tmp_path / "s", require_signatures=True,
                      keys_dir=DEFAULT_KEYS_DIR)
    rec = sender.create_message(env, payload_bytes=payload)
    assert rec["authenticated"] is True
    assert fingerprint_bytes(payload) == env["payload_sha256"]
    receiver = Exchange(tmp_path / "r", require_signatures=True,
                        keys_dir=DEFAULT_KEYS_DIR)
    out = receiver.receive(env, payload_bytes=payload, signature=rec["signature"])
    assert out["status"] == "VALIDATED"
    assert out["authenticated"] is True
