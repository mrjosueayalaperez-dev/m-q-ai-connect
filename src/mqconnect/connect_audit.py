"""C6 — Audit Chain component for M&Q AI CONNECT (9+9 spec §B3, C6).

The hash-chain mechanics live in :mod:`mqconnect.audit` (append-only
JSONL, every record carrying its predecessor's hash, ``verify_chain``
recomputing the whole chain) and are reused here unchanged — that
module is the chain the local build's live and demo state already
runs on. What this component adds is the C6 *surface* the spec
defines:

- typed recording of the three event classes C6 exists to keep —
  registry changes, envelope validations, and verdict events — each
  entry carrying its record references (agent id, message id,
  fingerprint) rather than another role's say-so (spec: "recording an
  event on another role's say-so without its record reference" is
  prohibited);
- chain-verification verdicts in the spec's own vocabulary:
  ``CHAIN-INTACT`` / ``CHAIN-BROKEN`` (+ the break point). A broken
  link means the affected span is UNVERIFIABLE; verification never
  reports intact on a defect — it fails closed.

This component is LOCAL: it writes only to the chain file it is
given, makes no network calls, and records events for the local
components. It does not connect any agent to anything.
"""
from __future__ import annotations

from pathlib import Path

from .audit import AuditLog, read_records, verify_chain

# Event names recorded in the chain by this component.
EVENT_REGISTRY_CHANGE = "REGISTRY_CHANGE"
EVENT_ENVELOPE_VALIDATION = "ENVELOPE_VALIDATION"
EVENT_VERDICT = "VERDICT"

# Chain-verification verdicts (9+9 spec §B3, C6 output format).
CHAIN_INTACT = "CHAIN-INTACT"
CHAIN_BROKEN = "CHAIN-BROKEN"


class ConnectAuditChain:
    """The C6 audit chain: one append-only, hash-linked log file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._log = AuditLog(self.path)

    # -- recording -----------------------------------------------------
    def record_registry_change(self, *, agent_id: str, action: str,
                               detail: dict | None = None) -> dict:
        """Record a C5 registry change (add / register / status)."""
        return self._log.append(EVENT_REGISTRY_CHANGE, {
            "agent_id": agent_id,
            "action": action,
            "detail": detail or {},
        })

    def record_envelope_validation(self, *, message_id: str, author: str,
                                   addressee: str, valid: bool,
                                   errors: list[str] | None = None) -> dict:
        """Record a C3 envelope-validation outcome for one envelope."""
        return self._log.append(EVENT_ENVELOPE_VALIDATION, {
            "message_id": message_id,
            "author": author,
            "addressee": addressee,
            "valid": bool(valid),
            "errors": list(errors or []),
        })

    def record_verdict(self, *, message_id: str, verdict: str,
                       reviewer: str,
                       in_reply_to: str | None = None) -> dict:
        """Record a C8 verdict event: which packet, what verdict,
        and the reviewer identity it is attributed to."""
        return self._log.append(EVENT_VERDICT, {
            "message_id": message_id,
            "verdict": verdict,
            "reviewer": reviewer,
            "in_reply_to": in_reply_to,
        })

    # -- reading / verification -----------------------------------------
    def records(self) -> list[dict]:
        return read_records(self.path)

    def verify(self) -> dict:
        """Recompute the whole chain and return the C6 verdict.

        ``{"verdict": CHAIN_INTACT, "first_bad_seq": None, ...}`` when
        every record's hash and every prev_hash link recompute exactly;
        ``CHAIN_BROKEN`` with the first bad sequence number otherwise.
        Any defect — edited, deleted, or reordered history — is
        reported, never smoothed over.
        """
        ok, bad_seq, detail = verify_chain(self.path)
        return {
            "verdict": CHAIN_INTACT if ok else CHAIN_BROKEN,
            "first_bad_seq": bad_seq,
            "detail": detail,
        }
