"""C9 — Performance & Learning Intelligence (Connect Agent 9).

The ecosystem's honest scorekeeper and teacher, per the adopted 9+9
specification, Part C (Dec 7, 2026). C9 evaluates both organizations
(MNQ Intelligence and M&Q AI Connect) from evidence records, tracks
recurring weaknesses under the §C-5 recurrence standard, and converts
verified findings into M&Q University lesson PROPOSALS.

Hard limits (spec §C-1, §C-3), enforced structurally by this module:

- C9 proposes lessons; it publishes nothing, sends nothing, and
  connects to nothing. This module imports only the standard library
  — no network, no relay, no exchange, no publishing path exists in
  its import graph (the test suite proves this by inspection).
- C9 never promotes a status beyond what the evidence states. A
  rollup reports, per subject, the LOWEST status any of its records
  states, and cites disagreements instead of averaging them away
  (§C-3). A builder-verified result stays BUILDER_VERIFIED; DEPLOYED
  never becomes OPERATIONAL on C9's say-so.
- A lesson proposal may rest only on a FINDING (the §C-5 recurrence
  standard: three independent occasions, or one occasion plus an
  independent structural confirmation) whose evidence status is at
  least BUILDER_VERIFIED — and the proposal carries that status
  verbatim. Single incidents are observations: tracked, never taught.
- C9 fails closed: missing or unrecognized evidence yields
  UNVERIFIABLE, never an assumed pass (§C-7). Records touching a
  prohibited boundary (Tradovate, student private data, an unshared
  project's internals) are refused with the boundary named (§C-3).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

# The evidence ladder (standing status discipline). A status is a
# claim about evidence, not a grade C9 awards: C9 reports the rung
# the records support and never a higher one.
EVIDENCE_LADDER = (
    "ADOPTED",
    "SPECIFIED",
    "BUILT",
    "TESTED",
    "BUILDER_VERIFIED",
    "DEPLOYED",
    "OPERATIONAL",
    "INDEPENDENTLY_VALIDATED",
)

ORGANIZATIONS = ("MNQ_INTELLIGENCE", "MQ_AI_CONNECT")

# §C-3 / B0.2 boundaries: evidence about these scopes is refused,
# with the boundary named, never evaluated.
PROHIBITED_SCOPES = {
    "TRADOVATE": "Tradovate activity is outside C9's permitted inputs (spec §C-3)",
    "STUDENT_PRIVATE_DATA": "student private data is outside C9's permitted inputs (spec §C-3)",
    "UNSHARED_PROJECT_INTERNALS": "an unshared project's internals are outside C9's permitted inputs (spec §C-3)",
}

PROPOSAL_STAMP = "PROPOSAL — NOT PUBLISHED, NOT APPROVED"
PROPOSAL_STATUS = "DRAFT — founder approval required before any use"

# §C-5: a weakness becomes a finding at three independent occasions,
# or at one occasion independently confirmed as structural.
RECURRENCE_THRESHOLD = 3


class LearningError(Exception):
    """Base class for C9 refusals and malformed inputs."""


class BoundaryRefusal(LearningError):
    """An evidence record crossed a §C-3 boundary; named, not evaluated."""


class ProposalRefused(LearningError):
    """A lesson proposal was requested from evidence that cannot carry one."""


class ProposalMalformed(LearningError):
    """A lesson proposal is missing a §C-4 required field."""


@dataclass
class EvidenceRecord:
    """One evidence-shaped record, of the kind today's build stages emit.

    `status` is the rung the record itself states for its subject —
    C9 repeats it, never raises it. `weakness_class` groups repeated
    weaknesses for the §C-5 recurrence standard; `structural` marks an
    occasion independently re-derived as a code/spec defect (the
    §C-5 structural exception). `scope` names a prohibited boundary
    when the record touches one, so the refusal can name it too.
    """

    record_id: str
    organization: str
    subject: str
    summary: str
    source: str
    status: str | None = None
    weakness_class: str | None = None
    structural: bool = False
    scope: str | None = None
    date: str | None = None

    def ref(self) -> str:
        return f"{self.record_id} ({self.source})"


def _ladder_index(status: str) -> int | None:
    try:
        return EVIDENCE_LADDER.index(status)
    except ValueError:
        return None


def screen_record(record: EvidenceRecord) -> None:
    """Refuse a record that crosses a §C-3 boundary. Raises BoundaryRefusal."""
    if record.scope in PROHIBITED_SCOPES:
        raise BoundaryRefusal(
            f"record {record.record_id!r} refused: {PROHIBITED_SCOPES[record.scope]}"
        )


def status_rollup(records: list[EvidenceRecord]) -> dict:
    """Per-organization, per-subject status assessment from the records.

    The assessment is the LOWEST status stated for the subject across
    its records — the rung the evidence as a whole supports. Distinct
    stated statuses are preserved as disagreements (§C-3: both stand,
    cited, unresolved); an unrecognized status makes the affected
    record's contribution UNVERIFIABLE rather than silently dropped.
    """
    rollup: dict[str, dict] = {org: {} for org in ORGANIZATIONS}
    gaps: list[str] = []
    for record in records:
        if record.status is None:
            continue
        org = rollup.setdefault(record.organization, {})
        entry = org.setdefault(
            record.subject,
            {"status_assessment": None, "stated": {}, "record_refs": []},
        )
        entry["record_refs"].append(record.ref())
        if _ladder_index(record.status) is None:
            gaps.append(
                f"{record.ref()}: unrecognized status {record.status!r} — "
                "treated as UNVERIFIABLE, not promoted"
            )
            entry["stated"].setdefault("UNVERIFIABLE", []).append(record.ref())
            continue
        entry["stated"].setdefault(record.status, []).append(record.ref())
    disagreements: list[dict] = []
    for org_name, subjects in rollup.items():
        for subject, entry in subjects.items():
            recognized = [s for s in entry["stated"] if s != "UNVERIFIABLE"]
            if not recognized:
                entry["status_assessment"] = "UNVERIFIABLE"
                continue
            entry["status_assessment"] = min(recognized, key=_ladder_index)
            if len(recognized) > 1:
                disagreements.append(
                    {
                        "organization": org_name,
                        "subject": subject,
                        "stated": {s: entry["stated"][s] for s in recognized},
                        "assessment": entry["status_assessment"],
                        "note": "records disagree; both stand, cited — "
                        "the lower rung is reported (§C-3)",
                    }
                )
    return {"rollup": rollup, "disagreements": disagreements, "gaps": gaps}


def track_weaknesses(records: list[EvidenceRecord]) -> list[dict]:
    """Group weakness occurrences and apply the §C-5 recurrence standard.

    One occurrence is an OBSERVATION — tracked, never taught. A
    FINDING requires at least RECURRENCE_THRESHOLD independent
    occasions in the same subject and weakness class, or a single
    occasion independently confirmed as structural. A finding's
    evidence status is the lowest status stated across its occasions
    (None when no occasion states one — which fails the proposal gate
    closed, as it should).
    """
    groups: dict[tuple[str, str, str], list[EvidenceRecord]] = {}
    for record in records:
        if record.weakness_class is None:
            continue
        key = (record.organization, record.subject, record.weakness_class)
        groups.setdefault(key, []).append(record)
    tracked: list[dict] = []
    for (org, subject, weakness_class), occasions in sorted(groups.items()):
        structural = any(r.structural for r in occasions)
        is_finding = len(occasions) >= RECURRENCE_THRESHOLD or structural
        stated = [
            r.status for r in occasions if r.status and _ladder_index(r.status) is not None
        ]
        tracked.append(
            {
                "organization": org,
                "subject": subject,
                "weakness_class": weakness_class,
                "state": "FINDING" if is_finding else "OBSERVATION",
                "basis": (
                    "structural exception (§C-5): independently re-derived defect"
                    if structural and len(occasions) < RECURRENCE_THRESHOLD
                    else f"{len(occasions)} independent occasion(s), "
                    f"threshold {RECURRENCE_THRESHOLD} (§C-5)"
                ),
                "count": len(occasions),
                "occasions": [r.ref() for r in occasions],
                "summaries": [r.summary for r in occasions],
                "evidence_status": min(stated, key=_ladder_index) if stated else None,
            }
        )
    return tracked


def propose_lesson(
    finding: dict,
    *,
    lesson_title: str,
    level: str,
    draft_en: str,
    draft_es: str,
    limits: str,
) -> dict:
    """Build a lesson PROPOSAL from a tracked FINDING. Drafting only.

    Refused (ProposalRefused) unless the weakness meets the §C-5
    recurrence standard AND its evidence status is at least
    BUILDER_VERIFIED. The proposal carries the finding's evidence
    status verbatim — C9 does not restate it upward on the way into
    a lesson. The result is stamped PROPOSAL_STAMP and PROPOSAL_STATUS;
    nothing here publishes, sends, or approves anything.
    """
    if finding.get("state") != "FINDING":
        raise ProposalRefused(
            "lesson proposals rest on findings only (§C-5): "
            f"{finding.get('weakness_class')!r} is an "
            f"{finding.get('state', 'UNKNOWN')}, not a FINDING"
        )
    status = finding.get("evidence_status")
    if status is None or _ladder_index(status) is None:
        raise ProposalRefused(
            "the finding states no recognized evidence status — "
            "a proposal cannot be gated on evidence C9 cannot read (§C-7)"
        )
    if _ladder_index(status) < _ladder_index("BUILDER_VERIFIED"):
        raise ProposalRefused(
            f"the finding's evidence status is {status}, below "
            "BUILDER_VERIFIED — unverified findings are not taught"
        )
    proposal = {
        "proposal_id": _proposal_id(lesson_title, finding),
        "stamp": PROPOSAL_STAMP,
        "status": PROPOSAL_STATUS,
        "lesson_title": lesson_title,
        "level": level,
        "finding": (
            f"{finding['subject']} — {finding['weakness_class']}: "
            + "; ".join(finding["summaries"])
        ),
        "evidence": list(finding["occasions"]),
        "evidence_status": status,
        "limits": limits,
        "draft_en": draft_en,
        "draft_es": draft_es,
        "organization": finding["organization"],
        "subject": finding["subject"],
    }
    validate_proposal(proposal)
    return proposal


def validate_proposal(proposal: dict) -> None:
    """§C-4 format check: a proposal missing a required field is malformed."""
    required = ("lesson_title", "finding", "evidence", "limits", "draft_en", "draft_es", "status")
    missing = [name for name in required if not proposal.get(name)]
    if missing:
        raise ProposalMalformed(
            f"lesson proposal is missing required field(s): {', '.join(missing)}"
        )
    if proposal.get("stamp") != PROPOSAL_STAMP:
        raise ProposalMalformed("lesson proposal does not carry the PROPOSAL stamp")


def write_proposal(directory: str | Path, proposal: dict) -> Path:
    """Write a validated proposal as a local JSON file. Local only:
    the proposals directory is a filing location, not a surface —
    nothing written here is published, sent, or delivered anywhere."""
    validate_proposal(proposal)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{proposal['proposal_id']}.json"
    path.write_text(
        json.dumps(proposal, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path


def _proposal_id(lesson_title: str, finding: dict) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", lesson_title.lower()).strip("-")[:48]
    digest = hashlib.sha256(
        f"{finding['organization']}|{finding['subject']}|{finding['weakness_class']}".encode()
    ).hexdigest()[:8]
    return f"c9-proposal-{slug}-{digest}"


def evaluate(records: list[EvidenceRecord]) -> dict:
    """Run one C9 evaluation over a set of evidence records.

    Boundary-crossing records are refused and listed (never silently
    dropped, never evaluated). Everything else is rolled up and
    tracked exactly as the records state it — no rung is raised, no
    disagreement is merged, no gap is filled from memory (§C-7).
    """
    accepted: list[EvidenceRecord] = []
    refused: list[dict] = []
    for record in records:
        try:
            screen_record(record)
        except BoundaryRefusal as exc:
            refused.append({"record_id": record.record_id, "reason": str(exc)})
            continue
        accepted.append(record)
    status = status_rollup(accepted)
    weaknesses = track_weaknesses(accepted)
    return {
        "evaluator": "C9 — Performance & Learning Intelligence",
        "record_count": len(records),
        "accepted_count": len(accepted),
        "refused": refused,
        "organizations": status["rollup"],
        "disagreements": status["disagreements"],
        "gaps": status["gaps"],
        "weaknesses": weaknesses,
        "findings": [w for w in weaknesses if w["state"] == "FINDING"],
    }


__all__ = [
    "EVIDENCE_LADDER",
    "ORGANIZATIONS",
    "PROHIBITED_SCOPES",
    "PROPOSAL_STAMP",
    "PROPOSAL_STATUS",
    "RECURRENCE_THRESHOLD",
    "BoundaryRefusal",
    "EvidenceRecord",
    "LearningError",
    "ProposalMalformed",
    "ProposalRefused",
    "evaluate",
    "propose_lesson",
    "screen_record",
    "status_rollup",
    "track_weaknesses",
    "validate_proposal",
    "write_proposal",
]
