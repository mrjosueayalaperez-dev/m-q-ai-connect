# M&Q AI CONNECT

**Shared Intelligence & Implementation Layer for the M&Q AI Ecosystem**

*We are not building one giant AI that owns all our projects.
We are building an intelligence layer that helps each independent project become stronger.*

---

> **STATUS: ADOPTED — Blueprint v1.0 adopted by the founder, Josue Ayala-Perez, on October 31, 2026**, by his explicit approval given in his own words (adoption record: CHANGE-REPORT-2026-10-31.md, Addendum 2). An earlier commit recorded an adoption prematurely and was corrected the same day; this adoption rests on the founder's explicit statement. Zelator's final consistency check of the last correction had not been returned when adoption was ordered — it is recorded as **waived by founder order, not completed**.
>
> **No technical integration or cross-project connection has been implemented.** This repository contains documentation and registries; adoption authorizes the framework — it does not itself create any connection.
>
> **December 3, 2026 — Completion build (branch `feature/connect-completion-2026-12-03`, founder's Two-Project Completion Order):** Capability Library v0.1 completed (five implementation capabilities registered), the Draft → Review → Approve workflow formalized, the 15-agent architecture documented, integration contracts written for all six projects, acceptance tests and independent-verification requirements defined, and a first integration candidate proposed. All of it is documentation; statuses are stated exactly as far as the evidence carries them. The CONNECT packet machinery itself was built and locally tested in a separate local implementation repository (December 2, 2026) and is cross-referenced, not copied, here.

## What this is

M&Q AI CONNECT is the proposed shared intelligence and implementation layer for the M&Q ecosystem. It would supply reusable AI capabilities, founder-approved knowledge, standard workflows, and verified integration patterns so that each independent project can become stronger without losing its own mission, audience, or data boundaries.

This repository is the layer's public documentation home: the draft founding blueprint, the capability registry, the integration registry, and the versioned capability documents.

## The independent projects it would serve

All six projects are represented in the architecture, each keeping its own data store, auth, users, and operational boundary:

- **M&Q University** — free MNQ futures education. *Knowledge is the legacy.*
- **One-Minute Page** — one-minute creative pages for local shops.
- **Plates for Hope** — community meal coordination.
- **Community Bridge** — bilingual community-resource finder (Fellsmere / Sebastian / Vero Beach, FL).
- **Family Bridge** — bilingual guide for families of detained immigrants.
- **MNQ Scalp Stacks** — trading intelligence and doctrine.

## The rules that do not bend

- Projects remain structurally independent: separate databases, permissions, users, and operational boundaries.
- Sharing happens only at the founder's layer — infrastructure, standards, design, workflows, AI assistance.
- Private user information never crosses project boundaries. The three bridge projects (Plates for Hope, Community Bridge, Family Bridge) remain fully separate in data and operation. No merged databases.
- Even anonymized or aggregated information requires an **identification-risk review** before any sharing — small groups can be re-identified, and the review is a founder decision.
- Every connection must be verified before it is called "connected." One verified integration at a time.
- Nothing enters the capability library until it has been used successfully in at least one project and reviewed under the verification standard.
- Value is measured by documented time or cost savings and operational reliability — never by income promises.
- No secrets, credentials, or private data are ever committed to this repository.

## What CONNECT cannot do

M&Q AI CONNECT has **no autonomous powers**. It cannot:

- publish anything on its own,
- spend money or use credits,
- access any project's database,
- change any project's doctrine or content, or
- execute trades.

Every action at the founder's layer happens only on the founder's explicit instruction.

## Documents

- [BLUEPRINT.md](BLUEPRINT.md) — the founding blueprint, v1.0 — **ADOPTED October 31, 2026**.
- [CAPABILITY-REGISTRY.md](CAPABILITY-REGISTRY.md) — the shared capabilities and their maturity, scope, owner, and evidence.
- [INTEGRATION-REGISTRY.md](INTEGRATION-REGISTRY.md) — the integration and proof-of-architecture records, with what is shared, what is never shared, and the verification evidence.
- [capabilities/](capabilities/) — the versioned capability documents.
- [governance/DRAFT-REVIEW-APPROVE-WORKFLOW.md](governance/DRAFT-REVIEW-APPROVE-WORKFLOW.md) — the formal Draft → Review → Approve workflow: states, transitions, evidence, and the never-label rules.
- [governance/AGENT-ARCHITECTURE.md](governance/AGENT-ARCHITECTURE.md) — the 15 agents, 3 teams, communication contracts, and least-privilege scopes.
- [governance/INTEGRATION-ACCEPTANCE-TESTS.md](governance/INTEGRATION-ACCEPTANCE-TESTS.md) — how an integration would be accepted, and what independent verification requires.
- [governance/FIRST-INTEGRATION-CANDIDATE.md](governance/FIRST-INTEGRATION-CANDIDATE.md) — the proposed first technical integration (proposed only — not authorized, not built).
- [integrations/](integrations/) — the six project integration contracts, all DOCUMENTED, none implemented.
- [CHANGE-REPORT-2026-10-31.md](CHANGE-REPORT-2026-10-31.md) — the October 31, 2026 documentation correction record.

## Status

- **Phase 0 — Foundation: COMPLETE.** Blueprint v1.0 adopted by explicit founder approval, October 31, 2026.
- **Phase 2 — Capability Library v0.1: COMPLETE (documentation).** Six registered capabilities (C-LDW-001 + the five December 3, 2026 implementation capabilities), each with owner, consumers, evidence, and last-verification date. None of the five new capabilities is INDEPENDENTLY VERIFIED or APPROVED FOR REUSE — the registry says so in each entry.
- **Proof of Architecture #001** (documentation only): the Verified Local-Data Workflow pattern, extracted from Community Bridge — see the integration registry. It is **not** a technical integration. Under the adopted blueprint it stands as the first proof of architecture, and the pattern is **approved for reuse** — each adopting project with its own data, inside its own boundary. No project has adopted it yet.
- **Integration contracts: DOCUMENTED for all six projects; first candidate PROPOSED.** No integration is built; `live_connected_agents: 0`.
- Evidence in this repository is labeled by class: **founder-reported** testing is never presented as **independently verified**.
