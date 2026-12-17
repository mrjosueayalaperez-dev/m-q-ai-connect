"""Envelope library for M&Q AI CONNECT, built on the adopted Rev5
Combined Interface Specification (reference/rev5/).

Two validation layers, reported separately — never blended (spec §7):

  SCHEMA layer   — python jsonschema Draft7Validator against the adopted
                   Rev5 envelope schema (copied, fingerprint-verified).
  SEMANTIC layer — the two post-schema rules draft-07 cannot express,
                   ported from the Rev5 reference validator
                   (validate_envelope-DRAFT-REV5.py, SHA-256 13dde7b1...):
                     SEMANTIC-RULE: reissue-distinct-id
                     SEMANTIC-RULE: deployment-naming

A packet that passes the schema but violates a semantic rule is NOT a
valid packet.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_PATH = (
    _REPO_ROOT
    / "reference"
    / "rev5"
    / "MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV5.json"
)
SCHEMA_PATH = Path(os.environ.get("MQ_CONNECT_SCHEMA_PATH", DEFAULT_SCHEMA_PATH))

# Canonical vocabularies (spec §3 — the single source of truth).
VERDICTS = ("PASS", "CONDITIONAL PASS", "FAIL", "NOT REVIEWABLE")
STATUS_LADDER = (
    "BUILT",
    "LOCALLY TESTED",
    "LIVE-CONNECTED",
    "OPERATIONALLY TESTED",
    "INDEPENDENTLY EVALUATED",
)
TASK_TYPES = (
    "EVIDENCE",
    "REVIEW-REQUEST",
    "VERDICT",
    "CORRECTION",
    "STATUS",
    "DECISION-REQUEST",
)
EVIDENCE_CLASSES = (
    "builder-reported",
    "builder-reproduced",
    "independently-reproduced",
    "ci",
    "deployment",
    "founder-approved",
)
AUTHORS = ("Muse", "Zelator", "Moose")
ADDRESSEES = ("Muse", "Zelator", "Moose", "Founder")


def _load_validator():
    from jsonschema import Draft7Validator

    with open(SCHEMA_PATH) as f:
        schema = json.load(f)
    Draft7Validator.check_schema(schema)
    return Draft7Validator(schema)


_VALIDATOR = None


def _validator():
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = _load_validator()
    return _VALIDATOR


def now_et() -> datetime:
    return datetime.now(ET)


def iso_ts(when: datetime | None = None) -> str:
    """ISO 8601 with timezone offset, seconds precision (spec §2 field 2)."""
    return (when or now_et()).isoformat(timespec="seconds")


def new_message_id(author: str, when: datetime | None = None) -> str:
    """Author-prefixed UUID identifier (spec §2 field 1, Zelator Q6)."""
    if author not in AUTHORS:
        raise ValueError(f"author {author!r} is not a canonical envelope author")
    when = when or now_et()
    return f"{author.upper()}-{when:%Y-%m-%d}-{uuid.uuid4()}"


def fingerprint_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint_file(path: str | Path) -> str:
    return fingerprint_bytes(Path(path).read_bytes())


# ---------------- Semantic layer (ported from the Rev5 reference validator) ----
_DEPLOYMENT_ENV_RE = re.compile(r"\benvironment\s*:\s*\S+", re.IGNORECASE)
_DEPLOYMENT_REV_RE = re.compile(r"\brevision\s*:\s*\S+", re.IGNORECASE)


def semantic_errors(packet: dict) -> list[str]:
    """Post-schema semantic rules (spec §7). Returns named violations."""
    errs = []
    if packet.get("is_reissue") is True:
        mid = packet.get("message_id")
        sup = packet.get("supersedes_message_id")
        if mid is not None and sup is not None and mid == sup:
            errs.append(
                "SEMANTIC-RULE: reissue-distinct-id — message_id equals "
                "supersedes_message_id; a packet cannot supersede itself"
            )
    if packet.get("evidence_class") == "deployment":
        naming_text = " ".join(
            str(packet.get(field) or "") for field in ("subject", "payload_ref")
        )
        missing = []
        if not _DEPLOYMENT_ENV_RE.search(naming_text):
            missing.append("an environment identifier ('environment: <name>')")
        if not _DEPLOYMENT_REV_RE.search(naming_text):
            missing.append("a revision identifier ('revision: <id>')")
        if missing:
            errs.append(
                "SEMANTIC-RULE: deployment-naming — evidence_class "
                "'deployment' requires the packet to identify the actual "
                "environment and the deployed revision in subject and/or "
                "payload_ref (spec section 4); missing: " + " and ".join(missing)
            )
    return errs


@dataclass
class ValidationResult:
    schema_errors: list[str] = field(default_factory=list)
    semantic: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.schema_errors and not self.semantic

    @property
    def all_errors(self) -> list[str]:
        return [f"SCHEMA: {e}" for e in self.schema_errors] + list(self.semantic)


def validate_envelope(packet) -> ValidationResult:
    """Validate a packet at BOTH layers. Non-dict input is malformed."""
    if not isinstance(packet, dict):
        return ValidationResult(schema_errors=["packet is not a JSON object"])
    errs = sorted({e.message for e in _validator().iter_errors(packet)})
    if errs:
        return ValidationResult(schema_errors=errs)
    return ValidationResult(semantic=semantic_errors(packet))


class EnvelopeInvalid(Exception):
    def __init__(self, result: ValidationResult):
        self.result = result
        super().__init__("; ".join(result.all_errors))


def build_envelope(
    *,
    author: str,
    addressee: str,
    task_type: str,
    subject: str,
    payload_ref: str,
    decision_asked: str,
    evidence_class: str,
    status: str,
    review_by: str,
    alternate_route: str,
    claim_scope: str = "packet",
    payload_bytes: bytes | None = None,
    payload_sha256: str | None = None,
    component_ref: str | None = None,
    component_status: str | None = None,
    verdict: str | None = None,
    is_reissue: bool = False,
    supersedes_message_id: str | None = None,
    timestamp: str | None = None,
    message_id: str | None = None,
) -> dict:
    """Construct a canonical envelope and validate it at both layers.

    Raises EnvelopeInvalid if the constructed packet is not valid —
    an invalid packet is never handed to the exchange.
    """
    if payload_bytes is not None:
        payload_sha256 = fingerprint_bytes(payload_bytes)
    if payload_sha256 is None:
        raise ValueError("payload_bytes or payload_sha256 is required")
    packet = {
        "message_id": message_id or new_message_id(author),
        "timestamp": timestamp or iso_ts(),
        "author": author,
        "addressee": addressee,
        "task_type": task_type,
        "subject": subject,
        "payload_ref": payload_ref,
        "payload_sha256": payload_sha256,
        "decision_asked": decision_asked,
        "evidence_class": evidence_class,
        "status": status,
        "review_by": review_by,
        "alternate_route": alternate_route,
        "claim_scope": claim_scope,
    }
    if component_ref is not None:
        packet["component_ref"] = component_ref
    if component_status is not None:
        packet["component_status"] = component_status
    if verdict is not None:
        packet["verdict"] = verdict
    if is_reissue:
        packet["is_reissue"] = True
    if supersedes_message_id is not None:
        packet["supersedes_message_id"] = supersedes_message_id
    result = validate_envelope(packet)
    if not result.ok:
        raise EnvelopeInvalid(result)
    return packet
