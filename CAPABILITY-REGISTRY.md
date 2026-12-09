# M&Q AI CONNECT — Capability Registry

> **STATUS: ADOPTED FRAMEWORK.** Blueprint v1.0 was adopted by the founder on October 31, 2026 (CHANGE-REPORT-2026-10-31.md, Addendum 2). Registration records that a capability is *documented with evidence*; reuse approvals are recorded per entry, below.
>
> **UPDATE — December 3, 2026 (Capability Library v0.1):** under the founder's Two-Project Completion Order, five further capabilities were documented and registered (C-ENV-001, C-SIG-001, C-AUD-001, C-REG-001, C-SCR-001), each grounded in the Connect implementation built December 2, 2026. Their implementation home is the local Connect implementation repository — **not** this GitHub repository — and each entry says so. Their evidence is labeled by class and none is marked INDEPENDENTLY VERIFIED or APPROVED FOR REUSE, because neither has happened.

The registry of shared capabilities. **Inventory rule (Blueprint §4):** nothing enters this library until it has been used successfully in at least one project and reviewed under the verification standard. Every entry carries: a named **owner**, its **approved consumers**, its **evidence**, and its **last-verification date**.

**Maturity ladder** (Blueprint §3, as amended): DOCUMENTED → IMPLEMENTED → TESTED → INDEPENDENTLY VERIFIED → APPROVED FOR REUSE. Evidence is labeled by class: *founder-reported* is never presented as *independently verified*.

---

## Documented capabilities

