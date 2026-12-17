#!/usr/bin/env python3
"""M&Q AI CONNECT — local demonstration.

Builds a fresh demo state and runs, end-to-end and locally:

  1. Muse constructs a REVIEW-REQUEST packet (payload: this repo's
     Rev5 copy-verification record — a real, completed evidence file).
  2. The packet is SENT over the founder-relay file transport: a
     packet file lands in the relay outbox, the file the founder
     would carry.
  3. The founder-relay RETURN leg is exercised as files too: the
     simulated counterparty composes a VERDICT packet, it is written
     to the relay inbox as a packet file, parsed back, and received
     and validated by the exchange.
  4. A duplicate delivery of the outbound packet is attempted and
     recorded as a rejection.
  5. Health is printed: statuses, rejections, audit-chain state.

The counterparty is SIMULATED and labeled as such everywhere. This
demo is not Zelator, not a live connection, and not independent
evaluation. After it runs, start the dashboard to see the exchange:

    ~/.venvs/connect/bin/python dashboard/app.py
    -> http://127.0.0.1:8765
"""
from __future__ import annotations

import shutil
import sys
from datetime import timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mqconnect import (  # noqa: E402
    Exchange,
    FileRelayTransport,
    SimulatedCounterparty,
    build_envelope,
    iso_ts,
    now_et,
    parse_packet_markdown,
)
from mqconnect.relay import render_packet  # noqa: E402

STATE = REPO / "demo_state"


def main() -> int:
    if STATE.exists():
        shutil.rmtree(STATE)
    exchange = Exchange(STATE)
    review_by = iso_ts(now_et() + timedelta(days=7))

    payload = (REPO / "reference" / "VERIFICATION.md").read_bytes()
    envelope = build_envelope(
        author="Muse",
        addressee="Zelator",
        task_type="REVIEW-REQUEST",
        subject="Review request — Rev5 reference copies in the mq-ai-connect repository (verification record, Dec 2, 2026)",
        payload_ref="reference/VERIFICATION.md",
        payload_bytes=payload,
        decision_asked="Return ONE verdict packet on the Rev5 copy verification.",
        evidence_class="builder-reproduced",
        status="LOCALLY TESTED",
        review_by=review_by,
        alternate_route="Packet file re-issued under a new message_id from the founder-owned workspace archive.",
        claim_scope="packet",
    )
    record = exchange.create_message(envelope, payload_bytes=payload)
    mid = record["message_id"]
    print(f"[1] CREATED  {mid}")

    outbox = FileRelayTransport(STATE / "relay_outbox")
    record = exchange.send(mid, outbox)
    print(f"[2] SENT     via founder-relay file transport -> {record['history'][-1]['note']}")

    # Return leg as files: simulated verdict -> inbox packet file -> parse -> receive.
    sim = SimulatedCounterparty(exchange)
    verdict_env, verdict_payload = sim.compose_verdict(mid)
    inbox = STATE / "relay_inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    packet_file = inbox / f"{verdict_env['message_id']}.packet.md"
    packet_file.write_text(
        render_packet(verdict_env, verdict_payload, simulated=True), encoding="utf-8"
    )
    parsed_env, parsed_payload = parse_packet_markdown(packet_file.read_text(encoding="utf-8"))
    received = exchange.receive(
        parsed_env, payload_bytes=parsed_payload, in_reply_to=mid, simulated=True
    )
    print(f"[3] RECEIVED + VALIDATED (simulated verdict, via packet file): {received['message_id']} -> status {received['status']}")

    # Duplicate delivery attempt of the outbound packet: recorded rejection.
    dup = exchange.receive(envelope, payload_bytes=payload)
    print(f"[4] DUPLICATE delivery attempt -> {dup['status']}: {dup['reasons']}")

    health = exchange.health()
    print(f"[5] HEALTH   messages={health['message_counts']} rejections={health['rejections']}")
    print(f"    audit chain: ok={health['audit_chain_ok']} ({health['audit_chain_detail']})")
    print(f"    transport: {health['transport']} | live-connected agents: {health['live_connected_agents']}")
    print()
    print("Demo state in demo_state/. View it:")
    print("    ~/.venvs/connect/bin/python dashboard/app.py   ->  http://127.0.0.1:8765")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
