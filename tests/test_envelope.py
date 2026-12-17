"""Envelope library: construction, both validation layers, and the
adopted Rev5 reference validator suite running against the copies in
this repository."""
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PAYLOAD, make_envelope
from mqconnect import (
    EnvelopeInvalid,
    build_envelope,
    fingerprint_bytes,
    new_message_id,
    validate_envelope,
)
from mqconnect.envelope import SCHEMA_PATH

REPO = Path(__file__).resolve().parents[1]


def test_build_valid_and_fingerprint():
    env = make_envelope()
    assert env["payload_sha256"] == fingerprint_bytes(PAYLOAD)
    assert validate_envelope(env).ok


def test_message_id_prefix_binds_to_author():
    assert new_message_id("Zelator").startswith("ZELATOR-")
    with pytest.raises(EnvelopeInvalid):
        make_envelope(message_id="ZELATOR-2026-12-02-a71f36b9-54b0-48a1-a6ac-5b956e0750e2")


def test_verdict_prohibited_on_non_verdict_packet():
    with pytest.raises(EnvelopeInvalid):
        make_envelope(verdict="PASS")


def test_verdict_packet_requires_verdict_field():
    with pytest.raises(EnvelopeInvalid):
        make_envelope(task_type="VERDICT", author="Zelator", addressee="Muse")


def test_component_claim_requires_ref_and_status():
    with pytest.raises(EnvelopeInvalid):
        make_envelope(claim_scope="component", component_status="VERIFIED")
    with pytest.raises(EnvelopeInvalid):
        make_envelope(claim_scope="component", component_ref="src/mqconnect/exchange.py")
    env = make_envelope(
        claim_scope="component",
        component_ref="src/mqconnect/exchange.py — receive pipeline",
        component_status="NEEDS TESTING",
    )
    assert validate_envelope(env).ok


def test_packet_scope_prohibits_component_fields():
    with pytest.raises(EnvelopeInvalid):
        make_envelope(component_ref="src/mqconnect/exchange.py")
    with pytest.raises(EnvelopeInvalid):
        make_envelope(component_status="VERIFIED")


def test_ci_evidence_gate_e04():
    # 'ci' without naming a CI system + inspectable run URL: schema-invalid.
    with pytest.raises(EnvelopeInvalid):
        make_envelope(evidence_class="ci")
    env = make_envelope(
        evidence_class="ci",
        subject="CI verification run 4711 — CI system: mq-ci-runner-1",
        payload_ref="https://ci.mq-ai-connect.local/runs/2026-12-02/build-4711",
    )
    assert validate_envelope(env).ok


def test_semantic_reissue_distinct_id():
    env = make_envelope()
    bad = dict(env, is_reissue=True, supersedes_message_id=env["message_id"])
    result = validate_envelope(bad)
    assert not result.ok
    assert any("reissue-distinct-id" in e for e in result.semantic)
    good = dict(
        env,
        is_reissue=True,
        supersedes_message_id="MUSE-2026-11-28-02c8cce5-ae72-4a95-b59b-1f1c2bf68004",
        message_id=new_message_id("Muse"),
    )
    assert validate_envelope(good).ok


def test_semantic_deployment_naming_e05():
    # An unnamed deployment packet cannot even be constructed through
    # build_envelope (both layers run at construction); validate the
    # raw dict to observe the semantic layer's named rejection.
    base = make_envelope()
    env = dict(base, evidence_class="deployment")
    result = validate_envelope(env)
    assert not result.ok
    assert any("deployment-naming" in e for e in result.semantic)
    with pytest.raises(EnvelopeInvalid):
        make_envelope(evidence_class="deployment")
    named = make_envelope(
        evidence_class="deployment",
        subject="Deploy verification — environment: local-test · revision: abc1234",
    )
    assert validate_envelope(named).ok


def test_reference_validator_suite_passes_on_copied_artifacts():
    """The adopted Rev5 reference validator (copy in reference/rev5/)
    must still run its full 47-case suite clean in its new home."""
    validator = REPO / "reference" / "rev5" / "validate_envelope-DRAFT-REV5.py"
    proc = subprocess.run(
        [sys.executable, str(validator)],
        capture_output=True, text=True, cwd="/tmp",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "47/47" in proc.stdout
    assert str(SCHEMA_PATH).endswith("DRAFT-REV5.json")
