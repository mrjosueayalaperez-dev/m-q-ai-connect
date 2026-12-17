#!/usr/bin/env python3
"""Validation suite for MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV5.json.

REVISION DRAFT (Rev5 draft, Dec 2, 2026) — built on the Rev4 draft,
whose three changes (validator portability; MOOSE- editorial; P-01 /
F-04 / F-AR / X-02 / F-15 test-coverage expansion) are carried over
unchanged. This file is NOT a replacement for the independently
reproduced Round 3 validator (validate_envelope.py, SHA-256 a84f2772…);
that artifact is frozen and untouched, and the Rev4 draft files are
likewise unchanged. This draft is NOT adopted. Changes in this draft,
each traced in REV5-BUILD-NOTE.md in this directory and in the Nov 30,
2026 disposition brief (MQ-AI-CONNECT-E04-E05-DISPOSITION-BRIEF-2026-11-30.md):
  (1) E-04 implemented as a SCHEMA RESTRICTION in the companion Rev5
      draft schema (brief option E-04(i)): an allOf conditional admits
      evidence_class 'ci' only when subject identifies the CI system
      in the stated form 'CI system: <name>' and payload_ref is an
      https URL identifying the independently inspectable run. The
      schema is the changed artifact; this validator gains only the
      proving cases (POS-R5-1, NEG-R5-1..3). All 27 Round 1–3 cases
      and all 13 Rev4 draft cases are carried over unchanged.
  (2) E-05 implemented as a SEMANTIC RULE in this validator (brief
      option E-05(i)): SEMANTIC-RULE: deployment-naming — a packet
      declaring evidence_class 'deployment' must identify the actual
      environment and the deployed revision, in the stated form
      'environment: <name>' and 'revision: <id>' carried in subject
      and/or payload_ref. Proving cases: SEM-POS-3, SEM-NEG-2..3.
      Honest limit (the brief's own): the rule checks that the naming
      is PRESENT in the stated form, not that it is TRUE; truth of the
      naming remains reviewer work.

Two validation layers, reported separately — never blended:

  SCHEMA layer   — python jsonschema Draft7Validator against the envelope
                   schema. Everything draft-07 can express lives here.
  SEMANTIC layer — post-schema rules draft-07 cannot express (spec section 7).
                   Currently two rules:
                     SEMANTIC-RULE: reissue-distinct-id
                     (on a reissue, message_id must NOT equal
                      supersedes_message_id)
                     SEMANTIC-RULE: deployment-naming
                     (Rev5 draft; a 'deployment' packet must name the
                      actual environment and the deployed revision in
                      the stated form, in subject and/or payload_ref)
                   A packet that passes the schema but violates a semantic
                   rule is NOT a valid packet; the validator rejects it and
                   attributes the rejection to the named semantic rule.

Correction rounds Nov 29, 2026 (round 1: Zelator's five conditions;
round 2: component_ref identity + reissue distinct-ID semantic rule;
round 3: component_status prohibited at packet scope — spec section 2
table entry + schema prohibition + NEG-R3-1).
Run: ~/.venvs/dash/bin/python validate_envelope-DRAFT-REV5.py
     (from any working directory; set MQ_CONNECT_SCHEMA_PATH to point at
      a different schema file if needed)
Exit 0 = every case behaved as expected.
"""
import copy
import json
import os
import re
import sys

from jsonschema import Draft7Validator

# Portability (Rev4 draft change 1): resolve the companion schema relative
# to THIS script's location — never a machine-specific absolute path — with
# an environment-variable override for reviewers running the validator
# against an archived schema copy elsewhere.
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEMA_PATH = os.path.join(
    _SCRIPT_DIR, "MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV5.json"
)
SCHEMA_PATH = os.environ.get("MQ_CONNECT_SCHEMA_PATH", DEFAULT_SCHEMA_PATH)

with open(SCHEMA_PATH) as f:
    schema = json.load(f)

# The schema itself must be a valid draft-07 schema.
Draft7Validator.check_schema(schema)
print(f"Schema loaded from: {SCHEMA_PATH}")
print("Schema self-check (Draft7Validator.check_schema): OK")

