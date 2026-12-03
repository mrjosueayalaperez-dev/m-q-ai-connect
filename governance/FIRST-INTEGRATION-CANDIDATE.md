# First Practical Integration Candidate

> **STATUS: PROPOSED — DOCUMENTED December 3, 2026** under the founder's Two-Project Completion Order. Nothing here is built. Building it requires the founder's separate authorization, and completion is judged by the acceptance tests in [INTEGRATION-ACCEPTANCE-TESTS.md](INTEGRATION-ACCEPTANCE-TESTS.md).

## The candidate

**A one-way, read-only project-status announcement exchange between MNQ Scalp Stacks and the CONNECT layer**: the trading dashboard's already-public status summary (automation paused/kill-switch state, receiver state, session counts — the same fields its public status endpoint already exposes to anyone) is periodically rendered as a Rev5 STATUS packet, screened by the §6 screen, signed by Muse, and recorded in the CONNECT exchange and audit log, where the hosted CONNECT dashboard displays it alongside the agent registry.

In plain terms: CONNECT learns to *say*, verifiably, "the dashboard reports itself paused, flat, and healthy" — and nothing more.

## Why this one

- **Lowest possible data risk.** The payload is information the dashboard already publishes publicly. No user data, no journal contents, no credentials, no project-private records — the §6 screen still runs, as rehearsal and as proof.
- **Real usefulness.** The founder's recurring operational question is "what state is the system in?" A signed, audited, timestamped status record in one place answers it with evidence instead of recollection, and it exercises the full CONNECT machinery (envelope, screen, signature, audit, registry, dashboard) end-to-end on a payload that cannot hurt anyone.
- **It respects the blueprint's own first-proof logic** (Blueprint §7 chose the already-proven, boundary-clear pattern first) while being a genuine *technical* exchange — the thing Proof of Architecture #001 deliberately was not.
- **Reversible by construction.** Stop generating packets and nothing anywhere changes; both systems run exactly as before (acceptance test A7 is nearly free).

## What it is not

- Not a control channel: no packet can pause, resume, approve, or configure anything on the dashboard. Read-only means read-only in both directions.
- Not agent-to-agent live connection: the author is Muse; `live_connected_agents` stays 0 until a second agent holds an ISSUED key and exchanges over a real transport.
- Not a precedent for private data: any future candidate carrying non-public content needs its own contract, identification-risk review where applicable, and founder authorization.

## Implementation steps (when authorized)

1. Founder authorizes this candidate and its contract ([integrations/mnq-scalp-stacks.md](../integrations/mnq-scalp-stacks.md)) in his own words.
2. Add a status-packet builder to the Connect implementation: reads the dashboard's public status endpoint, extracts only the whitelisted fields named in the contract, builds the Rev5 envelope via the library (never hand-rolled JSON), screens it, signs it with Muse's key, records it in the exchange + audit log.
3. Extend the hosted dashboard snapshot generation to include the latest status packet; redeploy the snapshot by the established route (rebuild → upload → reload; never upload key material).
4. Run acceptance tests A1–A8 (A9/A10 not applicable — no aggregate personal content, no user-facing language surface; record the non-applicability explicitly).
5. Independent verification per the acceptance-test document, Part 2 — including the verifier's own recomputation of the packet fingerprint from the live endpoint data.
6. Record the outcome in the Integration Registry with evidence classes labeled; statuses move only as far as the evidence carries them.

## Dependencies

- The Connect implementation (built, locally tested — C-ENV-001, C-SIG-001, C-AUD-001, C-REG-001, C-SCR-001).
- The dashboard's public status endpoint (live on Render; fields verified December 3, 2026).
- A scheduled or manual trigger for packet generation (a founder-visible cadence; no silent background autonomy — each run is logged).
- Founder authorization (step 1) and, for the registry's status change, founder approval of the recorded evidence.

## Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Scope creep — "just add one control" | Medium | The contract's prohibited list is explicit; any control capability is a new contract and a new founder decision. |
| Status fields drifting to include sensitive detail | Low | Field whitelist in the contract; §6 screen on every packet; A2 negative test. |
| A stale status presented as live | Low | Every packet carries its timestamp and the endpoint's own state; the dashboard displays the packet age. Stale is labeled stale (the exchange already rejects packets past review-by). |
| Misreading this as "the projects are connected" | Medium | Registry wording fixed in advance: this is a one-way public-status announcement, recorded as such; `live_connected_agents` remains 0. |

## Completion criteria

- Contract authorized by the founder; implementation merged by the founder.
- Acceptance tests A1–A8 passed with evidence recorded; A9/A10 recorded not-applicable with reasons.
- Independent verification verdict recorded (Part 2 standard), scope stated in the same sentence as the verdict.
- Integration Registry entry updated with: what is shared, what is explicitly not shared, evidence by class, last-review date — and no status word beyond what the evidence supports.
