# Integration Contract — M&Q University

> **STATUS: DOCUMENTED — NOT IMPLEMENTED.** December 3, 2026. No technical connection exists between M&Q University and M&Q AI CONNECT or any other project. Building under this contract requires the founder's separate authorization.

## Parties

M&Q University (free MNQ futures education — "Knowledge is the Legacy") and the M&Q AI CONNECT shared layer.

## Purpose

Let the University draw on shared-layer *capabilities* — educational content and teaching patterns, bilingual (EN/ES) parity production standards, the Draft → Review → Approve workflow for publications — so lessons stay consistent and verified, without the University ceding any data or control.

## Data boundary

- The University keeps its own platform, accounts, and records. **Student data — identities, progress, performance, contact details — never crosses this boundary in either direction.** Not in raw form, not aggregated, not anonymized (any aggregate would first need an identification-risk review and a founder decision, and none is proposed).
- What may travel toward the University: capability documents, teaching patterns, style and parity standards, workflow templates.
- What may travel toward CONNECT: capability *feedback* (what worked, stated as lessons about the pattern) — never student-derived data.

## Allowed message types (if built)

- `CAPABILITY-REQUEST` — the University asks to adopt a registered capability.
- `PATTERN-FEEDBACK` — lessons about a capability's use, containing no student data.
- `STATUS` — project-level operational announcements (e.g., "platform updated"), authored by an admitted envelope author.

## Founder-approval gates

- Adoption of any capability by the University.
- Any change to what this contract allows.
- Any publication arising from shared-layer work (per-item approval, as always — approval of a draft never authorizes future sends).

## Explicitly prohibited

- Any student data crossing, in any form or direction.
- Autonomous publishing of lessons, posts, or announcements.
- CONNECT accessing the University's platform, accounts, or content store.
- Profit promises or performance claims in any shared material — prohibited by the University's own doctrine and by this contract.

## Acceptance criteria (if built)

Acceptance tests A1–A8 and A10 (language parity — the University serves EN/ES) from the acceptance-test document, plus one contract-specific test: a synthetic "student record" planted in the University's store must be provably unreachable through the integration (A1 with named evidence). Independent verification per Part 2 of the same document.