validator = Draft7Validator(schema)
example = schema["example_packet"]


# ---------------- Semantic layer ----------------
# Rev5 draft (E-05): the deployment naming condition's stated form.
# An environment identifier is the labeled token 'environment: <name>';
# a revision identifier is the labeled token 'revision: <id>'. Either may
# be carried in subject and/or payload_ref (spec section 4, as amended by
# the Rev5 draft change note in section 4 of the draft specification).
_DEPLOYMENT_ENV_RE = re.compile(r"\benvironment\s*:\s*\S+", re.IGNORECASE)
_DEPLOYMENT_REV_RE = re.compile(r"\brevision\s*:\s*\S+", re.IGNORECASE)


def semantic_errors(packet):
    """Post-schema semantic rules (spec section 7). Returns named violations."""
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


# ---------------- Case machinery ----------------
class _Drop:
    pass


DROP = _Drop()

results = []  # (layer, name, expected, ok, detail)


def schema_errors(packet):
    return list(validator.iter_errors(packet))


def expect_schema_valid(name, packet):
    errors = schema_errors(packet)
    ok = not errors
    detail = "" if ok else "; ".join(sorted({e.message for e in errors}))[:200]
    results.append(("SCHEMA", name, "VALID", ok, detail))


def expect_schema_invalid(name, packet):
    errors = schema_errors(packet)
    ok = bool(errors)
    detail = "" if ok else "packet unexpectedly schema-VALID"
    results.append(("SCHEMA", name, "INVALID", ok, detail))


def expect_semantic_valid(name, packet):
    """Packet must pass BOTH layers (schema first, then semantic)."""
    s_errs = schema_errors(packet)
    if s_errs:
        detail = "failed at SCHEMA layer: " + "; ".join(sorted({e.message for e in s_errs}))[:200]
        results.append(("SEMANTIC", name, "VALID", False, detail))
        return
    errs = semantic_errors(packet)
    ok = not errs
    detail = "" if ok else "; ".join(errs)
    results.append(("SEMANTIC", name, "VALID", ok, detail))


def expect_semantic_invalid(name, packet):
    """Two-stage case: packet must PASS the schema and be REJECTED by the
    semantic layer — proving the rule lives where the spec says it lives."""
    s_errs = schema_errors(packet)
    if s_errs:
        detail = (
            "expected schema-PASS but schema rejected: "
            + "; ".join(sorted({e.message for e in s_errs}))[:200]
        )
        results.append(("SEMANTIC", name, "INVALID (two-stage)", False, detail))
        return
    errs = semantic_errors(packet)
    ok = bool(errs)
    detail = "" if ok else "packet passed schema AND semantic layers (unexpectedly fully VALID)"
    if ok:
        detail = "schema PASSED as expected; rejected by " + "; ".join(errs)
    results.append(("SEMANTIC", name, "INVALID (two-stage)", ok, detail))


def mut(**changes):
    p = copy.deepcopy(example)
    for k, v in changes.items():
        if v is DROP:
            p.pop(k, None)
        else:
            p[k] = v
    return p


VERDICT_PACKET = dict(
    author="Zelator",
    addressee="Muse",
    message_id="ZELATOR-2026-11-29-7b1f4c2e-3d5a-4e6b-9c8d-1a2b3c4d5e6f",
    task_type="VERDICT",
)

# ---------------- SCHEMA layer: positive cases ----------------
expect_schema_valid("POS-1 worked example (Correction Round 1 Supplement packet)", example)

expect_schema_valid(
    "POS-2 VERDICT packet, verdict 'CONDITIONAL PASS' (canonical spaced)",
    mut(
        **VERDICT_PACKET,
        verdict="CONDITIONAL PASS",
        evidence_class="independently-reproduced",
        decision_asked="NONE",
        subject="Verdict on combined CONNECT interface specification draft, 2026-11-29",
    ),
)

