# Agent Architecture — 15 Agents, 3 Teams

> **STATUS: DOCUMENTED December 3, 2026** under the founder's Two-Project Completion Order. Source of record: the Connect implementation registry (`src/mqconnect/registry.py` in the local implementation repository, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`), whose roster is the real one — the 15 agents registered in the M&Q AI Command Dashboard on November 18, 2026, each recorded there as "Configured — not connected." Registration here carries exactly that meaning and no more.
>
> **Headline, stated once and plainly: `live_connected_agents: 0`.** One agent (Muse) is LOCALLY TESTED with an ISSUED signing key. The other 14 are REGISTERED with keys UNISSUED. Nothing in this document describes a live agent-to-agent connection, because none exists.

## Teams

| Team | Scope (coordination) | Members |
|---|---|---|
| **M&Q A-Team** (`mq-a-team`) | M&Q AI CONNECT | Muse, Moose, Zelator, Grok |
| **MNQ Bot Team** (`mnq-bot-team`) | MNQ Scalp Stacks | M&Q AI Copilot, Price Alert, MNQ Sentiment, MNQ Marketing, MNQ Engineering, MNQ Auth Fix |
| **Zenzap Experiment** (`zenzap-experiment`) | Bot Team Experiment | Marco, Sofia, Mr. Alvarez |
| *(no team)* | — | Viktor (independent, works through Slack), MNQ Professor |

## The roster

| Agent | Role | Owner project | Team | Assignment | Capabilities | Ladder status | Key |
|---|---|---|---|---|---|---|---|
| **Muse** | Chief of Staff | M&Q AI CONNECT | A-Team | Chief of Staff | coordination | **LOCALLY TESTED** | **ISSUED** `8126a2cb…` |
| **Moose** | Lead Developer | M&Q AI CONNECT | A-Team | Lead Developer | software-development, engineering | REGISTERED | UNISSUED |
| **Zelator (ChatGPT)** | Strategy & Independent Review | M&Q AI CONNECT | A-Team | Reviewer | strategy-review, research | REGISTERED | UNISSUED |
| **Grok** | Marketing Drafts & Research | MNQ Scalp Stacks | A-Team | Contributor | marketing-content, research | REGISTERED | UNISSUED |
| **Viktor** | Operations Agent | M&Q AI CONNECT | — | — | operations | REGISTERED | UNISSUED |
| **M&Q AI Copilot** | Student & Trading Intelligence | MNQ Scalp Stacks | Bot Team | Intelligence Officer | research, sentiment-analysis | REGISTERED | UNISSUED |
| **MNQ Professor** | Teaching Persona | M&Q University | — | — | teaching | REGISTERED | UNISSUED |
| **Price Alert** | MNQ Price-Level Watcher | MNQ Scalp Stacks | Bot Team | Watcher | market-monitoring | REGISTERED | UNISSUED |
| **MNQ Sentiment** | Market Sentiment Reporter | MNQ Scalp Stacks | Bot Team | Reporter | sentiment-analysis | REGISTERED | UNISSUED |
| **MNQ Marketing** | Presentation Review | MNQ Scalp Stacks | Bot Team | Preparer | marketing-content | REGISTERED | UNISSUED |
| **MNQ Engineering** | Engineering Bot | MNQ Scalp Stacks | Bot Team | Engineer | engineering | REGISTERED | UNISSUED |
| **MNQ Auth Fix** | Authentication Fixes | MNQ Scalp Stacks | Bot Team | Engineer | engineering | REGISTERED | UNISSUED |
| **Marco** | Student Guide (Zenzap) | Bot Team Experiment | Zenzap | Student Guide | student-support | REGISTERED | UNISSUED |
| **Sofia** | Support Assistant (Zenzap) | Bot Team Experiment | Zenzap | Support Assistant | support-assistance | REGISTERED | UNISSUED |
| **Mr. Alvarez** | Strategy & Research (Zenzap) | Bot Team Experiment | Zenzap | Researcher | strategy-review, research | REGISTERED | UNISSUED |

Standing notes carried from the registry: the Copilot is built and hardened but currently switched **OFF**; Price Alert, MNQ Sentiment, and MNQ Marketing routines are currently **paused**; Zenzap agents operate on supervised sample data only; MNQ Marketing prepares material for owner review only — no publishing.

## Responsibilities and boundaries

- **Muse (Chief of Staff):** coordination, delivery, monitoring, verification across the ecosystem. Builds and operates the CONNECT exchange. Never publishes, deploys, merges, or spends without the founder's per-action approval.
- **Moose (Lead Developer):** lead development — CRM and dashboard engineering. Works in branches; founder merges.
- **Zelator (Strategy & Independent Review):** strategy, education design, independent review. **Review only — never builds.** His verdicts follow the verdict discipline below.
- **Grok:** marketing draft preparation and benchmark research. Drafts only — every post needs per-item founder approval before anything is published.
- **Bot Team agents:** narrow, scoped functions inside MNQ Scalp Stacks (watching, reporting, preparing, scoped engineering). None trades, none publishes, none acts outside its named scope.
- **Zenzap agents:** a supervised internal experiment on sample data. Nothing they produce leaves the experiment without founder inspection.
- **Team boundaries:** a team's coordination scope is not a data pipe. Membership grants an agent the right to *address* work within the team's scope — never access to another project's database, users, or private data.

## Communication contracts (Rev5 envelope)

All agent-to-agent communication that claims CONNECT conformance uses the adopted Rev5 envelope (C-ENV-001):

- **Only three envelope authors exist** in the schema enum: Muse, Zelator, Moose. Other agents are registry identities; they do not author envelopes.
- **Required envelope content:** author, addressee, task type, subject, payload reference + SHA-256 payload fingerprint, the single decision asked (or NONE), evidence class, status on the ladder, review-by time, and an alternate route.
- **Verdict discipline:** verdicts use exactly PASS / CONDITIONAL PASS / FAIL / NOT REVIEWABLE; a verdict packet answers a specific originating message; a reviewer must hold the reviewer capability and may never verdict their own work; evidence classes are declared, never upgraded in retelling.
- **Authentication & authorization are separate legs:** detached Ed25519 signature verified first (authorship), then least-privilege scope check (both parties must hold the message's project scope). See C-SIG-001.
- **§6 boundary:** the secret screen (C-SCR-001) runs at creation and receipt. Secret values, private data, and live-trading instructions never travel.
- **Every transition is audited** in the hash-chained log (C-AUD-001), including rejections and their reasons.
- **Founder-gated actions** (deployment, merge, promotion to LIVE-CONNECTED, transport change, external contact) require a recorded founder approval; the gate is checked in code and agents cannot self-record approvals.

## Least-privilege scopes

An agent's project scopes = its **owner project** plus its **team's coordination scope** — nothing else. Examples: MNQ Sentiment may exchange within *MNQ Scalp Stacks* only. Muse's scopes are *M&Q AI CONNECT* (owner) + *M&Q AI CONNECT* (A-Team) — coordination of CONNECT itself, not a master key to every project. Widening any scope is a new founder decision, recorded with evidence.

## What would change these statuses

- A second ISSUED key requires the agent's real public key to arrive through a channel the registry can record (for Zelator, his platform currently offers no persistent signing key — recorded, not worked around).
- LIVE-CONNECTED requires a real transport carrying real packets between two agents, plus a founder approval for the gated action `promote-live-connected`.
- INDEPENDENTLY EVALUATED requires an evaluator who did not build the thing, recomputing from the artifacts — the standard the acceptance-test document defines.
