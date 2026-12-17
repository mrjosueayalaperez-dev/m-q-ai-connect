"""Live two-way communication test (test #2) — preparation.

Charter §3: after the first communication test is adjudicated, build
the next controlled communication test. This module constructs test
#2 — a real REVIEW-REQUEST packet from Claude to Zelator asking for
independent verification of the Connect build evidence — using the
exchange engine and the Rev5 envelope library, never hand-rolled JSON.

Honesty discipline:

  * The packet is PREPARED only. It is recorded in the exchange with
    status CREATED — the founder relay has not carried it, no response
    exists, and none is claimed. Per charter §3 the live run follows
    the adjudication of communication test #1.
  * The task doubles as the INPUT to acceptance criterion 10
    (independent evaluation). The payload says so, labeled as a
    request — criterion 10 is satisfied only by Zelator's actual
    independent reproduction, if and when he returns it.
  * The SIMULATED counterparty plays no part in test #2.
"""
from __future__ import annotations

from datetime import timedelta

from .envelope import build_envelope, fingerprint_bytes, iso_ts, new_message_id, now_et
from .exchange import Exchange
from .permissions import screen_packet
from .relay import render_packet

TEST2_PAYLOAD_REF = "MQ-AI-CONNECT-TWO-WAY-TEST-TASK-2026-12-02.md"

TEST1_MESSAGE_ID = "MUSE-2026-12-02-a71f36b9-54b0-48a1-a6ac-5b956e0750e2"

# Governing Rev5 fingerprints (adopted Dec 2, 2026; recomputed and
# verified against reference/rev5/ at preparation time).
REV5_FINGERPRINTS = {
    "specification": "6b7a8565a0e8bb831a8c14aaf2362b91d671638a1877a9ebde48b5ca8302e55a",
    "schema": "9e4396ffdf5f56ed4e5fa595f48dd0ea5f29052c00b0bcf2f6ae15bcd8eda2cb",
    "validator": "13dde7b19389ddc17f3c3d06da0c343ead61f6051922354e38367e31d3155bba",
}

# The build evidence report AS ISSUED at build completion. The working
# copy in the founder archive receives a later addendum documenting
# this test's preparation, so its hash changes; the as-issued copy
# (preserved byte-identical in the founder archive) governs.
BUILD_EVIDENCE_AS_ISSUED_REF = "MQ-AI-CONNECT-BUILD-EVIDENCE-2026-12-02-AS-ISSUED.md"
BUILD_EVIDENCE_AS_ISSUED_SHA256 = (
    "868a4ecae4f7c4fbd220b7e200b4746a3e3454117cb6552916d30027f1b9c0d1"
)
BUILD_COMMIT = "8d786bb24cee4daac6c67fbf9f4611e45cb7cfda"
BUILD_BRANCH = "feature/two-way-communication-2026-12-02"