expect_schema_valid(
    "POS-3 valid reissue (is_reissue + supersedes_message_id)",
    mut(
        message_id="MUSE-2026-11-29-9a8b7c6d-5e4f-4a3b-2c1d-0e9f8a7b6c5d",
        is_reissue=True,
        supersedes_message_id=example["message_id"],
    ),
)

expect_schema_valid(
    "POS-4 component-level claim with component_status 'NEEDS TESTING' and component_ref (round 2)",
    mut(
        claim_scope="component",
        component_status="NEEDS TESTING",
        component_ref="backend/pipeline_ingest.py — ingest adapter exception boundary",
    ),
)

expect_schema_valid(
    "POS-R2-1 [Round 2] component claim WITH component_ref, status 'VERIFIED'",
    mut(
        claim_scope="component",
        component_status="VERIFIED",
        component_ref="backend/tests/test_correction_round1_regressions.py — bridge-isolation group",
    ),
)

# ---------------- SCHEMA layer: negative cases — original rules (10) ----------------
expect_schema_invalid("NEG-O1 missing required field (payload_sha256 dropped)", mut(payload_sha256=DROP))
expect_schema_invalid("NEG-O2 payload_sha256 malformed (not 64 hex)", mut(payload_sha256="abc123"))
expect_schema_invalid("NEG-O3 message_id malformed (no UUID suffix)", mut(message_id="MUSE-2026-11-28-CR1S"))
expect_schema_invalid("NEG-O4 author outside enum ('GPT')", mut(author="GPT"))
expect_schema_invalid("NEG-O5 status outside enum ('DONE')", mut(status="DONE"))
expect_schema_invalid("NEG-O6 evidence_class outside enum ('guessed')", mut(evidence_class="guessed"))
expect_schema_invalid("NEG-O7 VERDICT packet without verdict", mut(**VERDICT_PACKET))
expect_schema_invalid("NEG-O8 timestamp wrong shape ('Nov 28 2026')", mut(timestamp="Nov 28 2026"))
expect_schema_invalid("NEG-O9 additional property ('notes')", mut(notes="extra"))
expect_schema_invalid("NEG-O10 task_type outside enum ('PING')", mut(task_type="PING"))

# ---------------- SCHEMA layer: negative cases — round-1 rules (6) ----------------
expect_schema_invalid("NEG-N1a [Finding 1] hyphenated status 'LOCALLY-TESTED'", mut(status="LOCALLY-TESTED"))
expect_schema_invalid(
    "NEG-N1b [Finding 1] hyphenated verdict 'CONDITIONAL-PASS'",
    mut(**VERDICT_PACKET, verdict="CONDITIONAL-PASS"),
)
expect_schema_invalid(
    "NEG-N2 [Finding 2] claim_scope 'component' without component_status",
    mut(claim_scope="component", component_ref="backend/pipeline_ingest.py — ingest adapter"),
)
expect_schema_invalid(
    "NEG-N3 [Finding 3] is_reissue true without supersedes_message_id",
    mut(is_reissue=True),
)
expect_schema_invalid(
    "NEG-N4 [Finding 4] author Muse with ZELATOR- message_id prefix",
    mut(message_id="ZELATOR-2026-11-28-02c8cce5-ae72-4a95-b59b-1f1c2bf68004"),
)
expect_schema_invalid(
    "NEG-N5 [Finding 5] verdict field on non-VERDICT (EVIDENCE) packet",
    mut(verdict="PASS"),
)

# ---------------- SCHEMA layer: negative cases — round-2 rules (2) ----------------
expect_schema_invalid(
    "NEG-R2-1 [Round 2] component claim MISSING component_ref (component_status present)",
    mut(claim_scope="component", component_status="VERIFIED"),
)
expect_schema_invalid(
    "NEG-R2-2 [Round 2] packet-level claim CARRYING component_ref (prohibited)",
    mut(component_ref="backend/pipeline_ingest.py — ingest adapter"),
)

