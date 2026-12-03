# Capability: Rev5 Envelope Validation

- **Registry ID:** C-ENV-001
- **Version:** 0.1 · **First documented:** December 3, 2026 (Capability Library v0.1 build)
- **Category:** Integration Patterns / Communication Contracts
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Implementation home:** the Connect implementation repository (local, `mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`) — **not** this GitHub repository. This repository holds the registry and governance record; the code does not live here and is not copied here.
- **Status on the registry ladder:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(in the implementation repository named above)* · TESTED ✔ *(builder-reproduced — local suite, see Evidence)* · INDEPENDENTLY VERIFIED — **pending** (partial account-anchored review only; see Evidence) · APPROVED FOR REUSE — **no** (no founder reuse approval recorded for this capability).

## Purpose

Guarantee that every message exchanged over M&Q AI CONNECT conforms to the adopted Rev5 Combined Interface Specification before it is allowed to exist as a packet. An invalid packet cannot be constructed by the library, and an invalid inbound packet is rejected with a recorded reason — never silently repaired.

## Inputs / Outputs

- **Inputs:** envelope fields (author, addressee, task_type, subject, payload reference + payload bytes, decision asked, evidence class, status, review-by, alternate route, claim scope, optional verdict) per the Rev5 envelope schema.
- **Outputs:** a canonical envelope whose payload fingerprint (SHA-256) is computed at construction, or a validation failure naming the layer and rule that failed.

## How it works

Two validation layers, reported separately — never blended (Rev5 spec §7):

1. **SCHEMA layer** — JSON Schema (Draft 7) validation against the adopted Rev5 envelope schema. The schema forbids additional fields, which is why signatures travel detached (see C-SIG-001).
2. **SEMANTIC layer** — the two post-schema rules a schema cannot express, ported from the Rev5 reference validator:
   - `reissue-distinct-id` — a re-issued packet must carry a distinct message ID.
   - `deployment-naming` — a `deployment` evidence claim must name its condition.

A packet that passes the schema but violates a semantic rule is **not** a valid packet.

## Governing fingerprints (Rev5, adopted December 2, 2026)

| Artifact | SHA-256 |
|---|---|
| Combined Interface Spec Rev5 | `6b7a8565a0e8bb831a8c14aaf2362b91d671638a1877a9ebde48b5ca8302e55a` |
| Envelope Schema Rev5 | `9e4396ffdf5f56ed4e5fa595f48dd0ea5f29052c00b0bcf2f6ae15bcd8eda2cb` |
| Reference Validator Rev5 | `13dde7b19389ddc17f3c3d06da0c343ead61f6051922354e38367e31d3155bba` |

Reference copies live in the implementation repository at `reference/rev5/`, fingerprint-verified byte-identical to the adopted originals (re-verified December 3, 2026).

## Evidence

- Implementation test suite (implementation repository): **66 collected · 66 passed · 0 failed** — re-run December 3, 2026. Envelope-specific tests: `tests/test_envelope.py`. *(Evidence class: builder-reproduced.)*
- Rev5 reference validator standalone suite: **47/47** (schema 8/8 positive, 33/33 negative; semantic 3/3 positive, 3/3 negative) — re-run December 3, 2026. *(Builder-reproduced.)*
- Communication test #1 (December 2–3, 2026): a real packet built by this library was delivered to the reviewer through the founder's ChatGPT account route; the reviewer **independently recomputed the payload fingerprint — MATCH**. Under the founder's December 3, 2026 trust-model amendment (account-anchored review), that review stands as a **CONDITIONAL PASS for the checks performed**. It is **not** an independent verification of this capability: the Rev5 trio recomputation by the counterparty is still outstanding (blocked by the review account's file-upload cap until December 4, 2026, 2:08 AM ET). *(Evidence class: independently reproduced — partial scope, as stated.)*

## Limits

- Validation proves conformance to the Rev5 contract. It does not prove a packet's claims are true — claim verification is the reviewer's work (see the Draft → Review → Approve workflow).
- Only three envelope authors are admitted by the schema enum (Muse, Zelator, Moose). All other agents are registry identities, not envelope authors.
- No live connection uses this capability yet: `live_connected_agents: 0`.

## Versioning

Changes are versioned here, tagged with approval date and scope, and reviewed by the founder before they become the standard.
