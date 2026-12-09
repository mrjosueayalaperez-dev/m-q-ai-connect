# Integration Contract — MNQ Scalp Stacks

> **STATUS: DOCUMENTED — NOT IMPLEMENTED.** December 3, 2026. No technical connection exists between MNQ Scalp Stacks and M&Q AI CONNECT. This contract defines the terms of the recommended first integration candidate ([../governance/FIRST-INTEGRATION-CANDIDATE.md](../governance/FIRST-INTEGRATION-CANDIDATE.md)): a one-way, read-only public-status announcement. Building it requires the founder's separate authorization.

## Parties

MNQ Scalp Stacks (the trading dashboard and education operation — paper/simulated only; live execution is not authorized at any stage) and the M&Q AI CONNECT shared layer.

## Purpose

Let CONNECT carry a verifiable, signed record of the dashboard's *already-public* operational status — so "what state is the system in?" is answered by evidence (a timestamped, fingerprinted, audited packet) rather than by recollection — while the dashboard's trading machinery, journal, and data remain entirely its own.

## Data boundary

- The dashboard keeps its own backend, databases, journal, and operator controls. **CONNECT never receives journal contents, trade records, signals, or operator credentials, and never gains any write path to the dashboard.**
- What may travel toward CONNECT: only the whitelisted public status fields the dashboard already exposes on its public status surface — automation paused state, kill-switch state, position flat/qty summary, receiver state, record counts, risk-approval status word, deployment commit. The whitelist is part of this contract; adding a field is a contract change and a founder decision.
- What may travel toward the dashboard: **nothing.** This contract is one-way.

## Allowed message types (if built)

- `STATUS` — a Rev5 STATUS packet authored by Muse carrying the whitelisted fields, screened (C-SCR-001), signed (C-SIG-001), and audited (C-AUD-001).

No other type is admitted. In particular there is no `COMMAND`, `APPROVAL`, or `CONFIG` type, and none may be improvised.

## Founder-approval gates

- Authorizing the build (this contract + the candidate document).
- Any change to the field whitelist.
- The dashboard's own gates are untouched by this contract: operational risk approvals, session arming, and deployments keep their existing founder-approval requirements in the trading workstream. A CONNECT status packet never substitutes for any of them.

## Explicitly prohibited

- Any control flow toward the dashboard: pause, resume, approve, configure, deploy. Read-only means read-only in both directions.
- Any live-trading instruction or enablement — prohibited by the Rev5 §6 boundary itself, not merely by this contract.
- Carrying webhook secrets, operator keys, or any credential value (names may travel; values never do — C-SCR-001 enforces mechanically, review enforces in judgment).
- Presenting a status packet as certification of the dashboard. A packet proves the dashboard *reported* a state at a time; operational certification is a separate, higher claim with its own evidence.

## Acceptance criteria (if built)

Acceptance tests A1–A8 from the acceptance-test document (A9/A10 not applicable — no personal or aggregate content, no user-facing language surface; record the non-applicability explicitly), plus two contract-specific tests: (1) a packet built from a doctored status response containing a secret-shaped test string is stopped by the §6 screen; (2) with packet generation running, the dashboard's operator surface shows no inbound calls attributable to CONNECT over the observation window (one-way proof). Independent verification per Part 2, including the verifier's own recomputation of a packet fingerprint from the live public status data.
