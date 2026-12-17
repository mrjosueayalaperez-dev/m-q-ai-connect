"""Permission boundaries and the §6 boundary screen.

Spec §6 — what may NEVER travel over CONNECT: credential or secret
VALUES of any kind, passwords, API keys, card numbers, TOTP material;
student, financial, personal, or private family data; live-trading
instructions. Variable NAMES may travel; values never do.

The screen is a mechanical first line: it scans packet free-text fields
and payload text for secret-shaped content and reports pattern NAMES
only (excerpts are masked — a finding never echoes the secret). A clean
screen does not prove a packet is safe; it proves no known secret shape
was present. Review remains human work.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .registry import Agent

# (pattern name, regex). Order matters only for reporting.
_SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("mongodb-uri-with-credentials",
     re.compile(r"mongodb(\+srv)?://[^\s/:]+:[^\s/@]+@", re.IGNORECASE)),
    ("postgres-uri-with-credentials",
     re.compile(r"postgres(ql)?://[^\s/:]+:[^\s/@]+@", re.IGNORECASE)),
    ("private-key-block",
     re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("bearer-token", re.compile(r"\bAuthorization\s*:\s*Bearer\s+\S+", re.IGNORECASE)),
    ("credential-assignment",
     re.compile(r"\b(password|passwd|pwd|api[_-]?key|access[_-]?token|"
                r"auth[_-]?token|client[_-]?secret)\s*[:=]\s*\S+", re.IGNORECASE)),
    ("connect-env-value-assignment",
     re.compile(r"\b(MONGO_URL|DB_NAME)\s*=\s*\S+")),
    ("totp-secret-assignment",
     re.compile(r"\b(totp|otp|2fa)[_-]?secret\s*[:=]\s*\S+", re.IGNORECASE)),
]

_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def _mask(match_text: str) -> str:
    return (match_text[:4] + "…") if len(match_text) > 4 else "…"


@dataclass
class ScreenHit:
    pattern: str
    field: str
    excerpt_masked: str


def screen_text(text: str, field: str = "payload") -> list[ScreenHit]:
    hits: list[ScreenHit] = []
    if not text:
        return hits
    for name, rx in _SECRET_PATTERNS:
        for m in rx.finditer(text):
            hits.append(ScreenHit(name, field, _mask(m.group(0))))
    for m in _CARD_RE.finditer(text):
        digits = re.sub(r"[ -]", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            hits.append(ScreenHit("payment-card-number", field, _mask(m.group(0))))
    return hits


# Free-text envelope fields screened before a packet may travel.
_SCREENED_FIELDS = (
    "subject",
    "decision_asked",
    "alternate_route",
    "payload_ref",
    "component_ref",
)


def screen_packet(envelope: dict, payload_bytes: bytes | None = None) -> list[ScreenHit]:
    hits: list[ScreenHit] = []
    for field_name in _SCREENED_FIELDS:
        value = envelope.get(field_name)
        if isinstance(value, str):
            hits.extend(screen_text(value, field=f"envelope.{field_name}"))
    if payload_bytes:
        hits.extend(screen_text(payload_bytes.decode("utf-8", errors="replace")))
    return hits


# ---------------- authorization -------------------------------------
@dataclass
class Decision:
    allowed: bool
    reason: str


def can_send(sender: Agent, addressee: Agent | None, project_scope: str) -> Decision:
    """Task-scoped, least-privilege send permission.

    Both parties must hold the message's project scope. The Founder is
    the authority and is handled by the exchange as a special addressee
    (addressee=None with the Founder flag set there).
    """
    if project_scope not in sender.project_scopes:
        return Decision(False, f"sender {sender.slug} does not hold project scope {project_scope!r}")
    if addressee is not None and project_scope not in addressee.project_scopes:
        return Decision(False, f"addressee {addressee.slug} does not hold project scope {project_scope!r}")
    return Decision(True, "shared project scope")


def can_verdict(reviewer: Agent, original_author: Agent | None) -> Decision:
    """Independent review discipline (spec §5): a verdict requires a
    reviewer-role agent, and no one verdicts their own work."""
    if "strategy-review" not in reviewer.capabilities:
        return Decision(False, f"{reviewer.slug} holds no reviewer capability")
    if original_author is not None and reviewer.slug == original_author.slug:
        return Decision(False, "an agent may not verdict its own work (spec §5)")
    return Decision(True, "independent reviewer")


# Actions that require a recorded founder approval (charter §4/§6).
FOUNDER_GATED_ACTIONS = (
    "promote-live-connected",
    "deployment",
    "merge",
    "transport-change",
    "external-contact",
)


class FounderApprovalGate:
    """Founder authorization controls: a gated action proceeds only
    when a founder approval, in the founder's own words, is on record.
    Agents cannot record approvals for themselves — records are added
    by the operator carrying the founder's words, and the gate merely
    checks presence."""

    def __init__(self):
        self._records: dict[str, dict] = {}

    def record(self, action: str, *, founder_words: str, date: str) -> None:
        if action not in FOUNDER_GATED_ACTIONS:
            raise ValueError(f"unknown gated action {action!r}")
        self._records[action] = {"founder_words": founder_words, "date": date}

    def check(self, action: str) -> Decision:
        rec = self._records.get(action)
        if rec is None:
            return Decision(False, f"no founder approval on record for {action!r}")
        return Decision(True, f"founder approval on record ({rec['date']})")