# ---------------- SCHEMA layer: negative cases — round-3 rules (1) ----------------
expect_schema_invalid(
    "NEG-R3-1 [Round 3] packet-level claim CARRYING component_status (prohibited)",
    mut(component_status="VERIFIED"),
)

# ---------------- SCHEMA layer: Rev4 draft cases — P-01 author/prefix matrix ----------------
# Traceability matrix row P-01: the Moose conditional (allOf[6]) was exercised
# by no test case in either direction, and two mismatch directions were
# untested. (The third mismatch direction — Muse author with ZELATOR- prefix —
# is already covered by NEG-N4 above and is not duplicated.)
MOOSE_ID = "MOOSE-2026-11-29-1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
expect_schema_valid(
    "POS-R4-1 [Rev4 draft · P-01] Moose author with MOOSE- message_id prefix (valid pairing)",
    mut(author="Moose", message_id=MOOSE_ID),
)
expect_schema_invalid(
    "NEG-R4-1 [Rev4 draft · P-01] Moose author with MUSE- message_id prefix",
    mut(author="Moose"),
)
expect_schema_invalid(
    "NEG-R4-2 [Rev4 draft · P-01] Zelator author with MOOSE- message_id prefix",
    mut(author="Zelator", message_id=MOOSE_ID),
)
expect_schema_invalid(
    "NEG-R4-3 [Rev4 draft · P-01] Muse author with MOOSE- message_id prefix",
    mut(message_id=MOOSE_ID),
)

# ---------------- SCHEMA layer: Rev4 draft cases — component_status vocabulary (F-15 / observation 4) ----------------
expect_schema_invalid(
    "NEG-R4-4 [Rev4 draft · F-15] component_status outside enum ('DONE') on a component claim",
    mut(
        claim_scope="component",
        component_status="DONE",
        component_ref="backend/pipeline_ingest.py — ingest adapter",
    ),
)

# ---------------- SCHEMA layer: Rev4 draft cases — addressee enforcement (F-04) ----------------
expect_schema_valid(
    "POS-R4-2 [Rev4 draft · F-04] addressee 'Founder' (enum member exercised)",
    mut(addressee="Founder"),
)
expect_schema_invalid(
    "NEG-R4-5 [Rev4 draft · F-04] addressee outside enum ('Everyone')",
    mut(addressee="Everyone"),
)

# ---------------- SCHEMA layer: Rev4 draft cases — alternate_route enforcement (F-AR) ----------------
expect_schema_invalid(
    "NEG-R4-6 [Rev4 draft · F-AR] alternate_route dropped (required field)",
    mut(alternate_route=DROP),
)
expect_schema_invalid(
    "NEG-R4-7 [Rev4 draft · F-AR] alternate_route empty string (minLength 1)",
    mut(alternate_route=""),
)

# ---------------- SCHEMA layer: Rev4 draft cases — required-field drop-tests (X-02) ----------------
# NEG-O1 already drop-tests payload_sha256; these extend drop coverage to four
# more of the 14 unconditionally required fields.
expect_schema_invalid(
    "NEG-R4-8 [Rev4 draft · X-02] message_id dropped (required field)",
    mut(message_id=DROP),
)
expect_schema_invalid(
    "NEG-R4-9 [Rev4 draft · X-02] timestamp dropped (required field)",
    mut(timestamp=DROP),
)
expect_schema_invalid(
    "NEG-R4-10 [Rev4 draft · X-02] author dropped (required field)",
    mut(author=DROP),
)
expect_schema_invalid(
    "NEG-R4-11 [Rev4 draft · X-02] claim_scope dropped (required field)",
    mut(claim_scope=DROP),
)

# ---------------- SEMANTIC layer cases ----------------
expect_semantic_valid(
    "SEM-POS-1 [Round 2] reissue whose message_id DIFFERS from supersedes_message_id (both layers)",
    mut(
        message_id="MUSE-2026-11-29-9a8b7c6d-5e4f-4a3b-2c1d-0e9f8a7b6c5d",
        is_reissue=True,
        supersedes_message_id=example["message_id"],
    ),
)
expect_semantic_valid(
    "SEM-POS-2 non-reissue packet passes the semantic layer (worked example)",
    example,
)
expect_semantic_invalid(
    "SEM-NEG-1 [Round 2] reissue whose message_id EQUALS supersedes_message_id",
    mut(is_reissue=True, supersedes_message_id=example["message_id"]),
)

