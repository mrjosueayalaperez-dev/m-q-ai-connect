# Capability: Hash-Chained Audit Log

- **Registry ID:** C-AUD-001
- **Version:** 0.1 · **First documented:** December 3, 2026 (Capability Library v0.1 build)
- **Category:** Workflow Templates / Audit
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Implementation home:** the Connect implementation repository (local, `mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`, module `src/mqconnect/audit.py`) — **not** this GitHub repository. The same pattern also serves the M&Q CRM in this repository (its login/bootstrap actions are recorded in a hash-chained audit log — see PR #6).
- **Status on the registry ladder:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(in the implementation repository; a sibling implementation serves the CRM)* · TESTED ✔ *(builder-reproduced — local suite, including tamper and deletion cases)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

## Purpose

Give every CONNECT exchange an append-only record that can answer the blueprint's audit question — *"show me the exact boundary and the evidence it was respected"* — and that reveals, rather than hides, any later alteration.

## Inputs / Outputs

- **Inputs:** audit events (packet created/sent/received/validated/rejected, delivery failures, approval grants, status transitions) as canonical JSON records.
- **Outputs:** an append-only JSONL chain in which every record carries the SHA-256 hash of the previous record, and a verification function that reports **VERIFIED** or names the exact record where the chain breaks.

## How it works

- Each record's hash is computed over its canonical content plus the previous record's hash (genesis hash = 64 zeros).
- Editing, deleting, or reordering any record breaks the chain at that point; verification reports exactly where.
- This is tamper-**evident**, not tamper-proof: it proves the record was altered, which is what the audit requirement asks. It does not prevent alteration by someone who controls the storage — that is an operational control, not a property of this capability.

## Evidence

- Implementation suite **66/66 passed** (re-run December 3, 2026), including `tests/test_audit.py`: tampered records detected, deleted records detected, chain verification across instances. *(Builder-reproduced.)*
- The hosted read-only CONNECT dashboard (https://josueayala369.pythonanywhere.com/connect/) displays the live snapshot's chain state as **VERIFIED** — a 1-record chain (test #2's MESSAGE_CREATED) as of December 3, 2026. The hosted dashboard is a viewer of a static snapshot; it cannot sign and does not sync.

## Limits

- The chain proves internal consistency of the log it is given. A log replaced wholesale (with a recomputed chain) is indistinguishable without an external anchor — receipts and founder-held packet files are the external anchors in the current design.
- The log records what the exchange engine saw. Events that never entered the engine (e.g., the December 3 account-route delivery of test #1) are **not** backfilled into it; they are documented in reports instead. Backfilling would falsify timestamps and is prohibited by the workflow.

## Versioning

Changes are versioned here, tagged with approval date and scope, and reviewed by the founder before they become the standard.
