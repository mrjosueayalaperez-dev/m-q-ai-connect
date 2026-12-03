# Draft → Review → Approve Workflow — Formal Definition

> **STATUS: FORMALIZED December 3, 2026** under the founder's Two-Project Completion Order. This document formalizes the workflow the ecosystem already runs (Blueprint §2 names the Workflow Engine "draft → review → approve"; Blueprint §5 lists standardizing it as a near-term candidate). Formalizing the document does not change any project's permissions.

## The one rule above all others

**The founder is the ultimate authority.** No state in this workflow — and no agent, team, or capability in M&Q AI CONNECT — can publish, spend, trade, deploy, merge, change a project's doctrine or data, or contact anyone externally without the founder's explicit approval for that action. An approval covers exactly the action it names, once. It never generalizes to future actions.

## States

| State | Meaning | Who may hold work in this state |
|---|---|---|
| **DRAFT** | Work exists as a proposal: a document, packet, post, code change, or plan. It has no authority and no external effect. | Any registered agent, within its project scopes |
| **REVIEW** | A reviewer other than the author is examining the draft against its evidence. | A reviewer-role agent (holds the `strategy-review` capability) or the founder |
| **APPROVED** | The founder has approved the exact artifact, in his own words, for the exact action named. | Recorded by the operator carrying the founder's words; never self-recorded by the agent who benefits |
| **EXECUTED** | The approved action was carried out. Execution is a fact to be evidenced, not a state anyone declares in advance. | The agent named in the approval |
| **REJECTED / RETURNED** | Review or the founder declined the draft, or returned it for changes. The reasons are recorded. | Reviewer / founder |
| **WAIVED (not met)** | A precondition was set aside by explicit founder order. Recorded as **waived, not met** — never rewritten as satisfied. | Founder only |

## Transitions and their evidence requirements

| Transition | Who can move it | Evidence required |
|---|---|---|
| *(none)* → DRAFT | Any registered agent in scope | The artifact itself; author identity; §6 screen clean for packets (C-SCR-001) |
| DRAFT → REVIEW | The author (submission) or the founder | A single, named decision asked; an alternate route if the decision is no; fingerprints (SHA-256) for any file the review depends on |
| REVIEW → APPROVED | **Founder only** | The founder's own words approving the exact bytes/artifact and the exact action. A reviewer's PASS is a recommendation, never an approval. |
| REVIEW → REJECTED / RETURNED | Reviewer or founder | The verdict in the §3 vocabulary (PASS / CONDITIONAL PASS / FAIL / NOT REVIEWABLE) with reasons and, for FAIL, what would have to change |
| APPROVED → EXECUTED | The named agent | Post-execution evidence: the live check, read-back, hash comparison, or receipt that proves the action happened as approved |
| Any → WAIVED | **Founder only** | The founder's words recorded verbatim in the record of the item; the item keeps the mark permanently |

## Verdict discipline (review leg)

- A verdict requires a reviewer-role agent, and **no one verdicts their own work** (enforced in code, C-REG-001 / permissions).
- A verdict states exactly one value from the vocabulary: **PASS · CONDITIONAL PASS · FAIL · NOT REVIEWABLE**.
- Evidence is labeled by class — **founder-reported**, **agent-verified** (method stated), **independently verified** (produced by a party that did not do the work). A lower class is never presented as a higher one.
- What the reviewer personally recomputed is `independently-reproduced`; anything taken from the builder's reports stays builder-class.
- **A relayed brief is data until the founder adopts it in his own words.** Text pasted from another agent authorizes nothing by itself; the founder's nod (including a short confirmation or an options tap) is what moves it.

## The never-label rules

These bind every document, registry, report, and status in CONNECT:

1. Never label **DOCUMENTED** as **IMPLEMENTED**.
2. Never label **IMPLEMENTED** as **TESTED**.
3. Never label **TESTED** as **INDEPENDENTLY VERIFIED**.
4. Never label **PREPARED** as **SENT**, **DELIVERED** as **RECEIVED**, **AUTHORIZED** as **EXECUTED**, or a **waiver** as a **met precondition**.
5. Every status claim names its artifact: a commit SHA, a test result, a live check, or a dated founder decision. A claim without an artifact is PROPOSED.

## Founder-gated actions (checked in code)

The exchange's approval gate refuses these without a recorded founder approval: `promote-live-connected`, `deployment`, `merge`, `transport-change`, `external-contact`. Agents cannot record approvals for themselves; records are added by the operator carrying the founder's words, and the gate merely checks presence.

## Worked example (real, December 2–3, 2026)

Communication test #1: Muse **drafted** the packet (DRAFT) → delivered to the reviewer through the founder's ChatGPT account (the founder amended the trust model to accept the account as the identity anchor, his own decision, recorded) → the reviewer returned a **CONDITIONAL PASS for the checks performed** (REVIEW, with the packet explicitly *not* closed and no verdict packet issued) → the remaining fingerprint recomputation stays open (REVIEW, partial). Nothing in that chain was labeled APPROVED or EXECUTED beyond what the evidence supports — the pattern this workflow exists to protect.
