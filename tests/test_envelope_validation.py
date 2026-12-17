"""C3 envelope validation: real envelopes, named violations,
fail-closed UNVERIFIABLE, C6-shaped audit records."""
import copy
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from mqconnect.connect_audit import ConnectAuditChain
from mqconnect.envelope_validation import (
    ADOPTED_SCHEMA_SHA256,
    INVALID,
    OUT_OF_SCOPE,
    UNVERIFIABLE,
    VALID,
    validate_and_record,
    validate_packet,
)

from conftest import PAYLOAD
from conftest import make_envelope as _make_envelope_real_clock

ET = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 10, 9, 0, tzinfo=ET)


def make_envelope(**over):
    """Envelope pinned to the fixed validation clock: without this the
    suite is a time bomb (real-clock timestamps drift ahead of NOW)."""
    env = _make_envelope_real_clock(**over)
    env.setdefault("timestamp", NOW.isoformat())
    env["timestamp"] = over.get("timestamp", NOW.isoformat())
    if "review_by" not in over:
        env["review_by"] = (NOW + timedelta(days=7)).isoformat()
    if "message_id" not in over:
        parts = env["message_id"].split("-")
        parts[1:4] = ["2026", "12", "10"]
        env["message_id"] = "-".join(parts)
    return env

# The real Dec 2, 2026 test #2 packet envelope, as relayed in
# MQ-AI-CONNECT-TWO-WAY-TEST-PACKET-2026-12-02.md.
REAL_PACKET = {
    "addressee": "Zelator",
    "alternate_route": "If this relay file does not arrive intact, the envelope and the payload fingerprint can be re-sent as plain text in chat; the packet can be re-issued under a new message_id from the founder-owned workspace archive (workspace/your_files/).",
    "author": "Muse",
    "claim_scope": "packet",
    "decision_asked": "Independently verify the build evidence listed in the payload and return exactly ONE VERDICT packet referencing this message; full return instructions are in the payload.",
    "evidence_class": "builder-reproduced",
    "message_id": "MUSE-2026-12-02-67edd15e-c869-41a5-9b39-c8163e5436ca",
    "payload_ref": "MQ-AI-CONNECT-TWO-WAY-TEST-TASK-2026-12-02.md",
    "payload_sha256": "d6f926c90773e00a9d1f3df2cd6d8289d2eedf42c84fc6969f60ebd8174c5be4",
    "review_by": "2026-12-09T12:48:18-05:00",
    "status": "LOCALLY TESTED",
    "subject": "Two-way communication test #2 (charter section 3) — independent verification of the M&Q AI CONNECT build evidence; input to acceptance criterion 10",
    "task_type": "REVIEW-REQUEST",
    "timestamp": "2026-12-02T12:48:18-05:00",
}


