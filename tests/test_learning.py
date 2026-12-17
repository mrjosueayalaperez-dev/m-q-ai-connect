"""C9 — Performance & Learning Intelligence: status discipline,
recurrence discipline, lesson-proposal gating, boundaries, and the
structural no-network / no-publish proof (spec Part C, §C-8).

Fixtures are modeled on the real Dec 8, 2026 evidence records — the
agent-status packet for Zelator, the Footprint/Volume & Candle
interface contract (open items OI-1..OI-11), the Sentinel prototype
evidence note, and the calendar integration evidence note — with the
real documents named as sources.
"""
import ast
import json
from pathlib import Path

import pytest

from mqconnect import learning
from mqconnect.learning import (
    PROPOSAL_STAMP,
    PROPOSAL_STATUS,
    EvidenceRecord,
    ProposalMalformed,
    ProposalRefused,
    evaluate,
    propose_lesson,
    status_rollup,
    track_weaknesses,
    write_proposal,
)

CONTRACT = "FOOTPRINT-VOLCANDLE-INTERFACE-CONTRACT-2026-12-08.md"
STATUS_PACKET = "AGENT-STATUS-FOR-ZELATOR-REVIEW-2026-12-08.md"
SENTINEL = "SENTINEL-PROTOTYPE-EVIDENCE-2026-12-08.md"
CALENDAR = "CALENDAR-INTEGRATION-EVIDENCE-2026-12-08.md"


def rec(record_id, **over):
    kwargs = dict(
        organization="MNQ_INTELLIGENCE",
        subject="A5 Volume & Candle (recognition)",
        summary="fixture record",
        source=CONTRACT,
    )
    kwargs.update(over)
    return EvidenceRecord(record_id, **kwargs)


def oi1_occasions(n, status="BUILDER_VERIFIED"):
    """OI-1: recognition events do not conform to the shared evidence
    format — the same weakness class, on n independent occasions."""
    summaries = [
        "Recognition events carry none of the per-record evidence fields "
        "(no agent_id, confidence, data_label, provenance) — OI-1",
        "Mixed event-timestamp conventions in the same record family "
        "(window events stamped at window end, triggers at bar start) — OI-5",
        "Footprint/delta values are window-relative frontend math, "
        "persisted nowhere as evidence records — OI-6",
    ]
    return [
        rec(
            f"fixture-oi1-{i}",
            summary=summaries[i],
            status=status,
            weakness_class="records-do-not-conform-to-evidence-format",
        )
        for i in range(n)
    ]


# --- status discipline: C9 never promotes (§C-1, §C-7) -----------------

def test_builder_verified_stays_builder_verified():
    records = [
        rec("s1", subject="A9 Risk & Execution Sentinel",
            summary="read-only prototype built; 28/28 builder tests",
            source=SENTINEL, status="BUILDER_VERIFIED"),
    ]
    out = status_rollup(records)
    entry = out["rollup"]["MNQ_INTELLIGENCE"]["A9 Risk & Execution Sentinel"]
    assert entry["status_assessment"] == "BUILDER_VERIFIED"


def test_deployed_never_becomes_operational():
    records = [
        rec("s2", summary="recognition deployed, shadow flag on; "
            "collection unverified", source=STATUS_PACKET, status="DEPLOYED"),
    ]
    out = status_rollup(records)
    entry = out["rollup"]["MNQ_INTELLIGENCE"]["A5 Volume & Candle (recognition)"]
    assert entry["status_assessment"] == "DEPLOYED"


def test_disagreement_preserved_not_merged():
    """A builder claim and a reviewer claim conflict: both stand,
    cited, and the lower rung is reported (§C-3, §C-8 test 6)."""
    records = [
        rec("d1", subject="C8 Verdict & Independent Review",
            organization="MQ_AI_CONNECT",
            summary="packet delivered with all five artifacts",
            source=STATUS_PACKET, status="TESTED"),
        rec("d2", subject="C8 Verdict & Independent Review",
            organization="MQ_AI_CONNECT",
            summary="verdict returned NOT REVIEWABLE — 2 of 5 files "
            "admitted by the relay", source=STATUS_PACKET, status="BUILT"),
    ]
    out = status_rollup(records)
    entry = out["rollup"]["MQ_AI_CONNECT"]["C8 Verdict & Independent Review"]
    assert entry["status_assessment"] == "BUILT"
    assert len(out["disagreements"]) == 1
    stated = out["disagreements"][0]["stated"]
    assert set(stated) == {"TESTED", "BUILT"}