def build_test2_payload(message_id: str) -> bytes:
    """The task document Zelator receives — including the exact return
    instructions the receive machinery enforces."""
    text = f"""# M&Q AI CONNECT — Two-Way Communication Test (Test #2): Task for Zelator

- **Date prepared:** December 2, 2026
- **From:** Muse (builder) · **To:** Zelator (independent reviewer)
- **This packet's message_id:** `{message_id}` — the originating message your return must reference.
- **Governs:** Founder Directive, M&Q AI CONNECT (Dec 2, 2026), section 3 — after the first communication test is adjudicated, build the next controlled communication test.
- **Status of this packet:** PREPARED, NOT SENT. It is recorded in the Connect exchange with status CREATED. The founder relay carries it only after communication test #1 (message `{TEST1_MESSAGE_ID}`) has been adjudicated. No response to this packet exists, and none is claimed.
- **What this is:** a request for independent verification of the Connect build evidence. It is the INPUT to acceptance criterion 10 of the founder directive (independent evaluation confirms the results). A request is not a result: criterion 10 stands or falls on the verification you actually perform and return, not on this packet.

## Your task

### Step 1 — Verify this packet itself

1. Compute the SHA-256 of this payload: extract the payload text from the relay file (the content between the first horizontal rule after the "## Payload (full text)" heading and the last horizontal rule in the file, normalized to a single trailing newline, UTF-8) and hash it. It must equal the envelope's `payload_sha256`. (A fingerprint match proves integrity only — never correctness, never authorship.)
2. Check the envelope against Rev5 specification sections 2/3: all required fields present; `task_type` = `REVIEW-REQUEST`; `claim_scope` = `packet`; NO `verdict` field (verdict hygiene — a verdict field belongs only on a VERDICT packet); `message_id` in the `MUSE-YYYY-MM-DD-[UUID]` form and consistent with `author`.

### Step 2 — Recompute the governing Rev5 fingerprints

The founder will relay the three adopted Rev5 artifacts (or you may inspect the fingerprint-verified copies in the repository at `reference/rev5/`). Recompute each SHA-256 yourself. Expected:

- Specification: `{REV5_FINGERPRINTS["specification"]}`
- Schema: `{REV5_FINGERPRINTS["schema"]}`
- Validator: `{REV5_FINGERPRINTS["validator"]}`

### Step 3 — Recompute the build evidence report fingerprint

The founder will relay the build evidence report AS ISSUED at build completion: file `{BUILD_EVIDENCE_AS_ISSUED_REF}`. Its SHA-256 must equal:

`{BUILD_EVIDENCE_AS_ISSUED_SHA256}`

Caution: the working copy of the report in the founder archive (`MQ-AI-CONNECT-BUILD-EVIDENCE-2026-12-02.md`) receives a later addendum documenting the preparation of this very test, so the working copy's hash will NOT match. The as-issued file governs. If the file you receive hashes to anything else, say so in your verdict and state the value you computed.

### Step 4 — Inspect the build and its test evidence

- Repository: `mq-ai-connect` in the founder's workspace; branch `{BUILD_BRANCH}`; build commit `{BUILD_COMMIT}`.
- Test suite at the build commit: 39 tests, all passing, reproducible with: `~/.venvs/connect/bin/python -m pytest tests/ -q` (run from the repository root). The adopted Rev5 reference validator, run standalone against the repository copies, passes 47/47 cases. (Preparing this test added its own tests; the evidence report's addendum records the current counts.)
- Re-run what you can yourself; inspect the rest in the evidence report. Label each item in your verdict by its true evidence class: what you personally recomputed or re-ran is `independently-reproduced`; anything you took from the builder's reports remains `builder-reported` / `builder-reproduced`, labeled as such. Do not upgrade a claim's class beyond what you did.

## How to return your verdict (the receive machinery enforces this)

Return exactly ONE VERDICT packet, as a single relay file the founder carries back, in this exact format:

1. First line: `# M&Q AI CONNECT — Packet (founder relay)`
2. A line stating the origin reference: `**In reply to:** `{message_id}`` — the Rev5 envelope carries no reply field; the reference travels with the packet, and the exchange REQUIRES the origin reference for a VERDICT. Also name the originating message_id in the first section of your payload.
3. A fenced json block (triple backtick, language `json`) containing your envelope (fields below).
4. A `## Payload fingerprint` section naming your payload file and its SHA-256.
5. A `## Payload (full text)` heading, then a `---` rule, then your payload text (your verification report), then a closing `---` rule. Your `payload_sha256` is the SHA-256 of exactly that text, UTF-8, normalized to a single trailing newline.

Your envelope must satisfy:

- `author`: `Zelator` · `addressee`: `Muse` · `task_type`: `VERDICT`
- `verdict`: present, exactly one value from the section 3 vocabulary — `PASS` / `CONDITIONAL PASS` / `FAIL` / `NOT REVIEWABLE` — and a `verdict` field appears ONLY on this VERDICT packet.
- `message_id`: new and unique, in the form `ZELATOR-YYYY-MM-DD-[UUID]`.
- `timestamp`: ISO 8601 with timezone offset.
- `subject`: naming this review. · `payload_ref`: the file name of your payload report.
- `payload_sha256`: as defined above. · `decision_asked`: `NONE`.
- `evidence_class`: chosen honestly per claim (see Step 4). · `status`: a value from the charter status ladder (for example `LOCALLY TESTED`). · `review_by`: an ISO 8601 time. · `claim_scope`: `packet` (and therefore NO `component_ref`). · `alternate_route`: one sentence describing re-issue under a new message_id.

What happens on receipt: the packet is parsed, validated at both layers (schema, then semantic rules), fingerprint-checked, screened against the spec section 6 boundary (no credential or secret values may travel in any packet — include none), and authorization-checked (registered author; verdict discipline: a reviewer may not verdict their own work). It is then recorded in the exchange as RECEIVED and VALIDATED and appended to the hash-chained audit log. Duplicate, malformed, stale, unauthorized, or fingerprint-mismatched packets are rejected, and the rejection is recorded with its reasons. If your packet is rejected, the recorded reasons will be reported back through the founder.

## Boundaries

- This test authorizes nothing beyond itself: no implementation changes, no deployment, no merge. No live connection is claimed or created by it. The founder relay is the transport; no direct automated channel exists or is claimed.
- Report any mismatch, ambiguity, or unsupported claim you find — including in this packet. A FAIL or NOT REVIEWABLE with reasons is a valid and useful outcome.
"""
    return text.encode("utf-8")


