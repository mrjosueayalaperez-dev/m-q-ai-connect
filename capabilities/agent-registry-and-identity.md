# Capability: Agent Registry and Signing Identity

- **Registry ID:** C-REG-001
- **Version:** 0.1 · **First documented:** December 3, 2026 (Capability Library v0.1 build)
- **Category:** Knowledge & Instruction Sets / Governance
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Implementation home:** the Connect implementation repository (local, `mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`, module `src/mqconnect/registry.py`; public keys in `src/mqconnect/issued_keys.json`) — **not** this GitHub repository. The full roster, teams, scopes, and contracts are documented in [governance/AGENT-ARCHITECTURE.md](../governance/AGENT-ARCHITECTURE.md).
- **Status on the registry ladder:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(in the implementation repository)* · TESTED ✔ *(builder-reproduced — local suite)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

## Purpose

Maintain the single roster of who exists in the ecosystem — 15 agents across 3 teams — what each agent is allowed to do, which projects it may exchange within, what ladder rung its evidence supports, and whether it holds a verifiable signing identity. Registration means exactly *registered* — never connected, operational, or autonomous.

## Inputs / Outputs

- **Inputs:** the roster of record (the 15 agents registered in the M&Q AI Command Dashboard on November 18, 2026); public-key arrivals with their delivery channel recorded as evidence; status-change requests with recorded evidence.
- **Outputs:** per-agent records: role, team, owner project, capabilities, least-privilege project scopes (owner project + team coordination scope), ladder status with its evidence list, key status (ISSUED / UNISSUED) and public-key fingerprint when issued.

## Rules enforced in code

- **No rung may be skipped.** A status change moves at most one rung and requires recorded evidence.
- **No self-verdicts.** The INDEPENDENTLY EVALUATED rung cannot be recorded by the agent it describes.
- **Key registration requires evidence.** A public key is recorded as ISSUED only with a statement of how it arrived (generated locally, or carried by the founder relay in the agent's own packet) — a key's trustworthiness is its delivery channel, so the channel is part of the record. Keys must be exactly 32 bytes (Ed25519).
- **UNISSUED means unauthenticated.** An agent with no issued key cannot have its packet authorship authenticated, whatever a packet claims.

## Current state (December 3, 2026 — the honest headline)

| Fact | Value |
|---|---|
| Agents registered | 15 (3 teams) |
| Keys ISSUED | 1 — Muse, fingerprint `8126a2cbf63a9b224c7ec68f834d540faf184e5e3fe387769b5c8782c26d57f0` |
| Keys UNISSUED | 14 — including Zelator |
| Highest ladder rung held | Muse — LOCALLY TESTED (evidence-backed; see registry source) |
| All other agents | REGISTERED |
| `live_connected_agents` | **0** |

## Evidence

- Implementation suite **66/66 passed** (re-run December 3, 2026), including `tests/test_registry.py` (rung-skip refusal, self-verdict refusal, key-evidence requirement) and `tests/test_permissions.py` (scope checks). *(Builder-reproduced.)*
- The hosted read-only dashboard's `/connect/agents` page shows the same 15 agents with Muse ISSUED and 14 UNISSUED (verified live December 3, 2026).

## Limits

- The registry describes identity and permission; it grants neither connectivity nor authority. Founder-gated actions (deployment, merge, promotion to LIVE-CONNECTED, transport change, external contact) require a recorded founder approval in the founder's own words, checked by the approval gate — agents cannot record approvals for themselves.
- Roster changes (adding/removing an agent, changing a scope) are founder decisions, recorded with evidence like any other status change.

## Versioning

Changes are versioned here, tagged with approval date and scope, and reviewed by the founder before they become the standard.
