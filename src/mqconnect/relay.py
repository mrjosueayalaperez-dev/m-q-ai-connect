"""Founder-relay transport.

The founder is the transport (spec §8): packets travel as single
paste-ready files the founder carries between chats — the pattern
proven by communication test #1. This module renders a packet file
from canonical envelope data and parses one back. The machine-readable
envelope is GENERATED from the same canonical data as the human-
readable file — never hand-maintained separately (spec §2, Zelator Q2).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_JSON_BLOCK = re.compile(r"```json\s*\n(.*?)```", re.DOTALL)
_PAYLOAD_HEADING = "## Payload (full text)"
_SIGNATURE_HEADING = "## Signature (detached)"


def render_packet(envelope: dict, payload_bytes: bytes | None, *, simulated: bool = False,
                  signature: dict | None = None) -> str:
    payload_text = ""
    if payload_bytes is not None:
        payload_text = payload_bytes.decode("utf-8", errors="replace")
        payload_text = payload_text.rstrip("\n") + "\n"
    lines = [
        "# M&Q AI CONNECT — Packet (founder relay)",
        "",
    ]
    if simulated:
        lines += [
            "> **SIMULATED PACKET.** This packet was produced by the local",
            "> simulated counterparty for mechanics testing. It is NOT from",
            "> the named author and proves nothing about any live system.",
            "",
        ]
    lines += [
        f"**Founder: please relay this entire file to {envelope['addressee']}, exactly as it stands.**",
        "",
        "---",
        "",
        "## Envelope (canonical packet data — Rev5 spec §2)",
        "",
        "```json",
        json.dumps(envelope, indent=2, sort_keys=True),
        "```",
        "",
        "## Payload fingerprint",
        "",
        f"- Payload file: `{envelope['payload_ref']}`",
        f"- **SHA-256: `{envelope['payload_sha256']}`**",
        "",
        "---",
        "",
        _PAYLOAD_HEADING,
        "",
        "---",
        payload_text.rstrip("\n"),
        "---",
        "",
    ]
    if signature is not None:
        # The Rev5 envelope carries no signature field (additional
        # properties are forbidden), so the signature travels detached,
        # after the payload. This section contains no '---' rule lines,
        # so payload extraction (first-to-last rule) is unaffected.
        lines += [
            _SIGNATURE_HEADING,
            "",
            "The signature below covers the canonical envelope above plus",
            "the payload text. It is verified against the signer's public",
            "key in the Connect registry before the packet can validate.",
            "",
            "```json",
            json.dumps(signature, indent=2, sort_keys=True),
            "```",
            "",
        ]
    return "\n".join(lines)


def parse_signature_block(text: str) -> dict | None:
    """Extract the detached signature block from a relay packet file,
    or None when the packet is unsigned."""
    idx = text.find(_SIGNATURE_HEADING)
    if idx < 0:
        return None
    m = _JSON_BLOCK.search(text, idx)
    if not m:
        return None
    return json.loads(m.group(1))


def parse_packet_markdown(text: str) -> tuple[dict, bytes]:
    """Extract (envelope, payload_bytes) from a relay packet file.

    The payload is the text between the first ``---`` rule after the
    payload heading and the last ``---`` rule in the file, normalized
    to a single trailing newline — exactly as render_packet writes it.
    """
    m = _JSON_BLOCK.search(text)
    if not m:
        raise ValueError("no ```json envelope block found in packet file")
    envelope = json.loads(m.group(1))
    idx = text.find(_PAYLOAD_HEADING)
    if idx < 0:
        raise ValueError("payload heading not found in packet file")
    tail_lines = text[idx + len(_PAYLOAD_HEADING):].splitlines()
    # The payload is the content between the FIRST '---' rule after the
    # heading and the LAST '---' rule in the file — the convention the
    # communication-test #1 packet states in its own instructions
    # ("the content between the horizontal rules"). Rules inside the
    # payload itself are preserved; anything after the last rule (a
    # packet trailer) is not payload.
    rule_idx = [i for i, line in enumerate(tail_lines) if line.strip() == "---"]
    if len(rule_idx) < 2:
        raise ValueError("payload rules not found in packet file")
    body = tail_lines[rule_idx[0] + 1: rule_idx[-1]]
    while body and body[0].strip() == "":
        body.pop(0)
    while body and body[-1].strip() == "":
        body.pop()
    payload_text = "\n".join(body).rstrip("\n") + "\n"
    return envelope, payload_text.encode("utf-8")


class FileRelayTransport:
    """Delivers by writing the packet file into an outbox directory —
    the file the founder then carries. This is the ONLY transport:
    no automated channel exists or is claimed."""

    name = "founder-relay-file"

    def __init__(self, outbox_dir: str | Path):
        self.outbox = Path(outbox_dir)

    def deliver(self, envelope: dict, payload_bytes: bytes | None, record: dict) -> str:
        self.outbox.mkdir(parents=True, exist_ok=True)
        path = self.outbox / f"{envelope['message_id']}.packet.md"
        path.write_text(
            render_packet(envelope, payload_bytes,
                          simulated=bool(record.get("simulated")),
                          signature=record.get("signature")),
            encoding="utf-8",
        )
        return str(path)


class FailingTransport:
    """Test double: every delivery fails, to prove failure recording
    and retry behavior. Never used outside tests."""

    name = "failing-test-transport"

    def deliver(self, envelope, payload_bytes, record):
        raise IOError("simulated transport failure: outbox unavailable")