def test_unrecognized_status_is_unverifiable_not_promoted():
    records = [rec("u1", summary="claims a rung C9 cannot read",
                   status="TOTALLY DONE")]
    out = status_rollup(records)
    entry = out["rollup"]["MNQ_INTELLIGENCE"]["A5 Volume & Candle (recognition)"]
    assert entry["status_assessment"] == "UNVERIFIABLE"
    assert out["gaps"]  # the gap is stated, never filled (§C-7)


# --- recurrence discipline (§C-5, §C-8 tests 2–3) ----------------------

def test_two_occurrences_are_observations_no_finding():
    tracked = track_weaknesses(oi1_occasions(2))
    assert len(tracked) == 1
    assert tracked[0]["state"] == "OBSERVATION"
    assert tracked[0]["count"] == 2


def test_three_occurrences_make_exactly_one_finding():
    result = evaluate(oi1_occasions(3))
    assert len(result["findings"]) == 1
    finding = result["findings"][0]
    assert finding["count"] == 3
    assert len(finding["occasions"]) == 3
    assert finding["evidence_status"] == "BUILDER_VERIFIED"


def test_structural_exception_single_occasion():
    """OI-2: the recognition engine has no volume input — one
    occasion, independently re-derived from the code, is a finding."""
    records = [
        rec("x1", summary="adapt_bars drops volume; engine bars are "
            "OHLC-only, so no bubble classification is computable — OI-2",
            status="BUILDER_VERIFIED",
            weakness_class="classifier-input-missing",
            structural=True),
    ]
    tracked = track_weaknesses(records)
    assert tracked[0]["state"] == "FINDING"
    assert "structural exception" in tracked[0]["basis"]


# --- lesson proposals: gated, stamped, verbatim status -----------------

def _finding(status="BUILDER_VERIFIED"):
    return track_weaknesses(oi1_occasions(3, status=status))[0]


def test_proposal_created_stamped_and_status_verbatim(tmp_path):
    proposal = propose_lesson(
        _finding(),
        lesson_title="A record you cannot re-check is not evidence",
        level="beginner",
        draft_en="Before you trust a level, ask what record proves it.",
        draft_es="Antes de confiar en un nivel, pregunte qué registro lo prueba.",
        limits="This teaches record discipline only; it says nothing "
        "about whether any setup is profitable.",
    )
    assert proposal["stamp"] == PROPOSAL_STAMP
    assert proposal["status"] == PROPOSAL_STATUS
    assert proposal["evidence_status"] == "BUILDER_VERIFIED"
    assert len(proposal["evidence"]) == 3
    path = write_proposal(tmp_path / "proposals", proposal)
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["stamp"] == PROPOSAL_STAMP
    assert written["evidence_status"] == "BUILDER_VERIFIED"


def test_proposal_refused_from_unverified_finding():
    """Three occasions, but the evidence is only TESTED-class —
    below BUILDER_VERIFIED, so no lesson may rest on it."""
    with pytest.raises(ProposalRefused):
        propose_lesson(
            _finding(status="TESTED"),
            lesson_title="Too soon",
            level="beginner",
            draft_en="x", draft_es="x", limits="x",
        )


def test_proposal_refused_from_single_observation():
    observation = track_weaknesses(oi1_occasions(1))[0]
    assert observation["state"] == "OBSERVATION"
    with pytest.raises(ProposalRefused):
        propose_lesson(
            observation,
            lesson_title="One incident is not a lesson",
            level="beginner",
            draft_en="x", draft_es="x", limits="x",
        )


def test_proposal_missing_limits_is_malformed():
    with pytest.raises(ProposalMalformed):
        propose_lesson(
            _finding(),
            lesson_title="No limits, no lesson",
            level="beginner",
            draft_en="x", draft_es="x", limits="",
        )


# --- boundaries (§C-3, §C-8 test 7) ------------------------------------

def test_tradovate_record_refused_with_boundary_named():
    records = oi1_occasions(1) + [
        rec("b1", summary="evaluation of Tradovate activity",
            scope="TRADOVATE"),
    ]
    result = evaluate(records)
    assert result["accepted_count"] == 1
    assert len(result["refused"]) == 1
    assert "Tradovate" in result["refused"][0]["reason"]


# --- structural proof: no network, no publish path (§C-8 test 4) -------

def test_c9_module_has_no_network_or_publish_imports():
    source = Path(learning.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    banned = {"socket", "urllib", "requests", "http", "smtplib", "ssl", "ftplib"}
    assert not (imported & banned), f"banned imports present: {imported & banned}"
    # C9 imports nothing from the rest of mqconnect: no relay, no
    # exchange, no verdict or permission path is reachable from it.
    assert "mqconnect" not in imported
    # And no call in the module is named like a delivery action.
    called = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert not (called & {"publish", "send", "post", "deliver", "submit"})