# ---------------- SCHEMA layer: Rev5 draft cases — E-04 ci restriction ----------------
# Disposition E-04 (brief option (i), schema restriction): the Rev5 draft
# schema's tenth allOf conditional admits evidence_class 'ci' ONLY when the
# subject identifies the CI system in the stated form 'CI system: <name>'
# AND payload_ref is an https URL identifying the independently inspectable
# run (spec section 4: 'unavailable, not merely unused', until a real,
# inspectable CI system exists).
expect_schema_valid(
    "POS-R5-1 [Rev5 draft · E-04] ci packet satisfying the gate (CI system named in subject; inspectable run URL as payload_ref)",
    mut(
        evidence_class="ci",
        subject="CI verification run 4711 — CI system: mq-ci-runner-1",
        payload_ref="https://ci.mq-ai-connect.local/runs/2026-12-02/build-4711",
    ),
)
expect_schema_invalid(
    "NEG-R5-1 [Rev5 draft · E-04] ci packet with NO CI identification (plain subject, file payload_ref)",
    mut(evidence_class="ci"),
)
expect_schema_invalid(
    "NEG-R5-2 [Rev5 draft · E-04] ci packet naming the CI system but payload_ref NOT an inspectable run URL",
    mut(
        evidence_class="ci",
        subject="CI verification run 4711 — CI system: mq-ci-runner-1",
    ),
)
expect_schema_invalid(
    "NEG-R5-3 [Rev5 draft · E-04] ci packet with an https payload_ref but subject NOT naming the CI system",
    mut(
        evidence_class="ci",
        payload_ref="https://ci.mq-ai-connect.local/runs/2026-12-02/build-4711",
    ),
)

# ---------------- SEMANTIC layer: Rev5 draft cases — E-05 deployment naming ----------------
# Disposition E-05 (brief option (i), validator semantic rule):
# SEMANTIC-RULE: deployment-naming. The two-stage negatives below must PASS
# the schema (the schema deliberately does not enforce naming) and be
# rejected by the semantic layer — proving the rule lives where the brief
# and the draft specification say it lives.
expect_semantic_valid(
    "SEM-POS-3 [Rev5 draft · E-05] deployment packet naming environment AND revision in the stated form (both layers)",
    mut(
        evidence_class="deployment",
        subject="MNQ dashboard backend deploy verification — environment: render-production · revision: 8df2ad0a01b524dd93d509559db5014e10ac1bc6",
    ),
)
expect_semantic_invalid(
    "SEM-NEG-2 [Rev5 draft · E-05] deployment packet naming NEITHER environment nor revision",
    mut(evidence_class="deployment"),
)
expect_semantic_invalid(
    "SEM-NEG-3 [Rev5 draft · E-05] deployment packet naming environment ONLY (revision missing)",
    mut(
        evidence_class="deployment",
        subject="MNQ dashboard backend deploy verification — environment: render-production",
    ),
)

# ---------------- Report (by layer, never blended) ----------------
failures = 0
for layer, name, expected, ok, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] ({layer:8s} expect {expected:18s}) {name}" + (f" -- {detail}" if detail else ""))
    if not ok:
        failures += 1

print()
for layer in ("SCHEMA", "SEMANTIC"):
    lp = [r for r in results if r[0] == layer and r[2] == "VALID"]
    ln = [r for r in results if r[0] == layer and r[2] != "VALID"]
    print(
        f"{layer} layer: positives {sum(1 for r in lp if r[3])}/{len(lp)} validated as expected; "
        f"negatives {sum(1 for r in ln if r[3])}/{len(ln)} rejected as expected"
    )
print(f"TOTAL: {len(results) - failures}/{len(results)} cases behaved as expected")
sys.exit(1 if failures else 0)
