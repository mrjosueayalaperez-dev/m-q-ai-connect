"""Local simulated counterparty.

A mechanics double for the Zelator side of a round trip: it performs
the real arrival checks (payload fingerprint recomputation, envelope
validation) and composes a real VERDICT packet — but it is NOT Zelator,
NOT a live connection, and NOT independent evaluation. Every artifact
it produces is labeled SIMULATED in the subject, in the payload banner,
in the exchange record, and on the dashboard. Its verdicts carry
evidence_class `builder-reproduced`, because the machinery doing the
checking is the builder's own.
"""
from __future__ import annotations

from datetime import timedelta

from .envelope import fingerprint_bytes, iso_ts, now_et, validate_envelope
from .verdicts import build_verdict

BANNER = (
    "SIMULATED COUNTERPARTY — NOT ZELATOR. This verdict packet was "
    "produced locally by the CONNECT simulated responder to prove the "
    "exchange mechanics end-to-end. It is not a live communication, "
    "not Zelator's verdict, and not independent evaluation."
)


class SimulatedCounterparty:
    def __init__(self, exchange, key_store=None):
        self.exchange = exchange
        # Optional: a KeyStore holding TEST keys. When supplied, the
        # composed verdict is signed with the reviewer's TEST key so
        # the authenticated receive path can be exercised end-to-end.
        # TEST keys are labeled as such wherever they are registered;
        # they are not any real agent's key.
        self.key_store = key_store

    def compose_verdict(self, original_id: str, *, verdict: str | None = None):
        original = self.exchange.get(original_id)
        env = original["envelope"]
        payload = self.exchange.payload_bytes(original_id)
        lines = [BANNER, ""]
        recomputed = fingerprint_bytes(payload) if payload is not None else None
        fingerprint_match = recomputed == env["payload_sha256"]
        lines.append(f"Arrival check on {original_id}:")
        lines.append(f"- payload SHA-256 recomputed: {recomputed}")
        lines.append(f"- envelope payload_sha256:    {env['payload_sha256']}")
        lines.append(f"- fingerprint match: {fingerprint_match}")
        validation = validate_envelope(env)
        lines.append(f"- envelope valid at both layers: {validation.ok}")
        if verdict is None:
            verdict = "PASS" if (fingerprint_match and validation.ok) else "FAIL"
        lines.append(f"- simulated verdict: {verdict}")
        payload_out = ("\n".join(lines) + "\n").encode("utf-8")
        review_by = iso_ts(now_et() + timedelta(days=7))
        envelope = build_verdict(
            reviewer="Zelator",
            original_envelope=env,
            verdict=verdict,
            subject=(
                "[SIMULATED COUNTERPARTY — NOT ZELATOR] Simulated verdict on "
                + env["message_id"]
            ),
            payload_bytes=payload_out,
            payload_ref=f"simulated-verdict-on-{original_id}.md",
            evidence_class="builder-reproduced",
            status="LOCALLY TESTED",
            review_by=review_by,
            alternate_route=(
                "Local simulation only; the real verdict travels by founder relay."
            ),
        )
        return envelope, payload_out

    def respond(self, original_id: str, *, verdict: str | None = None) -> dict:
        envelope, payload_out = self.compose_verdict(original_id, verdict=verdict)
        signature = None
        if self.key_store is not None:
            agent = self.exchange.registry.by_envelope_name(envelope["author"])
            if agent is not None and self.key_store.has(agent.slug):
                signature = self.key_store.sign(
                    agent.slug, signer=envelope["author"],
                    envelope=envelope, payload_bytes=payload_out,
                )
        return self.exchange.receive(
            envelope,
            payload_bytes=payload_out,
            in_reply_to=original_id,
            simulated=True,
            signature=signature,
        )
