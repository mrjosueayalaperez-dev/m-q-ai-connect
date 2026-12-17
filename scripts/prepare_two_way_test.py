#!/usr/bin/env python3
"""Prepare the LIVE two-way communication test (test #2) for founder relay.

Constructs the test #2 REVIEW-REQUEST packet with the exchange engine
(never hand-rolled JSON), records it in the live exchange state with
status CREATED — prepared, NOT sent; the founder relay has not carried
it — and writes the founder-relay packet file.

Per charter §3, the live run of test #2 follows the adjudication of
communication test #1. This script prepares; it does not send. The
founder carries the packet file when the sequence reaches it.

Usage:
    ~/.venvs/connect/bin/python scripts/prepare_two_way_test.py \
        [--state live_state] [--out ~/workspace/your_files/MQ-AI-CONNECT-TWO-WAY-TEST-PACKET-2026-12-02.md]

Refuses to prepare twice into the same state directory.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mqconnect import Exchange, prepare_two_way_test, render_test2_packet  # noqa: E402
from mqconnect.twoway import TEST2_PAYLOAD_REF  # noqa: E402

DEFAULT_OUT = Path(
    "~/workspace/your_files/MQ-AI-CONNECT-TWO-WAY-TEST-PACKET-2026-12-02.md"
).expanduser()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", default=str(REPO / "live_state"),
                    help="exchange state directory (default: <repo>/live_state)")
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help="where to write the founder-relay packet file")
    args = ap.parse_args()

    exchange = Exchange(args.state)
    for record in exchange.list_messages():
        if record["envelope"].get("payload_ref") == TEST2_PAYLOAD_REF:
            print(
                "REFUSED: test #2 is already prepared in this state "
                f"({record['message_id']}, status {record['status']}). "
                "Not preparing a duplicate.",
                file=sys.stderr,
            )
            return 1

    record = prepare_two_way_test(exchange)
    mid = record["message_id"]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_test2_packet(exchange, mid), encoding="utf-8")

    health = exchange.health()
    print(f"PREPARED  {mid}")
    print(f"status:   {record['status']} (prepared — NOT sent; founder relay has not carried it)")
    print(f"payload:  SHA-256 {record['envelope']['payload_sha256']}")
    print(f"packet:   {out}")
    print(f"state:    {args.state}")
    print(f"audit:    chain ok={health['audit_chain_ok']} ({health['audit_chain_detail']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
