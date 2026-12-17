"""Founder-relay files: render/parse round trip, and the real
communication-test #1 packet file parses with a matching fingerprint."""
from pathlib import Path

from conftest import PAYLOAD, make_envelope
from mqconnect import fingerprint_bytes, parse_packet_markdown, render_packet

# Vendored Dec 12, 2026: the original Test #1 packet (SHA-256
# ea75cfc0926e29bb6f3931b9c41333e0ec441f57c15256e35d28dd7e897c1b0e)
# lives in the repo so the suite passes on any machine. At commit
# 8d786bb this path pointed outside the repo, which blocked the
# independent rerun's 39th test.
TEST1_PACKET = (
    Path(__file__).parent
    / "fixtures"
    / "MQ-AI-CONNECT-COMMUNICATION-TEST-PACKET-2026-12-02.md"
)


def test_render_parse_round_trip():
    env = make_envelope()
    text = render_packet(env, PAYLOAD)
    parsed_env, parsed_payload = parse_packet_markdown(text)
    assert parsed_env == env
    assert parsed_payload == PAYLOAD
    assert fingerprint_bytes(parsed_payload) == env["payload_sha256"]


def test_simulated_packets_are_labeled():
    env = make_envelope()
    text = render_packet(env, PAYLOAD, simulated=True)
    assert "SIMULATED PACKET" in text


def test_real_test1_packet_parses_and_fingerprint_matches():
    """The actual outbound packet of communication test #1 (Dec 2,
    2026) must parse with this machinery, and the extracted payload
    must hash to the envelope's fingerprint — the same arrival check
    Zelator will perform."""
    text = TEST1_PACKET.read_text(encoding="utf-8")
    env, payload = parse_packet_markdown(text)
    assert env["message_id"] == "MUSE-2026-12-02-a71f36b9-54b0-48a1-a6ac-5b956e0750e2"
    assert env["author"] == "Muse" and env["addressee"] == "Zelator"
    assert fingerprint_bytes(payload) == "97d3adc120338a1404749646135a0c1c9b83d8c74707771c84ffa8e9efc3abd4"