### C-LDW-001 — Verified Local-Data Workflow
- **Document:** [capabilities/verified-local-data-workflow.md](capabilities/verified-local-data-workflow.md)
- **Version:** 1.0 · **First documented:** October 31, 2026
- **Category:** Local / Community Patterns
- **Owner:** Muse (documenting agent — steward of this library draft). Approver of record for any status change: the Founder.
- **Proven in:** Community Bridge (the pattern's first and only use so far).
- **Approved consumers:** Approved for reuse by any M&Q project under the adopted blueprint (October 31, 2026) — each adopter collects and owns its own data, inside its own boundary. Community Bridge is the source project, not a consumer. **Phase 1 reuse in progress:** One-Minute Page — candidate built and agent-verified October 31, 2026 (owner-confirmed date-stamp + provenance on the generated page); founder phone test pending; not yet counted as an adoption.
- **Scope:** Any M&Q project publishing local service information — the pattern only. Each project's data is its own and never crosses.
- **Boundary:** Procedure and standards documented here. Datasets, listings, and provenance records never shared.
- **Evidence:**
  - Community Bridge dataset: 9 entries shipped with fetched authoritative sources, stamped "Verified 2026-10-23"; 7 candidates documented UNVERIFIED — EXCLUDED with reasons. *(Agent-verified: build record and provenance file.)*
  - Build checks 82/82 passed; release audit passed. *(Agent-verified.)*
  - Launched October 30, 2026; live bytes re-verified byte-identical to the audited build on October 30 and 31, 2026. *(Agent-verified.)*
  - Founder phone test passed in English and Spanish (typed + voice). *(**Founder-reported** — the founder's own attestation; not independent verification.)*
- **Last verification date:** October 31, 2026 (byte-identity re-check).
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(within Community Bridge only — the product implements the pattern; no cross-project implementation exists)* · TESTED ✔ *(founder-reported)* · INDEPENDENTLY VERIFIED — **pending** (independent verification of the Community Bridge evidence is still outstanding; adoption does not change an evidence class) · APPROVED FOR REUSE ✔ — **approved October 31, 2026**, under the founder's adoption of Blueprint v1.0, which designates this workflow as the first proof. Reuse means another project follows the documented pattern with its own data; it never moves a dataset.

---

## Capability Library v0.1 — the Connect implementation capabilities (registered December 3, 2026)

These five are the machinery of CONNECT itself, built December 2, 2026 in the local Connect implementation repository (`mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`) and exercised by its test suite (**66 collected · 66 passed · 0 failed**, re-run December 3, 2026 — *builder-reproduced* evidence). They are registered here so the library tells the whole truth about what exists; their code does not live in this repository and is not copied into it.

### C-ENV-001 — Rev5 Envelope Validation
- **Document:** [capabilities/rev5-envelope-validation.md](capabilities/rev5-envelope-validation.md)
- **Version:** 0.1 · **First documented:** December 3, 2026
- **Category:** Integration Patterns / Communication Contracts
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Proven in:** the CONNECT exchange itself (communication tests #1 and #2 were built by this library).
- **Approved consumers:** **None approved for reuse.** Current use is by the CONNECT implementation itself.
- **Scope:** Construction and validation of Rev5 envelopes — schema layer (Draft 7) plus the two semantic rules (`reissue-distinct-id`, `deployment-naming`). Governing fingerprints: spec `6b7a8565…`, schema `9e4396ff…`, validator `13dde7b1…` (full values in the capability document).
- **Boundary:** Validation proves contract conformance, never the truth of a packet's claims.
- **Evidence:**
  - Implementation suite 66/66 passed, December 3, 2026, incl. `tests/test_envelope.py`. *(Builder-reproduced.)*
  - Rev5 reference validator standalone suite 47/47, December 3, 2026. *(Builder-reproduced.)*
  - Test #1: the account-anchored reviewer independently recomputed the packet's payload fingerprint — MATCH; CONDITIONAL PASS for the checks performed (founder trust-model amendment, December 3, 2026). Rev5 trio recomputation by the counterparty still outstanding. *(Independently reproduced — partial scope, as stated.)*
- **Last verification date:** December 3, 2026 (suite re-run + reference-copy fingerprint re-verification).
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(implementation repository)* · TESTED ✔ *(builder-reproduced)* · INDEPENDENTLY VERIFIED — **pending** (partial review only) · APPROVED FOR REUSE — **no**.

### C-SIG-001 — Signed Packet Exchange
- **Document:** [capabilities/signed-packet-exchange.md](capabilities/signed-packet-exchange.md)
- **Version:** 0.1 · **First documented:** December 3, 2026
- **Category:** Integration Patterns / Communication Contracts
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Proven in:** the CONNECT exchange's local test runs (no live counterparty exchange exists).
- **Approved consumers:** **None approved for reuse.**
- **Scope:** Detached Ed25519 signatures (RFC 8032), authentication-before-authorization, recorded rejections, signed delivery receipts, bounded retry with DEAD-LETTER.
- **Boundary:** Private keys never enter any repository (operator key store only, mode 0600). A signature proves key possession, not correctness.
- **Evidence:**
  - Implementation suite 66/66 passed, December 3, 2026, incl. `tests/test_authenticated.py`, `tests/test_exchange.py`, `tests/test_twoway.py`, `tests/test_relay.py` — forged packets rejected; receipts verified across instances. *(Builder-reproduced.)*
  - Muse's public key issued, fingerprint `8126a2cbf63a9b224c7ec68f834d540faf184e5e3fe387769b5c8782c26d57f0`; reviewer independently matched the fingerprint and signature shape, December 3, 2026 (signature itself not cryptographically verified by the reviewer). *(Independently reproduced — partial scope.)*
- **Last verification date:** December 3, 2026.
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(implementation repository)* · TESTED ✔ *(builder-reproduced)* · INDEPENDENTLY VERIFIED — **pending** (no counterparty key exists; Zelator UNISSUED; `live_connected_agents: 0`) · APPROVED FOR REUSE — **no**.

### C-AUD-001 — Hash-Chained Audit Log
- **Document:** [capabilities/hash-chained-audit-log.md](capabilities/hash-chained-audit-log.md)
- **Version:** 0.1 · **First documented:** December 3, 2026
- **Category:** Workflow Templates / Audit
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Proven in:** the CONNECT exchange; a sibling implementation serves the M&Q CRM in this repository (hash-chained audit of login/bootstrap actions — see PR #6).
- **Approved consumers:** **None approved for reuse** (the CRM's use predates this registration and stands on its own record).
- **Scope:** Append-only JSONL hash chain; tamper-evident (not tamper-proof); verification names the exact record where a chain breaks.
- **Boundary:** Events outside the system are documented in reports, never backfilled into the chain.
- **Evidence:**
  - Implementation suite 66/66 passed, December 3, 2026, incl. `tests/test_audit.py` (tamper + deletion detected). *(Builder-reproduced.)*
  - Hosted CONNECT dashboard shows its snapshot chain VERIFIED (1 record), December 3, 2026. *(Agent-verified live check.)*
- **Last verification date:** December 3, 2026.
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ · TESTED ✔ *(builder-reproduced)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

### C-REG-001 — Agent Registry and Signing Identity
- **Document:** [capabilities/agent-registry-and-identity.md](capabilities/agent-registry-and-identity.md) · Architecture: [governance/AGENT-ARCHITECTURE.md](governance/AGENT-ARCHITECTURE.md)
- **Version:** 0.1 · **First documented:** December 3, 2026
- **Category:** Knowledge & Instruction Sets / Governance
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Proven in:** the CONNECT registry itself — 15 agents, 3 teams (roster of record: the Command Dashboard registration of November 18, 2026).
- **Approved consumers:** **None approved for reuse.**
- **Scope:** Roster, roles, least-privilege project scopes, the status ladder enforced in code (no skipped rungs, no self-verdicts), signing-key issuance with delivery-channel evidence.
- **Boundary:** The registry grants neither connectivity nor authority; founder-gated actions require recorded founder approvals.
- **Evidence:**
  - Implementation suite 66/66 passed, December 3, 2026, incl. `tests/test_registry.py` and `tests/test_permissions.py`. *(Builder-reproduced.)*
  - Current state: 1 key ISSUED (Muse), 14 UNISSUED; Muse LOCALLY TESTED, all others REGISTERED; `live_connected_agents: 0`. Hosted dashboard `/connect/agents` shows the same, verified live December 3, 2026. *(Agent-verified.)*
- **Last verification date:** December 3, 2026.
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(implementation repository)* · TESTED ✔ *(builder-reproduced)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

### C-SCR-001 — Secret Boundary Screen (§6 Screen)
- **Document:** [capabilities/secret-boundary-screen.md](capabilities/secret-boundary-screen.md)
- **Version:** 0.1 · **First documented:** December 3, 2026
- **Category:** Integration Patterns / Security
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Proven in:** the CONNECT exchange — runs at packet creation and receipt; both real test packets screened clean.
- **Approved consumers:** **None approved for reuse.**
- **Scope:** Mechanical detection of secret-shaped content (credential URIs, key shapes, credential assignments, protected names `MONGO_URL`/`DB_NAME` with values, Luhn-checked card numbers). Findings name patterns only; excerpts masked.
- **Boundary:** A clean screen proves no *known secret shape* was present — never that a packet is safe. Human review remains mandatory.
- **Evidence:**
  - Implementation suite 66/66 passed, December 3, 2026, incl. screen tests in `tests/test_permissions.py`. *(Builder-reproduced.)*
- **Last verification date:** December 3, 2026.
- **Maturity:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(implementation repository)* · TESTED ✔ *(builder-reproduced)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

---

## Emerging capabilities (not yet registered)

Formalization continues one at a time, under the inventory rule. These are in real use across the ecosystem; they enter the registry only after the inventory rule is applied to each, with owner, consumers, evidence, and last-verification date recorded:

- **Bilingual voice/typed local-answer pattern** — ask by voice or text in English or Spanish; answer with a real place, address, and directions (in use in Community Bridge).
- **Bilingual (EN/ES) parity production** — every figure, label, and readout in the student's language (M&Q University standard).
- **Launch pipeline** — the verified multi-channel publication sequence (prepare → founder per-item approval → publish → verify no duplicates), used at the University and Community Bridge launches, October 30, 2026.
- **Educational content & teaching patterns** — lesson structure, animated instructor standard, simulator contracts (M&Q University).
- **Meal-planning engine pattern** — budget/headcount/allergy-aware planning with honest connected/not-connected labeling (Plates for Hope).
- **Governed drafting from founder-approved knowledge** — consistent drafting against approved materials, doctrine, and style (MOOSE workflow).

*Moved out of this list December 3, 2026:* the **Draft → Review → Approve workflow** is no longer "emerging" — it is formalized as a governance standard at [governance/DRAFT-REVIEW-APPROVE-WORKFLOW.md](governance/DRAFT-REVIEW-APPROVE-WORKFLOW.md). It is a workflow the ecosystem *follows*, governed rather than consumed as a capability, and is recorded there so it is not double-counted here.

## Registry discipline

- Entries are added only with a version and a documentation date; status changes (especially APPROVED FOR REUSE) require the founder's explicit approval.
- A capability's scope can be narrowed at any time; widening it is a new founder decision.
- Sensitive-domain capabilities (medical, financial, crisis, or other regulated information — voice agents included) require specialized security, consent, and regulatory review before they may be listed here. They are never plug-and-play.
- CONNECT has no autonomous powers: it cannot publish, spend money, access project databases, change project doctrine, or execute trades.
