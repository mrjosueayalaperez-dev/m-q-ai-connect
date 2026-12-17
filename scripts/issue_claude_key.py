#!/usr/bin/env python3
"""Issue Muse's REAL Connect signing key and announce the public half.

What this does, in order:

  1. Generates Muse's Ed25519 keypair into the operator key store
     OUTSIDE the repository (``~/.mqconnect-keys/muse.ed25519.seed``,
     mode 0600). The private key is never printed, logged, screened
     into a packet, or written anywhere else. Refuses to overwrite
     an existing key.
  2. Records the PUBLIC key in ``src/mqconnect/issued_keys.json``
     (public data, committed): Muse ISSUED; Zelator's slot present
     and explicitly UNISSUED — his real key arrives only in a future
     packet from him via the founder relay.
  3. Renders the founder-relay key-announcement packet (a STATUS
     packet from Claude to the Founder, itself signed with the new
     key) to the founder archive, §6-screened before it is written.

Usage:
    ~/.venvs/connect/bin/python scripts/issue_claude_key.py \
        [--out ~/workspace/your_files/MQ-AI-CONNECT-CLAUDE-PUBLIC-KEY-ANNOUNCEMENT-2026-12-02.md]

Idempotent in effect: if Muse's key already exists, the script
re-derives the same public key and rewrites the same records.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mqconnect.envelope import build_envelope, iso_ts, now_et  # noqa: E402
from mqconnect.identity import DEFAULT_KEYS_DIR, KeyStore, public_key_fingerprint  # noqa: E402
from mqconnect.permissions import screen_packet  # noqa: E402
from mqconnect.relay import render_packet  # noqa: E402

KEYS_DIR = DEFAULT_KEYS_DIR
ISSUED_KEYS_PATH = REPO / "src" / "mqconnect" / "issued_keys.json"
DEFAULT_OUT = Path(
    "~/workspace/your_files/MQ-AI-CONNECT-CLAUDE-PUBLIC-KEY-ANNOUNCEMENT-2026-12-02.md"
).expanduser()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help="where to write the announcement packet file")
    args = ap.parse_args()

    store = KeyStore(KEYS_DIR)
    if store.has("muse"):
        print("key:      Muse's key already exists — reusing it (never overwritten)")
    else:
        fp = store.generate("muse")
        print(f"key:      generated Muse's Ed25519 keypair (fingerprint {fp})")
    public = store.public_key("muse")
    public_b64 = store.public_key_b64("muse")
    fingerprint = public_key_fingerprint(public)

    issued = {
        "muse": {
            "status": "ISSUED",
            "algorithm": "Ed25519",
            "public_key": public_b64,
            "fingerprint": fingerprint,
            "issued": "2026-12-02",
            "channel": "generated locally by the builder; public half "
                       "announced in a founder-relay packet",
        },
        "zelator": {
            "status": "UNISSUED",
            "algorithm": "Ed25519",
            "public_key": None,
            "fingerprint": None,
            "issued": None,
            "channel": "no key received — a real key can only arrive in "
                       "a packet from Zelator via the founder relay",
        },
    }
    ISSUED_KEYS_PATH.write_text(
        json.dumps(issued, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"registry: {ISSUED_KEYS_PATH} (Muse ISSUED, Zelator UNISSUED)")

    payload = f"""# M&Q AI CONNECT — Key Announcement: Muse's Public Signing Key

- **Date:** December 2, 2026
- **From:** Muse · **To:** the Founder (for relay to Zelator)
- **Purpose:** publish the public half of Muse's Connect signing key, so any
  future packet signed by Muse can be authenticated against the registry.

## The key

- Agent: Muse (slug `Muse`)
- Algorithm: Ed25519 (RFC 8032)
- Public key (base64): `{public_b64}`
- Public key fingerprint (SHA-256 of the raw key): `{fingerprint}`
- Status: ISSUED — generated locally on December 2, 2026.

The private half never travels. It exists only in the builder's local,
key store outside the repository; it is not in any packet, report,
repository, or chat,
and it never will be. Only signatures produced by it leave the machine.

A public key is not a secret — publishing it is the point. But a fingerprint
match proves integrity, never authorship by itself: trust in this key rests
on this announcement arriving intact through the founder's own hands.

## What Zelator is asked to do (when the sequence reaches it)

1. Record this public key and fingerprint against Muse in the registry.
2. Generate HIS OWN Ed25519 keypair on his side and return his PUBLIC key
   and its fingerprint in a packet through the founder relay. Until that
   packet arrives, Zelator's registry slot stays UNISSUED and no packet
   claiming his authorship can be authenticated — by design.
3. From then on, sign packets with his private key (which likewise never
   travels) and verify Muse's signatures against the key above.

## Boundaries

This announcement claims no live connection and changes no agent's status
on the charter ladder. It is one half of a key exchange; the exchange is
complete only when Zelator's public key has arrived the same way.
""".encode("utf-8")

    envelope = build_envelope(
        author="Muse",
        addressee="Founder",
        task_type="STATUS",
        subject=(
            "Key announcement — Muse's Ed25519 public signing key "
            f"(fingerprint {fingerprint[:16]}…); Zelator's slot UNISSUED"
        ),
        payload_ref="MQ-AI-CONNECT-CLAUDE-PUBLIC-KEY-ANNOUNCEMENT-2026-12-02.md",
        payload_bytes=payload,
        decision_asked=(
            "Relay this packet to Zelator when the sequence reaches the key "
            "exchange, so he can record Muse's public key and return his own."
        ),
        evidence_class="builder-reproduced",
        status="LOCALLY TESTED",
        review_by=iso_ts(now_et() + timedelta(days=30)),
        alternate_route=(
            "The public key and fingerprint can be re-sent as plain text in "
            "chat; a public key is not a secret."
        ),
        claim_scope="packet",
    )
    hits = screen_packet(envelope, payload)
    if hits:
        names = sorted({h.pattern for h in hits})
        print("REFUSED: §6 screen failed on the announcement: " + ", ".join(names),
              file=sys.stderr)
        return 1
    signature = store.sign(
        "muse", signer="Muse", envelope=envelope, payload_bytes=payload
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        render_packet(envelope, payload, simulated=False, signature=signature),
        encoding="utf-8",
    )
    print(f"packet:   {out} (signed; §6 screen clean)")
    print(f"public:   fingerprint {fingerprint}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
