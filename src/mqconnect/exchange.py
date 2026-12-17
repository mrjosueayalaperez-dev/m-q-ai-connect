"""The CONNECT exchange engine.

A message moves through explicit statuses — CREATED, SENT, RECEIVED,
VALIDATED, REJECTED, FAILED, DEAD-LETTER — and every transition is
written to the hash-chained audit log. Inbound packets are rejected,
with explicit recorded reasons, when they are duplicate, malformed,
stale, or unauthorized, when their payload fingerprint does not
match, or when they carry §6 boundary violations. Delivery failures
are recorded, retryable up to a bounded number of attempts, and then
dead-lettered. Nothing here connects to any live system: the only
transport is the founder-relay file transport (see relay.py).

Authenticated mode (charter §4): when an exchange is constructed
with ``require_signatures=True`` and a key store, outbound packets
are signed with the author's key at creation, and inbound packets
must carry a detached Ed25519 signature (see identity.py) that
verifies against the author's registered public key BEFORE the
authorization checks run — so a forged or unsigned packet is
rejected as an *authentication* failure, and a validly signed packet
from an agent acting outside its scopes is rejected as an
*authorization* failure. The two classes are never blended. On
validation the receiver can issue a signed delivery receipt
(:meth:`Exchange.issue_receipt`).
"""
from __future__ import annotations

import json
import re
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import permissions
from .audit import AuditLog, verify_chain
from .envelope import (
    EnvelopeInvalid,
    build_envelope,
    fingerprint_bytes,
    iso_ts,
    now_et,
    validate_envelope,
)
from .identity import KeyStore, verify_packet_signature
from .registry import AgentRegistry

MESSAGE_STATUSES = ("CREATED", "SENT", "RECEIVED", "VALIDATED", "REJECTED", "FAILED", "DEAD-LETTER")

_ISO_LEAD = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)?)")


def _parse_iso(text: str | None) -> datetime | None:
    if not text:
        return None
    m = _ISO_LEAD.match(text.strip())
    if not m:
        return None
    raw = m.group(1).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class DuplicateError(Exception):
    pass


class BoundaryViolation(Exception):
    def __init__(self, hits):
        self.hits = hits
        names = sorted({h.pattern for h in hits})
        super().__init__("boundary violation (spec §6): " + ", ".join(names))