def test_valid_envelope_with_payload_passes():
    result = validate_packet(make_envelope(), payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == VALID
    assert result.valid and not result.violations
    assert result.schema_sha256 == ADOPTED_SCHEMA_SHA256


def test_real_packet_without_payload_is_unverifiable_not_valid():
    at_issue = datetime(2026, 12, 2, 13, 0, tzinfo=ET)
    result = validate_packet(copy.deepcopy(REAL_PACKET), now=at_issue)
    assert result.verdict == UNVERIFIABLE
    assert not result.violations
    assert any("payload-fingerprint" in u
               for u in result.unverifiable_checks)


def test_real_packet_is_stale_after_review_by():
    result = validate_packet(copy.deepcopy(REAL_PACKET), now=NOW)
    assert result.verdict == INVALID
    assert result.stale
    assert any("review-by" in v and "stale" in v
               for v in result.violations)


def test_json_text_input_accepted():
    env = make_envelope()
    result = validate_packet(json.dumps(env), payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == VALID


def test_malformed_inputs_fail_closed():
    for bad in ("not json {", "[1, 2]", 42, None):
        result = validate_packet(bad, now=NOW)
        assert result.verdict == INVALID, bad
        assert result.violations


def test_missing_field_named():
    env = make_envelope()
    del env["payload_sha256"]
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any("payload_sha256" in v for v in result.violations)


def test_tampered_payload_fingerprint_caught():
    result = validate_packet(make_envelope(),
                             payload_bytes=b"tampered payload", now=NOW)
    assert result.verdict == INVALID
    assert any("payload-fingerprint" in v and "does not match" in v
               for v in result.violations)


def test_payload_path_recomputed(tmp_path):
    path = tmp_path / "payload.md"
    path.write_bytes(PAYLOAD)
    assert validate_packet(make_envelope(), payload_path=path,
                           now=NOW).verdict == VALID
    missing = validate_packet(make_envelope(),
                              payload_path=tmp_path / "nope.md", now=NOW)
    assert missing.verdict == UNVERIFIABLE


def test_out_of_scope_packet_type():
    env = make_envelope()
    env["task_type"] = "TRADE-ORDER"
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == OUT_OF_SCOPE
    assert any("scope:packet-type" in v for v in result.violations)


def test_message_id_author_mismatch_named():
    env = make_envelope()
    env["message_id"] = env["message_id"].replace("MUSE-", "ZELATOR-")
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any("message-id-author-binding" in v
               for v in result.violations)


def test_future_timestamp_named():
    env = make_envelope(timestamp="2026-12-10T12:00:00-05:00")
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any(v.startswith("timestamp:") for v in result.violations)


def test_review_by_before_timestamp_named():
    env = make_envelope(review_by="2020-01-01T00:00:00-05:00")
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any("review-by" in v for v in result.violations)


def test_named_gate_review_by_passes():
    env = make_envelope(review_by="Before any founder merge decision")
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == VALID


def test_reissue_chain_hygiene():
    original = make_envelope()
    reissue = make_envelope(is_reissue=True,
                            supersedes_message_id=original["message_id"])
    assert validate_packet(reissue, payload_bytes=PAYLOAD,
                           now=NOW).verdict == VALID

    orphan = make_envelope()
    orphan["is_reissue"] = True
    result = validate_packet(orphan, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any("reissue-chain" in v for v in result.violations)

    inconsistent = make_envelope()
    inconsistent["supersedes_message_id"] = original["message_id"]
    result = validate_packet(inconsistent, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    assert any("reissue-chain" in v for v in result.violations)


def test_signature_claim_without_key_invalid():
    env = make_envelope(author="Zelator", addressee="Muse")
    result = validate_packet(
        env, payload_bytes=PAYLOAD, now=NOW,
        signature={"algorithm": "Ed25519", "signature": "AAAA"},
        key_states={"Zelator": "UNISSUED"})
    assert result.verdict == INVALID
    assert any("signature-claim" in v for v in result.violations)


def test_signature_claim_with_key_is_unverifiable_here():
    result = validate_packet(
        make_envelope(), payload_bytes=PAYLOAD, now=NOW,
        signature={"algorithm": "Ed25519", "signature": "AAAA"},
        key_states={"Muse": "ISSUED"})
    assert result.verdict == UNVERIFIABLE
    assert any("signature-claim" in u
               for u in result.unverifiable_checks)


def test_unadopted_schema_fails_closed(tmp_path):
    fake = tmp_path / "schema.json"
    fake.write_text("{}")
    result = validate_packet(make_envelope(), payload_bytes=PAYLOAD,
                             now=NOW, schema_path=fake)
    assert result.verdict == UNVERIFIABLE
    assert any("schema-identity" in u
               for u in result.unverifiable_checks)


def test_audit_record_shape_and_chain_recording(tmp_path):
    chain = ConnectAuditChain(tmp_path / "audit.jsonl")
    result = validate_and_record(make_envelope(), chain=chain,
                                 payload_bytes=PAYLOAD, now=NOW)
    record = result.audit_record()
    assert record["event"] == "ENVELOPE_VALIDATION"
    assert record["valid"] is True and record["verdict"] == VALID
    assert record["message_id"] == result.message_id
    assert record["schema_sha256"] == ADOPTED_SCHEMA_SHA256
    assert record["checks"] and all(
        {"name", "outcome", "detail"} <= set(c) for c in record["checks"])

    stored = chain.records()
    assert len(stored) == 1
    entry = stored[0]
    assert entry["event"] == "ENVELOPE_VALIDATION"
    data = entry["data"]
    assert data["message_id"] == result.message_id
    assert data["author"] == "Muse" and data["addressee"] == "Zelator"
    assert data["valid"] is True and data["errors"] == []
    assert chain.verify()["verdict"] == "CHAIN-INTACT"


def test_every_violation_named_not_just_first():
    env = make_envelope()
    env["task_type"] = "VERDICT"          # verdict field now required
    env["payload_sha256"] = "0" * 64      # fingerprint mismatch
    env["timestamp"] = "2026-12-10T12:00:00-05:00"  # future
    result = validate_packet(env, payload_bytes=PAYLOAD, now=NOW)
    assert result.verdict == INVALID
    names = {v.split(":")[0] for v in result.violations}
    assert {"schema", "payload-fingerprint", "timestamp"} <= names
