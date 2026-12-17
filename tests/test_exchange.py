"""Exchange engine: positive round trips, the four rejection classes,
verdict discipline, failure recording and retry."""
from datetime import timedelta

import pytest

from conftest import PAYLOAD, make_envelope
from mqconnect import (
    BoundaryViolation,
    DuplicateError,
    Exchange,
    FileRelayTransport,
    SimulatedCounterparty,
    build_verdict,
    iso_ts,
    now_et,
)
from mqconnect.relay import FailingTransport


def test_create_send_round_trip(exchange, tmp_path):
    env = make_envelope()
    rec = exchange.create_message(env, payload_bytes=PAYLOAD)
    assert rec["status"] == "CREATED"
    outbox = FileRelayTransport(tmp_path / "outbox")
    rec = exchange.send(env["message_id"], outbox)
    assert rec["status"] == "SENT"
    packet_file = tmp_path / "outbox" / f"{env['message_id']}.packet.md"
    assert packet_file.exists()


def test_simulated_round_trip_validates_and_links(exchange):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    sim = SimulatedCounterparty(exchange)
    verdict_rec = sim.respond(env["message_id"])
    assert verdict_rec["status"] == "VALIDATED"
    assert verdict_rec["in_reply_to"] == env["message_id"]
    assert verdict_rec["simulated"] is True
    assert verdict_rec["envelope"]["verdict"] == "PASS"
    original = exchange.get(env["message_id"])
    assert any(h["event"] == "RESPONSE_VALIDATED" for h in original["history"])
    assert exchange.health()["audit_chain_ok"]


def test_duplicate_delivery_rejected(exchange):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    again = exchange.receive(env, payload_bytes=PAYLOAD)
    assert again["status"] == "REJECTED"
    assert any("duplicate" in r for r in again["reasons"])
    assert len(exchange.rejections) == 1


def test_malformed_rejected(exchange):
    bad = {"message_id": "not-a-valid-id", "author": "Muse"}
    out = exchange.receive(bad)
    assert out["status"] == "REJECTED"
    assert any("malformed" in r for r in out["reasons"])
    out2 = exchange.receive("not even a dict")
    assert out2["status"] == "REJECTED"


def test_stale_rejected(exchange):
    env = make_envelope(review_by="2020-01-01T00:00:00-05:00")
    out = exchange.receive(env, payload_bytes=PAYLOAD)
    assert out["status"] == "REJECTED"
    assert any("stale" in r for r in out["reasons"])


def test_unauthorized_scope_rejected(exchange):
    env = make_envelope()
    out = exchange.receive(env, payload_bytes=PAYLOAD, project_scope="MNQ Scalp Stacks")
    assert out["status"] == "REJECTED"
    assert any("unauthorized" in r for r in out["reasons"])


def test_wrong_fingerprint_rejected(exchange):
    env = make_envelope()
    out = exchange.receive(env, payload_bytes=b"tampered payload\n")
    assert out["status"] == "REJECTED"
    assert any("fingerprint mismatch" in r for r in out["reasons"])


def test_verdict_must_reference_origin(exchange):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    verdict_env = build_verdict(
        reviewer="Zelator", original_envelope=env, verdict="PASS",
        subject="Verdict on demo evidence",
        payload_bytes=b"checked\n", payload_ref="verdict.md",
        evidence_class="independently-reproduced",
        review_by=iso_ts(now_et() + timedelta(days=7)),
        alternate_route="Founder relay.",
    )
    out = exchange.receive(verdict_env, payload_bytes=b"checked\n")
    assert out["status"] == "REJECTED"
    assert any("reference the originating message" in r for r in out["reasons"])
    out2 = exchange.receive(
        verdict_env, payload_bytes=b"checked\n",
        in_reply_to="MUSE-2026-12-02-00000000-0000-0000-0000-000000000000",
    )
    assert out2["status"] == "REJECTED"
    assert any("unknown reference" in r for r in out2["reasons"])


def test_self_verdict_rejected(exchange):
    zelator_env = make_envelope(
        author="Zelator", addressee="Muse", task_type="EVIDENCE",
        subject="Zelator evidence packet",
    )
    exchange.create_message(zelator_env, payload_bytes=PAYLOAD)
    verdict_env = build_verdict(
        reviewer="Zelator", original_envelope=zelator_env, verdict="PASS",
        subject="Verdict on own packet",
        payload_bytes=b"self checked\n", payload_ref="verdict.md",
        evidence_class="independently-reproduced",
        review_by=iso_ts(now_et() + timedelta(days=7)),
        alternate_route="Founder relay.",
    )
    out = exchange.receive(
        verdict_env, payload_bytes=b"self checked\n",
        in_reply_to=zelator_env["message_id"],
    )
    assert out["status"] == "REJECTED"
    assert any("own work" in r for r in out["reasons"])


def test_non_reviewer_verdict_rejected(exchange):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    verdict_env = build_verdict(
        reviewer="Moose", original_envelope=env, verdict="PASS",
        subject="Moose verdict attempt",
        payload_bytes=b"checked\n", payload_ref="verdict.md",
        evidence_class="builder-reproduced",
        review_by=iso_ts(now_et() + timedelta(days=7)),
        alternate_route="Founder relay.",
    )
    # Moose's envelope is addressed to Muse (original author) — but the
    # original was authored by Muse, so addressee must be Muse: adjust.
    out = exchange.receive(
        verdict_env, payload_bytes=b"checked\n", in_reply_to=env["message_id"]
    )
    assert out["status"] == "REJECTED"
    assert any("unauthorized verdict" in r for r in out["reasons"])


def test_failed_delivery_recorded_and_retryable(exchange, tmp_path):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    rec = exchange.send(env["message_id"], FailingTransport())
    assert rec["status"] == "FAILED"
    assert rec["attempts"] == 1
    assert any(h["event"] == "DELIVERY_FAILED" for h in rec["history"])
    rec = exchange.retry(env["message_id"], FileRelayTransport(tmp_path / "outbox"))
    assert rec["status"] == "SENT"
    assert rec["attempts"] == 2
    assert exchange.health()["audit_chain_ok"]


def test_create_duplicate_raises(exchange):
    env = make_envelope()
    exchange.create_message(env, payload_bytes=PAYLOAD)
    with pytest.raises(DuplicateError):
        exchange.create_message(env, payload_bytes=PAYLOAD)


def test_create_with_secret_payload_blocked(exchange):
    secret_payload = b"config: mongodb+srv://user:passw0rd@cluster.example.net/db\n"
    env = make_envelope(payload_bytes=secret_payload)
    with pytest.raises(BoundaryViolation):
        exchange.create_message(env, payload_bytes=secret_payload)


def test_receive_with_secret_payload_rejected(exchange):
    secret_payload = b"leaked: sk-abcdefghijklmnopqrstuvwxyz0123456789\n"
    env = make_envelope(payload_bytes=secret_payload)
    out = exchange.receive(env, payload_bytes=secret_payload)
    assert out["status"] == "REJECTED"
    assert any("boundary violation" in r for r in out["reasons"])
