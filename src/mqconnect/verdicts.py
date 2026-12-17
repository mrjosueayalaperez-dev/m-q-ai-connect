"""Independent review / verdict workflow.

A verdict packet is produced by a reviewer role, references the
originating message (the reference travels in the exchange record as
in_reply_to — the Rev5 envelope itself carries no reply field), and
states exactly one permitted verdict (spec §3 vocabulary, enforced by
the schema's verdict enum and verdict-hygiene conditionals).
"""
from __future__ import annotations

from .envelope import VERDICTS, build_envelope


def build_verdict(
    *,
    reviewer: str,
    original_envelope: dict,
    verdict: str,
    subject: str,
    payload_bytes: bytes,
    payload_ref: str,
    evidence_class: str,
    status: str = "LOCALLY TESTED",
    review_by: str,
    alternate_route: str,
    timestamp: str | None = None,
) -> dict:
    """Construct a VERDICT envelope answering `original_envelope`.

    `evidence_class` is a required, explicit choice: what the reviewer
    personally recomputed is `independently-reproduced`; anything taken
    from the builder's reports stays builder-class (spec §4/§5).
    """
    if verdict not in VERDICTS:
        raise ValueError(f"verdict {verdict!r} is not in the §3 vocabulary")
    return build_envelope(
        author=reviewer,
        addressee=original_envelope["author"],
        task_type="VERDICT",
        subject=subject,
        payload_ref=payload_ref,
        payload_bytes=payload_bytes,
        decision_asked="NONE",
        evidence_class=evidence_class,
        status=status,
        review_by=review_by,
        alternate_route=alternate_route,
        claim_scope="packet",
        verdict=verdict,
        timestamp=timestamp,
    )
