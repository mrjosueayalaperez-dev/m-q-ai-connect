"""Live two-way communication test (test #2) preparation.

The packet is built by the exchange machinery, recorded as CREATED
(prepared, not sent), screens clean under §6, round-trips through the
relay file format, and its return path — a Zelator VERDICT referencing
the originating message — is ingestible by the receive machinery.
The SIMULATED counterparty is not used anywhere in this file.
"""
import pytest
from conftest import future_review_by

from mqconnect import (
    DuplicateError,
    Exchange,
    build_test2_envelope,
    build_verdict,
    fingerprint_bytes,
    parse_packet_markdown,
    prepare_two_way_test,
    render_test2_packet,
    screen_packet,
    validate_envelope,
)
from mqconnect.twoway import (
    BUILD_COMMIT,
    BUILD_EVIDENCE_AS_ISSUED_SHA256,
    REV5_FINGERPRINTS,
    TEST1_MESSAGE_ID,
)


def test_envelope_validates_at_both_layers():
    envelope, payload = build_test2_envelope()
    result = validate_envelope(envelope)
    assert result.ok, result.all_errors
    assert envelope["author"] == "Muse" and envelope["addressee"] == "Zelator"
    assert envelope["task_type"] == "REVIEW-REQUEST"
    assert envelope["claim_scope"] == "packet"
    assert "verdict" not in envelope  # verdict hygiene
    assert fingerprint_bytes(payload) == envelope["payload_sha256"]


def test_section6_screen_is_clean():
    envelope, payload = build_test2_envelope()
    assert screen_packet(envelope, payload) == []


def test_payload_is_an_honest_request():
    envelope, payload = build_test2_envelope()
    text = payload.decode("utf-8")
    mid = envelope["message_id"]
    # The payload names its own originating message — the reference the
    # return must carry — and the test it follows.
    assert mid in text
    assert TEST1_MESSAGE_ID in text
    # PREPARED / NOT SENT honesty, and criterion 10 framed as a request.
    assert "PREPARED, NOT SENT" in text
    assert "INPUT to acceptance criterion 10" in text
    assert "A request is not a result" in text
    # The exact fingerprints Zelator is asked to recompute.
    for fp in REV5_FINGERPRINTS.values():
        assert fp in text
    assert BUILD_EVIDENCE_AS_ISSUED_SHA256 in text
    assert BUILD_COMMIT in text
    # The as-issued caution: the working copy's hash will differ.
    assert "as-issued" in text.lower() and "will NOT match" in text
    # Return instructions the receive machinery enforces.
    assert "In reply to" in text and "VERDICT" in text
    assert "RECEIVED and VALIDATED" in text


def test_prepare_records_created_not_sent(exchange):
    record = prepare_two_way_test(exchange)
    assert record["status"] == "CREATED"
    assert record["attempts"] == 0
    assert record["simulated"] is False
    assert [h["event"] for h in record["history"]] == ["CREATED"]
    stored = exchange.payload_bytes(record["message_id"])
    assert stored is not None
    assert fingerprint_bytes(stored) == record["envelope"]["payload_sha256"]
    health = exchange.health()
    assert health["audit_chain_ok"]
    assert health["live_connected_agents"] == 0


def test_prepare_twice_is_a_duplicate(exchange):
    prepare_two_way_test(exchange)
    with pytest.raises(DuplicateError):
        # A second preparation builds a NEW message id, so simulate the
        # real duplicate hazard: re-creating the same envelope.
        record = exchange.list_messages()[0]
        exchange.create_message(record["envelope"])


def test_packet_file_round_trips(exchange):
    record = prepare_two_way_test(exchange)
    text = render_test2_packet(exchange, record["message_id"])
    assert "SIMULATED" not in text
    parsed_env, parsed_payload = parse_packet_markdown(text)
    assert parsed_env == record["envelope"]
    assert parsed_payload == exchange.payload_bytes(record["message_id"])
    assert fingerprint_bytes(parsed_payload) == parsed_env["payload_sha256"]


def _zelator_verdict(original_envelope, verdict="CONDITIONAL PASS"):
    payload = (
        "# Verification report (test fixture)\n\n"
        f"In reply to: {original_envelope['message_id']}\n\n"
        "Fingerprints recomputed; findings recorded per claim.\n"
    ).encode("utf-8")
    return build_verdict(
        reviewer="Zelator",
        original_envelope=original_envelope,
        verdict=verdict,
        subject="Verdict — two-way communication test #2 build-evidence verification",
        payload_bytes=payload,
        payload_ref="zelator-test2-verification-report.md",
        evidence_class="independently-reproduced",
        review_by=future_review_by(),
        alternate_route="Re-issued under a new message_id from the founder archive.",
    ), payload


def test_zelator_verdict_return_is_received_and_validated(exchange):
    record = prepare_two_way_test(exchange)
    mid = record["message_id"]
    verdict_env, verdict_payload = _zelator_verdict(record["envelope"])
    received = exchange.receive(
        verdict_env, payload_bytes=verdict_payload, in_reply_to=mid
    )
    assert received["status"] == "VALIDATED"
    assert received["in_reply_to"] == mid
    original = exchange.get(mid)
    assert any(h["event"] == "RESPONSE_VALIDATED" for h in original["history"])
    assert exchange.health()["audit_chain_ok"]


def test_verdict_without_origin_reference_is_rejected(exchange):
    record = prepare_two_way_test(exchange)
    verdict_env, verdict_payload = _zelator_verdict(record["envelope"])
    result = exchange.receive(verdict_env, payload_bytes=verdict_payload)
    assert result["status"] == "REJECTED"
    assert any("in_reply_to" in r for r in result["reasons"])
