"""C3 — Envelope & Schema Validation Intelligence (9+9 spec §B3, C3).

Mission (spec): validate every envelope against the adopted Rev5
schema before transport and on receipt; reject malformed,
unfingerprinted, or out-of-scope packets; guard the schema itself —
the adopted Rev5 text is frozen, and any proposed change is a new
revision requiring founder adoption, never an in-place edit.

Zelator's Dec 8, 2026 qualification binds this build: "C3 must
validate real envelopes against the adopted schema." So this
component takes a real envelope (dict, or JSON text/bytes as relayed)
and runs named checks against the adopted Rev5 artifacts:

- the schema file's own fingerprint is verified against the adopted
  value before it is trusted — a validator that cannot establish it
  is checking against the adopted schema fails closed
  (UNVERIFIABLE), per the spec's failure rule: packets queue, none
  move unvalidated;
- schema layer + semantic layer via :mod:`mqconnect.envelope`
  (draft-07 against the adopted schema; the two post-schema rules
  ported from the Rev5 reference validator), reported separately,
  never blended;
- message-id form and author-prefix binding, and id-date vs
  timestamp-date agreement;
- timestamp sanity (ISO 8601 with offset; not implausibly future);
- ``review_by`` handling: an ISO deadline at/before the packet
  timestamp, or already past at validation time, is a named
  violation (a stale packet is not authorized for new action);
  a named decision gate is schema-legal and passes as such;
- reissue chain hygiene (``is_reissue`` / ``supersedes_message_id``
  consistency, distinct-id, same-author chain);
- payload fingerprint recomputation when the payload bytes (or a
  payload file) are supplied — a mismatch is INVALID; when no
  payload is supplied the check is UNVERIFIABLE, never silently
  passed;
- signature-claim hygiene: a claimed signature from an author with
  no issued key on record is INVALID (no signature may be claimed
  without a key — Zelator remains KEY_UNISSUED); a claimed signature
  with an issued key is UNVERIFIABLE here, because cryptographic
  verification is C2's territory, not C3's. An unsigned envelope
  passes this check as unsigned (account-route), and is labeled so.

Verdicts (spec output format, plus the fail-closed UNVERIFIABLE):
``VALID | INVALID (+failed checks) | OUT-OF-SCOPE (+the scope rule)
| UNVERIFIABLE (+the check that could not be performed)``.
Every verdict cites the schema version, the schema fingerprint, and
the checks run; a rejection names the failing check.

Boundaries: no network, no relay, no signing, no key handling (C2),
no permission decisions (C7), no registry writes (C5). Nothing here
registers or connects anyone. Each evaluation produces a C6-shaped
``ENVELOPE_VALIDATION`` audit record (see
:meth:`EnvelopeValidation.audit_record`), and
:func:`validate_and_record` appends it through the C6 chain's typed
recorder when a chain is supplied.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .connect_audit import EVENT_ENVELOPE_VALIDATION
from .envelope import SCHEMA_PATH, TASK_TYPES, iso_ts, now_et, validate_envelope

# The adopted Rev5 schema identity. The schema file on disk must hash
# to this value or C3 refuses to trust it (fail closed).
SCHEMA_VERSION = "Rev5 (adopted Dec 2, 2026)"
ADOPTED_SCHEMA_SHA256 = (
    "9e4396ffdf5f56ed4e5fa595f48dd0ea5f29052c00b0bcf2f6ae15bcd8eda2cb"
)
ADOPTED_VALIDATOR_SHA256 = (
    "13dde7b19389ddc17f3c3d06da0c343ead61f6051922354e38367e31d3155bba"
)

# Verdict vocabulary (9+9 spec §B3, C3 output format + fail-closed).
VALID = "VALID"
INVALID = "INVALID"
OUT_OF_SCOPE = "OUT-OF-SCOPE"
UNVERIFIABLE = "UNVERIFIABLE"

# Check outcomes.
PASS = "pass"
FAIL = "fail"
CANNOT_VERIFY = "unverifiable"

# Key states C3 understands for signature-claim hygiene. C2/C5 own
# the registry; C3 only reads the state it is handed.
KEY_ISSUED = "ISSUED"
KEY_UNISSUED = "UNISSUED"

_MESSAGE_ID_RE = re.compile(
    r"^(MUSE|ZELATOR|MOOSE)-(\d{4}-\d{2}-\d{2})-"
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_FINGERPRINT_RE = re.compile(r"^[0-9a-f]{64}$")

# How far ahead of validation time a packet timestamp may sit before
# it is implausible (clock skew allowance, stated — not hidden).
DEFAULT_FUTURE_SKEW = timedelta(minutes=5)


@dataclass(frozen=True)
class CheckResult:
    """One named check and its outcome. Never blended away."""

    name: str
    outcome: str  # PASS | FAIL | CANNOT_VERIFY
    detail: str = ""


@dataclass(frozen=True)
class EnvelopeValidation:
    """The C3 verdict on one envelope, with every check named."""

    verdict: str  # VALID | INVALID | OUT-OF-SCOPE | UNVERIFIABLE
    checks: tuple[CheckResult, ...]
    message_id: str | None
    author: str | None
    addressee: str | None
    schema_version: str = SCHEMA_VERSION
    schema_sha256: str | None = None
    validated_at: str = field(default_factory=iso_ts)
    stale: bool = False
    signed_claim: bool = False

    @property
    def valid(self) -> bool:
        return self.verdict == VALID

    @property
    def violations(self) -> list[str]:
        return [f"{c.name}: {c.detail}" for c in self.checks
                if c.outcome == FAIL]

    @property
    def unverifiable_checks(self) -> list[str]:
        return [f"{c.name}: {c.detail}" for c in self.checks
                if c.outcome == CANNOT_VERIFY]

    def audit_record(self) -> dict:
        """C6-shaped ENVELOPE_VALIDATION record for this evaluation.

        Carries the fields the C6 typed recorder stores
        (message_id / author / addressee / valid / errors) plus the
        full C3 verdict detail, so the chain entry rests on this
        record, not on another role's say-so.
        """
        return {
            "event": EVENT_ENVELOPE_VALIDATION,
            "message_id": self.message_id,
            "author": self.author,
            "addressee": self.addressee,
            "valid": self.valid,
            "verdict": self.verdict,
            "errors": self.violations,
            "unverifiable": self.unverifiable_checks,
            "checks": [
                {"name": c.name, "outcome": c.outcome, "detail": c.detail}
                for c in self.checks
            ],
            "schema_version": self.schema_version,
            "schema_sha256": self.schema_sha256,
            "stale": self.stale,
            "signed_claim": self.signed_claim,
            "validated_at": self.validated_at,
        }


def _parse_iso(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed


def _schema_fingerprint(schema_path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(schema_path).read_bytes()).hexdigest()
    except OSError:
        return None


def validate_packet(
    envelope,
    *,
    payload_bytes: bytes | None = None,
    payload_path: str | Path | None = None,
    signature=None,
    key_states: dict[str, str] | None = None,
    now: datetime | None = None,
    future_skew: timedelta = DEFAULT_FUTURE_SKEW,
    schema_path: str | Path | None = None,
) -> EnvelopeValidation:
    """Validate one real envelope against the adopted Rev5 schema.

    ``envelope`` is a dict, or JSON text/bytes as relayed.
    ``payload_bytes`` / ``payload_path`` supply the payload for
    fingerprint recomputation; without either, that check is
    UNVERIFIABLE and the verdict cannot be VALID. ``signature`` is
    any truthy detached-signature claim presented with the packet;
    ``key_states`` maps author -> ISSUED/UNISSUED as read from the
    C2/C5 record. ``now`` overrides validation time (tests, replay).
    """
    now = now or now_et()
    checks: list[CheckResult] = []
    scope_failures: list[CheckResult] = []

    def fail(name: str, detail: str) -> None:
        checks.append(CheckResult(name, FAIL, detail))

    def ok(name: str, detail: str = "") -> None:
        checks.append(CheckResult(name, PASS, detail))

    def cannot(name: str, detail: str) -> None:
        checks.append(CheckResult(name, CANNOT_VERIFY, detail))

    # -- 0. The adopted schema itself must be the adopted schema. ----
    schema_file = Path(schema_path) if schema_path else SCHEMA_PATH
    schema_sha = _schema_fingerprint(schema_file)
    if schema_sha is None:
        cannot("schema-identity",
               f"adopted schema file unreadable at {schema_file}; "
               "the checker cannot run — fail closed")
    elif schema_sha != ADOPTED_SCHEMA_SHA256:
        cannot("schema-identity",
               f"schema file fingerprint {schema_sha} does not match "
               f"the adopted Rev5 schema {ADOPTED_SCHEMA_SHA256}; "
               "refusing to validate against an unadopted revision")
    else:
        ok("schema-identity",
           f"{SCHEMA_VERSION}; schema SHA-256 {schema_sha}")

    # -- 1. Parse / shape. -------------------------------------------
    packet = envelope
    if envelope is None:
        fail("envelope-shape", "envelope is None, not a JSON object")
        packet = None
    elif isinstance(envelope, (str, bytes)):
        try:
            packet = json.loads(envelope)
        except (ValueError, UnicodeDecodeError) as exc:
            fail("envelope-parse", f"envelope is not valid JSON: {exc}")
            packet = None
    if packet is not None and not isinstance(packet, dict):
        fail("envelope-shape",
             f"envelope is a {type(packet).__name__}, not a JSON object")
        packet = None
    if packet is None:
        return _verdict(checks, scope_failures, None, schema_sha, now)
    ok("envelope-shape", "JSON object")

    message_id = packet.get("message_id")
    author = packet.get("author")
    addressee = packet.get("addressee")

    # -- 2. Scope: Rev5 §6 authorized engineering packet types only. -
    task_type = packet.get("task_type")
    if task_type is not None and task_type not in TASK_TYPES:
        scope_failures.append(CheckResult(
            "scope:packet-type", FAIL,
            f"task_type {task_type!r} is not a Rev5 §6 authorized "
            f"engineering packet type {list(TASK_TYPES)}; C3 may not "
            "expand the permitted types on its own authority"))

    # -- 3. Schema + semantic layers (adopted artifacts). ------------
    if schema_sha == ADOPTED_SCHEMA_SHA256:
        result = validate_envelope(packet)
        # A task_type outside the enum is the scope rule above; do not
        # double-count its schema echo as a second, masking violation.
        schema_errors = [
            e for e in result.schema_errors
            if not (scope_failures
                    and ("task_type" in e or repr(task_type) in e))
        ]
        if schema_errors:
            for err in schema_errors:
                fail("schema", err)
        else:
            ok("schema", "draft-07 against the adopted Rev5 schema")
        if result.semantic:
            for err in result.semantic:
                fail("semantic", err)
        elif not result.schema_errors:
            ok("semantic", "reissue-distinct-id, deployment-naming")
    else:
        cannot("schema", "not run: schema identity unestablished")
        cannot("semantic", "not run: schema identity unestablished")

    # -- 4. Message-id form, author binding, id-date agreement. ------
    ts = _parse_iso(packet.get("timestamp"))
    if isinstance(message_id, str):
        match = _MESSAGE_ID_RE.match(message_id)
        if not match:
            fail("message-id-form",
                 f"message_id {message_id!r} is not "
                 "AUTHOR-YYYY-MM-DD-UUID")
        else:
            ok("message-id-form", message_id)
            if isinstance(author, str) and match.group(1) != author.upper():
                fail("message-id-author-binding",
                     f"message_id prefix {match.group(1)} does not match "
                     f"author {author!r}")
            if ts is not None and match.group(2) != ts.date().isoformat():
                fail("message-id-date",
                     f"message_id date {match.group(2)} does not match "
                     f"timestamp date {ts.date().isoformat()}")
    elif message_id is not None:
        fail("message-id-form", "message_id is not a string")
    # Absent message_id is already a named schema violation.

    # -- 5. Timestamp sanity. -----------------------------------------
    if packet.get("timestamp") is not None:
        if ts is None:
            fail("timestamp", f"timestamp {packet.get('timestamp')!r} "
                              "does not parse as ISO 8601")
        elif ts.tzinfo is None:
            fail("timestamp", "timestamp carries no timezone offset")
        elif ts > now + future_skew:
            fail("timestamp",
                 f"timestamp {packet['timestamp']} is more than "
                 f"{future_skew} ahead of validation time "
                 f"{iso_ts(now)}")
        else:
            ok("timestamp", packet["timestamp"])

    # -- 6. review_by handling. ---------------------------------------
    stale = False
    review_by = packet.get("review_by")
    if isinstance(review_by, str) and review_by:
        deadline = _parse_iso(review_by)
        if deadline is None:
            ok("review-by",
               f"named decision gate, schema-legal: {review_by!r}")
        elif deadline.tzinfo is None:
            fail("review-by",
                 f"review_by {review_by!r} carries no timezone offset")
        elif ts is not None and deadline <= ts:
            stale = True
            fail("review-by",
                 f"review_by {review_by} is at/before the packet "
                 f"timestamp {packet.get('timestamp')}; the packet "
                 "was stale on issue")
        elif deadline < now:
            stale = True
            fail("review-by",
                 f"review_by {review_by} has passed at validation "
                 f"time {iso_ts(now)}; a stale packet is not "
                 "authorized for new action")
        else:
            ok("review-by", review_by)

    # -- 7. Reissue chain hygiene. ------------------------------------
    is_reissue = packet.get("is_reissue")
    supersedes = packet.get("supersedes_message_id")
    if is_reissue is True:
        if not supersedes:
            fail("reissue-chain",
                 "is_reissue is true but supersedes_message_id is "
                 "absent; the chain must name the stale packet")
        elif supersedes == message_id:
            fail("reissue-chain",
                 "message_id equals supersedes_message_id; a packet "
                 "cannot supersede itself")
        else:
            sup_match = (_MESSAGE_ID_RE.match(supersedes)
                         if isinstance(supersedes, str) else None)
            if sup_match and isinstance(author, str) \
                    and sup_match.group(1) != author.upper():
                fail("reissue-chain",
                     f"supersedes_message_id {supersedes!r} belongs to "
                     f"{sup_match.group(1)}, not author {author!r}; a "
                     "reissue chains to the same author's packet")
            else:
                ok("reissue-chain", f"supersedes {supersedes}")
    elif supersedes is not None:
        fail("reissue-chain",
             "supersedes_message_id is present but is_reissue is not "
             "true; the chain marker is inconsistent")
    else:
        ok("reissue-chain", "not a reissue")

    # -- 8. Payload fingerprint recomputation. ------------------------
    claimed = packet.get("payload_sha256")
    payload = payload_bytes
    if payload is None and payload_path is not None:
        try:
            payload = Path(payload_path).read_bytes()
        except OSError as exc:
            cannot("payload-fingerprint",
                   f"payload file unreadable ({exc}); fingerprint "
                   "cannot be recomputed")
    if payload is not None:
        actual = hashlib.sha256(payload).hexdigest()
        if not isinstance(claimed, str) or not _FINGERPRINT_RE.match(claimed):
            fail("payload-fingerprint",
                 f"payload_sha256 {claimed!r} is not a full SHA-256")
        elif actual != claimed:
            fail("payload-fingerprint",
                 f"recomputed SHA-256 {actual} does not match the "
                 f"envelope's payload_sha256 {claimed}")
        else:
            ok("payload-fingerprint", actual)
    elif payload_path is None:
        cannot("payload-fingerprint",
               "no payload supplied; the envelope's fingerprint "
               "cannot be recomputed and is not taken on trust")

    # -- 9. Signature-claim hygiene (crypto itself is C2's). ----------
    signed_claim = bool(signature)
    if not signed_claim:
        ok("signature-claim",
           "unsigned (account-route); no signature claimed")
    else:
        state = (key_states or {}).get(author) if author else None
        if state != KEY_ISSUED:
            fail("signature-claim",
                 f"a signature is claimed for author {author!r}, "
                 f"whose key state on record is "
                 f"{state or 'unknown'}; no signature may be claimed "
                 "without an issued key")
        else:
            cannot("signature-claim",
                   f"signature claimed and {author} holds an issued "
                   "key; cryptographic verification is C2's check, "
                   "not performed by C3")

    return _verdict(checks, scope_failures, packet, schema_sha, now,
                    stale=stale, signed_claim=signed_claim)


def _verdict(checks, scope_failures, packet, schema_sha, now,
             stale=False, signed_claim=False) -> EnvelopeValidation:
    all_checks = tuple(checks) + tuple(scope_failures)
    failures = [c for c in checks if c.outcome == FAIL]
    unverifiable = [c for c in all_checks if c.outcome == CANNOT_VERIFY]
    if failures:
        verdict = INVALID
    elif scope_failures:
        verdict = OUT_OF_SCOPE
    elif unverifiable:
        verdict = UNVERIFIABLE
    else:
        verdict = VALID
    packet = packet or {}
    return EnvelopeValidation(
        verdict=verdict,
        checks=all_checks,
        message_id=packet.get("message_id")
        if isinstance(packet.get("message_id"), str) else None,
        author=packet.get("author")
        if isinstance(packet.get("author"), str) else None,
        addressee=packet.get("addressee")
        if isinstance(packet.get("addressee"), str) else None,
        schema_sha256=schema_sha,
        validated_at=iso_ts(now),
        stale=stale,
        signed_claim=signed_claim,
    )


def validate_and_record(envelope, chain=None, **kwargs) -> EnvelopeValidation:
    """Validate, and append the outcome to the C6 chain if given.

    ``chain`` is a :class:`mqconnect.connect_audit.ConnectAuditChain`;
    its typed recorder stores the C6 fields. The full verdict detail
    remains available on the returned object and its
    :meth:`EnvelopeValidation.audit_record`.
    """
    result = validate_packet(envelope, **kwargs)
    if chain is not None:
        chain.record_envelope_validation(
            message_id=result.message_id or "",
            author=result.author or "",
            addressee=result.addressee or "",
            valid=result.valid,
            errors=result.violations or result.unverifiable_checks,
        )
    return result