class Exchange:
    def __init__(self, state_dir: str | Path, *, require_signatures: bool = False,
                 keys_dir: str | Path | None = None, max_attempts: int = 3):
        self.state_dir = Path(state_dir)
        self.require_signatures = require_signatures
        self.key_store = KeyStore(keys_dir) if keys_dir is not None else None
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.max_attempts = max_attempts
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.payloads_dir = self.state_dir / "payloads"
        self.payloads_dir.mkdir(exist_ok=True)
        self.store_path = self.state_dir / "exchange.json"
        self.audit = AuditLog(self.state_dir / "audit.jsonl")
        self.registry = AgentRegistry()
        self.gate = permissions.FounderApprovalGate()
        self.messages: dict[str, dict] = {}
        self.rejections: list[dict] = []
        if self.store_path.exists():
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.messages = data.get("messages", {})
            self.rejections = data.get("rejections", [])

    # -- persistence ---------------------------------------------------
    def _save(self):
        self.store_path.write_text(
            json.dumps(
                {"messages": self.messages, "rejections": self.rejections},
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def _payload_path(self, message_id: str) -> Path:
        return self.payloads_dir / f"{message_id}.bin"

    def payload_bytes(self, message_id: str) -> bytes | None:
        p = self._payload_path(message_id)
        return p.read_bytes() if p.exists() else None

    def _history(self, record: dict, event: str, note: str = ""):
        record["history"].append({"ts": iso_ts(), "event": event, "note": note})
        record["updated_at"] = iso_ts()

    # -- signing ---------------------------------------------------------
    def _sign_for(self, envelope: dict, payload_bytes: bytes | None,
                  signature: dict | None) -> dict | None:
        """Resolve the signature for an outbound packet: use the one
        supplied, else sign with the author's key when this exchange
        holds it. In an authenticated exchange a packet that cannot be
        signed or whose signature does not verify is never recorded.
        A supplied signature is always verified against the registry,
        in every mode — a bad signature is never carried."""
        if signature is None and self.key_store is not None:
            agent = self.registry.by_envelope_name(envelope["author"])
            if agent is not None and self.key_store.has(agent.slug):
                signature = self.key_store.sign(
                    agent.slug, signer=envelope["author"],
                    envelope=envelope, payload_bytes=payload_bytes,
                )
        if signature is None:
            if self.require_signatures:
                raise ValueError(
                    "authenticated exchange: no signature supplied and no "
                    f"signing key held for author {envelope['author']!r}"
                )
            return None
        sender = self.registry.by_envelope_name(envelope["author"])
        pub = (
            sender.public_key
            if sender is not None and sender.key_status == "ISSUED"
            else None
        )
        reasons = verify_packet_signature(signature, envelope, payload_bytes, pub)
        if reasons:
            raise ValueError("; ".join(reasons))
        return signature

    # -- outbound --------------------------------------------------------
    def create_message(
        self,
        envelope: dict,
        *,
        payload_bytes: bytes | None = None,
        in_reply_to: str | None = None,
        project_scope: str = "M&Q AI CONNECT",
        simulated: bool = False,
        signature: dict | None = None,
    ) -> dict:
        result = validate_envelope(envelope)
        if not result.ok:
            raise EnvelopeInvalid(result)
        mid = envelope["message_id"]
        if mid in self.messages:
            raise DuplicateError(f"message_id {mid} already exists in the exchange")
        hits = permissions.screen_packet(envelope, payload_bytes)
        if hits:
            raise BoundaryViolation(hits)
        if payload_bytes is not None:
            if fingerprint_bytes(payload_bytes) != envelope["payload_sha256"]:
                raise ValueError("payload_bytes do not match envelope payload_sha256")
            self._payload_path(mid).write_bytes(payload_bytes)
        signature = self._sign_for(envelope, payload_bytes, signature)
        record = {
            "message_id": mid,
            "envelope": deepcopy(envelope),
            "in_reply_to": in_reply_to,
            "project_scope": project_scope,
            "simulated": simulated,
            "signature": signature,
            "authenticated": signature is not None,
            "status": "CREATED",
            "attempts": 0,
            "history": [],
            "created_at": iso_ts(),
            "updated_at": iso_ts(),
        }
        self._history(record, "CREATED")
        self.messages[mid] = record
        self.audit.append("MESSAGE_CREATED", {
            "message_id": mid, "author": envelope["author"],
            "addressee": envelope["addressee"], "task_type": envelope["task_type"],
            "simulated": simulated, "signed": signature is not None,
        })
        self._save()
        return deepcopy(record)

    def send(self, message_id: str, transport) -> dict:
        record = self.messages.get(message_id)
        if record is None:
            raise KeyError(f"unknown message {message_id}")
        if record["status"] not in ("CREATED", "FAILED"):
            raise ValueError(f"message {message_id} cannot be sent from status {record['status']}")
        record["attempts"] += 1
        try:
            destination = transport.deliver(
                record["envelope"], self.payload_bytes(message_id), record
            )
        except Exception as exc:  # delivery failure is recorded, never hidden
            if record["attempts"] >= self.max_attempts:
                record["status"] = "DEAD-LETTER"
                self._history(record, "DEAD_LETTER", str(exc))
                self.audit.append("MESSAGE_DEAD_LETTER", {
                    "message_id": message_id, "attempts": record["attempts"],
                    "error": str(exc),
                })
            else:
                record["status"] = "FAILED"
                self._history(record, "DELIVERY_FAILED", str(exc))
                self.audit.append("DELIVERY_FAILED", {
                    "message_id": message_id, "attempt": record["attempts"],
                    "error": str(exc),
                })
            self._save()
            return deepcopy(record)
        record["status"] = "SENT"
        self._history(record, "SENT", str(destination))
        self.audit.append("MESSAGE_SENT", {
            "message_id": message_id, "transport": getattr(transport, "name", "unknown"),
            "destination": str(destination), "attempt": record["attempts"],
        })
        self._save()
        return deepcopy(record)

    def retry(self, message_id: str, transport) -> dict:
        record = self.messages.get(message_id)
        if record is None:
            raise KeyError(f"unknown message {message_id}")
        if record["status"] != "FAILED":
            raise ValueError("only a FAILED message can be retried")
        return self.send(message_id, transport)

    # -- inbound ---------------------------------------------------------
    def _reject(self, envelope, reasons: list[str], simulated: bool) -> dict:
        mid = envelope.get("message_id") if isinstance(envelope, dict) else None
        entry = {
            "rejection_id": mid or f"REJECTED-{uuid.uuid4()}",
            "envelope": deepcopy(envelope) if isinstance(envelope, dict) else None,
            "reasons": reasons,
            "simulated": simulated,
            "ts": iso_ts(),
        }
        self.rejections.append(entry)
        self.audit.append("MESSAGE_REJECTED", {
            "message_id": entry["rejection_id"], "reasons": reasons,
            "simulated": simulated,
        })
        self._save()
        return {"status": "REJECTED", "message_id": entry["rejection_id"], "reasons": reasons}

    def receive(
        self,
        envelope,
        *,
        payload_bytes: bytes | None = None,
        in_reply_to: str | None = None,
        project_scope: str = "M&Q AI CONNECT",
        simulated: bool = False,
        now: datetime | None = None,
        max_age_days: int = 7,
        signature: dict | None = None,
    ) -> dict:
        now = now or now_et()
        if not isinstance(envelope, dict):
            return self._reject(envelope, ["malformed: packet is not a JSON object"], simulated)
        result = validate_envelope(envelope)
        if result.schema_errors:
            return self._reject(
                envelope,
                [f"malformed (schema): {e}" for e in result.schema_errors],
                simulated,
            )
        if result.semantic:
            return self._reject(envelope, list(result.semantic), simulated)
        mid = envelope["message_id"]
        if mid in self.messages:
            return self._reject(envelope, [f"duplicate: message_id {mid} already in the exchange"], simulated)
        if payload_bytes is not None and fingerprint_bytes(payload_bytes) != envelope["payload_sha256"]:
            return self._reject(envelope, ["fingerprint mismatch: payload SHA-256 does not equal envelope payload_sha256"], simulated)
        hits = permissions.screen_packet(envelope, payload_bytes)
        if hits:
            names = sorted({h.pattern for h in hits})
            return self._reject(envelope, ["boundary violation (spec §6): " + ", ".join(names)], simulated)
        # Authorization: registered parties, shared scope, verdict discipline.
        sender = self.registry.by_envelope_name(envelope["author"])
        if sender is None:
            return self._reject(envelope, [f"unauthorized: author {envelope['author']!r} is not a registered envelope author"], simulated)
        # Authentication (charter §4) runs BEFORE authorization, and
        # the two rejection classes stay distinct in the record: a
        # packet whose authorship cannot be proven is an
        # authentication failure even when its scopes would also fail.
        # In an authenticated exchange a signature is required; in
        # every exchange, a supplied signature must verify.
        if self.require_signatures or signature is not None:
            pub = sender.public_key if sender.key_status == "ISSUED" else None
            auth_reasons = verify_packet_signature(
                signature, envelope, payload_bytes, pub
            )
            if auth_reasons:
                return self._reject(envelope, auth_reasons, simulated)
        addressee = None
        if envelope["addressee"] != "Founder":
            addressee = self.registry.by_envelope_name(envelope["addressee"])
            if addressee is None:
                return self._reject(envelope, [f"unauthorized: addressee {envelope['addressee']!r} is not a registered envelope party"], simulated)
        decision = permissions.can_send(sender, addressee, project_scope)
        if not decision.allowed:
            return self._reject(envelope, [f"unauthorized: {decision.reason}"], simulated)
        if envelope["task_type"] == "VERDICT":
            if in_reply_to is None:
                return self._reject(envelope, ["verdict hygiene: a VERDICT packet must reference the originating message (in_reply_to)"], simulated)
            original = self.messages.get(in_reply_to)
            if original is None:
                return self._reject(envelope, [f"unknown reference: in_reply_to {in_reply_to} is not in the exchange"], simulated)
            original_author = self.registry.by_envelope_name(original["envelope"]["author"])
            decision = permissions.can_verdict(sender, original_author)
            if not decision.allowed:
                return self._reject(envelope, [f"unauthorized verdict: {decision.reason}"], simulated)
        elif in_reply_to is not None and in_reply_to not in self.messages:
            return self._reject(envelope, [f"unknown reference: in_reply_to {in_reply_to} is not in the exchange"], simulated)
        # Staleness (spec §7): a stale packet is not authorized for new action.
        review_by = _parse_iso(envelope.get("review_by"))
        if review_by is not None and now > review_by:
            return self._reject(envelope, [f"stale: review_by {envelope['review_by']!r} has passed"], simulated)
        ts = _parse_iso(envelope.get("timestamp"))
        if ts is not None and now - ts > timedelta(days=max_age_days):
            return self._reject(envelope, [f"stale: timestamp is older than the {max_age_days}-day exchange policy"], simulated)
        # Accept: RECEIVED, then VALIDATED.
        if payload_bytes is not None:
            self._payload_path(mid).write_bytes(payload_bytes)
        record = {
            "message_id": mid,
            "envelope": deepcopy(envelope),
            "in_reply_to": in_reply_to,
            "project_scope": project_scope,
            "simulated": simulated,
            "signature": deepcopy(signature) if signature is not None else None,
            "authenticated": signature is not None,
            "status": "RECEIVED",
            "attempts": 0,
            "history": [],
            "created_at": iso_ts(),
            "updated_at": iso_ts(),
        }
        self._history(record, "RECEIVED")
        self.messages[mid] = record
        self.audit.append("MESSAGE_RECEIVED", {
            "message_id": mid, "author": envelope["author"],
            "in_reply_to": in_reply_to, "simulated": simulated,
            "authenticated": signature is not None,
        })
        record["status"] = "VALIDATED"
        self._history(record, "VALIDATED")
        self.audit.append("MESSAGE_VALIDATED", {
            "message_id": mid, "simulated": simulated,
            "authenticated": signature is not None,
        })
        if in_reply_to is not None and in_reply_to in self.messages:
            self._history(self.messages[in_reply_to], "RESPONSE_VALIDATED", mid)
        self._save()
        return deepcopy(record)

    # -- delivery receipts -------------------------------------------------
    def issue_receipt(self, message_id: str, *, state: str = "VALIDATED") -> dict:
        """Issue a signed delivery receipt for a message this exchange
        received. The receipt is a STATUS packet authored by the
        original addressee (the receiver), referencing the original
        message, naming its payload fingerprint and the receipt
        state. In an authenticated exchange it is signed with the
        receiver's key at creation (see create_message), so the
        original sender can verify who acknowledged receipt, and of
        exactly what."""
        if state not in ("RECEIVED", "VALIDATED"):
            raise ValueError(f"receipt state must be RECEIVED or VALIDATED, not {state!r}")
        original = self.messages.get(message_id)
        if original is None:
            raise KeyError(f"unknown message {message_id}")
        oenv = original["envelope"]
        receiver = self.registry.by_envelope_name(oenv["addressee"])
        if receiver is None:
            raise ValueError(
                "receipts are issued by registered agent receivers; "
                f"addressee {oenv['addressee']!r} is not one"
            )
        payload = (
            "# Delivery receipt\n\n"
            f"- Original message: `{message_id}`\n"
            f"- Original payload SHA-256: `{oenv['payload_sha256']}`\n"
            f"- Receipt state: {state}\n"
            f"- Received by: {oenv['addressee']}\n"
            "- Issued by: the receiving CONNECT exchange instance, on "
            "receipt/validation of the original packet. This receipt is "
            "itself a signed STATUS packet; verify it against the "
            "issuer's registered public key.\n"
        ).encode("utf-8")
        envelope = build_envelope(
            author=oenv["addressee"],
            addressee=oenv["author"],
            task_type="STATUS",
            subject=f"Delivery receipt — {state}: {message_id}",
            payload_ref=f"receipt-{message_id}.md",
            payload_bytes=payload,
            decision_asked="NONE",
            evidence_class="builder-reproduced",
            status="LOCALLY TESTED",
            review_by=iso_ts(now_et() + timedelta(days=7)),
            alternate_route=(
                "Receipts are re-issued by the receiving exchange on "
                "request; the audit record of the original stands."
            ),
            claim_scope="packet",
        )
        record = self.create_message(
            envelope, payload_bytes=payload, in_reply_to=message_id
        )
        self._history(self.messages[message_id], "RECEIPT_ISSUED", record["message_id"])
        self.audit.append("RECEIPT_ISSUED", {
            "message_id": record["message_id"], "original": message_id,
            "state": state, "signed": record["signature"] is not None,
        })
        self._save()
        return record

    def verify_receipt(self, receipt_id: str) -> tuple[bool, list[str]]:
        """Verify a recorded receipt: it must be a STATUS packet
        referencing a known original, its payload must name the
        original's payload fingerprint and a recognized receipt
        state, and its signature must verify against the issuer's
        registered public key. Returns (ok, reasons)."""
        reasons: list[str] = []
        record = self.messages.get(receipt_id)
        if record is None:
            return False, [f"unknown receipt {receipt_id!r}"]
        envelope = record["envelope"]
        if envelope["task_type"] != "STATUS":
            reasons.append("receipt envelope is not a STATUS packet")
        original_id = record.get("in_reply_to")
        original = self.messages.get(original_id) if original_id else None
        if original is None:
            reasons.append("receipt does not reference a known original message")
        payload = self.payload_bytes(receipt_id)
        text = payload.decode("utf-8", errors="replace") if payload else ""
        if original is not None and original["envelope"]["payload_sha256"] not in text:
            reasons.append("receipt payload does not name the original payload fingerprint")
        if "Receipt state: RECEIVED" not in text and "Receipt state: VALIDATED" not in text:
            reasons.append("receipt payload states no recognized receipt state")
        issuer = self.registry.by_envelope_name(envelope["author"])
        pub = (
            issuer.public_key
            if issuer is not None and issuer.key_status == "ISSUED"
            else None
        )
        reasons += verify_packet_signature(
            record.get("signature"), envelope, payload, pub
        )
        return (not reasons, reasons)

    # -- reads -------------------------------------------------------------
    def get(self, message_id: str) -> dict:
        record = self.messages.get(message_id)
        if record is None:
            raise KeyError(f"unknown message {message_id}")
        return deepcopy(record)

    def list_messages(self) -> list[dict]:
        return [deepcopy(r) for r in self.messages.values()]

    def health(self) -> dict:
        counts: dict[str, int] = {}
        for record in self.messages.values():
            counts[record["status"]] = counts.get(record["status"], 0) + 1
        ok, bad_seq, detail = verify_chain(self.audit.path)
        return {
            "message_counts": counts,
            "rejections": len(self.rejections),
            "audit_chain_ok": ok,
            "audit_chain_detail": detail,
            "audit_first_bad_seq": bad_seq,
            "transport": "founder-relay (file packets)",
            "live_connected_agents": 0,
            "signatures_required": self.require_signatures,
            "authenticated_messages": sum(
                1 for r in self.messages.values() if r.get("authenticated")
            ),
            "max_delivery_attempts": self.max_attempts,
        }