def build_test2_envelope(
    message_id: str | None = None,
    *,
    timestamp: str | None = None,
    review_by: str | None = None,
) -> tuple[dict, bytes]:
    """Construct the test #2 envelope + payload with the Rev5 library.

    The message ID is fixed BEFORE the payload is composed, because
    the payload names its own originating message — the reference
    Zelator's return must carry.
    """
    mid = message_id or new_message_id("Muse")
    payload = build_test2_payload(mid)
    envelope = build_envelope(
        author="Muse",
        addressee="Zelator",
        task_type="REVIEW-REQUEST",
        subject=(
            "Two-way communication test #2 (charter section 3) — independent "
            "verification of the M&Q AI CONNECT build evidence; input to "
            "acceptance criterion 10"
        ),
        payload_ref=TEST2_PAYLOAD_REF,
        payload_bytes=payload,
        decision_asked=(
            "Independently verify the build evidence listed in the payload "
            "and return exactly ONE VERDICT packet referencing this message; "
            "full return instructions are in the payload."
        ),
        evidence_class="builder-reproduced",
        status="LOCALLY TESTED",
        review_by=review_by or iso_ts(now_et() + timedelta(days=7)),
        alternate_route=(
            "If this relay file does not arrive intact, the envelope and the "
            "payload fingerprint can be re-sent as plain text in chat; the "
            "packet can be re-issued under a new message_id from the "
            "founder-owned workspace archive (workspace/your_files/)."
        ),
        claim_scope="packet",
        timestamp=timestamp,
        message_id=mid,
    )
    return envelope, payload


def prepare_two_way_test(exchange: Exchange) -> dict:
    """Construct test #2 and record it in the exchange as CREATED —
    prepared, not sent. The founder relay has not carried it.

    Raises on any validation, fingerprint, duplicate, or §6 boundary
    problem — a packet that cannot be recorded cleanly is never
    prepared.
    """
    envelope, payload = build_test2_envelope()
    hits = screen_packet(envelope, payload)
    if hits:
        names = sorted({h.pattern for h in hits})
        raise ValueError("§6 boundary screen failed on test #2 packet: " + ", ".join(names))
    if fingerprint_bytes(payload) != envelope["payload_sha256"]:
        raise ValueError("test #2 payload fingerprint mismatch at preparation")
    return exchange.create_message(envelope, payload_bytes=payload)


def render_test2_packet(exchange: Exchange, message_id: str) -> str:
    """Render the founder-relay packet file for the prepared test #2
    message, from the exchange's own stored envelope + payload."""
    record = exchange.get(message_id)
    payload = exchange.payload_bytes(message_id)
    return render_packet(record["envelope"], payload, simulated=False)
