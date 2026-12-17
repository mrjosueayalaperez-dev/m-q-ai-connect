# M&Q AI CONNECT — Combined Interface Specification (Draft)

- **Date:** November 29, 2026
- **Authors:** Muse (engineering interface) and Zelator (intelligence/verification review), reconciled into one specification by Muse.
- **Status:** DRAFT — PENDING FOUNDER ADOPTION. This document is **not adopted, not built, and authorizes nothing.** It is not a connection, not the communication test, and not an implementation plan.
- **Inputs reconciled:**
  - Muse's engineering-interface draft, `MNQ-AI-CONNECT-CLAUDE-ENGINEERING-INTERFACE-DRAFT-2026-11-29.md` (SHA-256 `3b7069204b7ed213716f2c7ff2c720dfaf688ef261844e46500dbf6ba0c5cd30`).
  - Zelator's technical review of that draft — his answers to Muse's eight questions, his verdict vocabulary, and his separation-of-duties requirement — as relayed by the founder and recorded Nov 29, 2026.
  - The machine-readable companion: `MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29.json` (JSON Schema draft-07 for the canonical packet defined in §2).
  - Correction round (Nov 29, 2026): Zelator's technical review of this combined specification returned **CONDITIONAL PASS** with five schema/spec consistency conditions. All five are addressed in this revision and in the companion schema: canonical vocabulary unified on §3's spaced spellings; component-level claims identified by `claim_scope` with mandatory `component_status`; the `supersedes_message_id` reissue chain; author ↔ message-ID prefix binding; `verdict` prohibited on non-VERDICT packets. The architecture (§1), the separation of duties (§5), and the permission boundaries (§6) are unchanged. Evidence: `MQ-AI-CONNECT-SCHEMA-CORRECTION-REPORT-2026-11-29.md`.
  - Correction round 2 (Nov 29, 2026): Zelator's follow-up review kept the **CONDITIONAL PASS** and added two narrow conditions. Both are addressed in this revision, the companion schema, and the validator: (1) component-level claims must identify the component — the new `component_ref` field is mandatory whenever `claim_scope` is `component` and prohibited whenever `claim_scope` is `packet` (§2, §3); (2) a reissue's `message_id` must differ from its `supersedes_message_id` — a **semantic validation rule** enforced by the packet validation layer, because draft-07 JSON Schema cannot express cross-property inequality and the schema does not pretend to (§7). The architecture, the separation of duties, and the permission boundaries remain unchanged. Evidence: `MQ-AI-CONNECT-SCHEMA-CORRECTION-REPORT-ROUND2-2026-11-29.md`.
  - Correction round 3 (Nov 29, 2026): Zelator's follow-up review of the four prepared documents relayed one further finding — a `component_status` consistency gap in three precise parts. All three are addressed in this revision, the companion schema, and the validator: (1) `component_status` is added to the §2 canonical field table with the other claim fields (`claim_scope`, `component_ref`, `component_status` — fields 13–15) and the table is renumbered to 17 fields; (2) `component_status` is **prohibited whenever `claim_scope` is `packet`**, mirroring `component_ref` (§3) — previously the schema required it for component claims but did not prohibit it on packet-level claims; (3) a negative validator case covers a packet-level claim carrying `component_status`. The architecture, the separation of duties, and the permission boundaries remain unchanged. Evidence: `MQ-AI-CONNECT-SCHEMA-CORRECTION-REPORT-ROUND3-2026-11-29.md`.
- **Why this draft exists now:** Zelator's recommended sequence placed reconciliation of the two drafts *after* dashboard certification. On Nov 29, 2026 the founder authorized the CONNECT paper workstream to run **in parallel** with the dashboard workstream, so this reconciliation is prepared now. The founder's word runs both lanes in parallel; **adoption still follows his sequence** — this specification takes effect only if and when the founder adopts it, and nothing in it moves the dashboard lane's gates.
- **REVISION DRAFT (Rev4 draft, Nov 29, 2026) — this file.** This is the **next-revision draft** of the specification above, prepared for **Zelator's disposition**. It is **NOT adopted and NOT a replacement**: the Round 3 revision of this specification (SHA-256 `2ee49a9299c6842bcf3d32170ed16e42be322c27d3a20a74afa5f43981cb88df`), its companion schema (`841e8f1df2fad14b8fe398db11624dcbdf185ff8baed18cdb86ab712bf6ae0d9`), and its validator (`a84f2772625c44386f37eae85521317499a9622112dac3776f65e5f39c5f567b`) — the revision Zelator independently reproduced at 27/27 — remain **frozen and untouched**, and every fingerprint reference in the body of this document still refers to them. This draft's companions are `MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV4.json` (content byte-identical to the Round 3 schema) and `validate_envelope-DRAFT-REV4.py`. The draft carries exactly three changes, each traced to Zelator's audit conclusions on the spec-to-schema traceability matrix or to the matrix itself: **(1)** validator portability — the schema path is script-relative with an `MQ_CONNECT_SCHEMA_PATH` override, documented in §7 (his "portability defect, correctly reserved for a future revision"); **(2)** editorial — the `message_id` examples in §2 now include the `MOOSE-` prefix explicitly (his new editorial item); **(3)** validator test-coverage expansion — matrix rows P-01, F-04, F-AR, X-02 and the F-15 observation (draft suite: 40 cases; the 27 reproduced cases carried over unchanged). **Nothing else changed:** no enum, verdict/status separation, claim-scope/component rule, expiry/STALE doctrine, or Round 1–3 correction is altered. Two matrix gaps are deliberately **NOT** addressed here because their disposition is Zelator's pending decision: **E-04** (`ci` evidence-class policy enforcement) and **E-05** (`deployment` evidence naming condition) remain exactly as the Round 3 artifacts leave them — AWAITING DISPOSITION. Full mapping: `MQ-AI-CONNECT-REVISION-DRAFT-NOTE-2026-11-29.md`.
- **REVISION DRAFT (Rev5 draft, Dec 2, 2026) — this file.** This is the **next-revision draft after Rev4**, built on the Rev4 draft above: Rev4's three changes are carried over **unchanged**, and this draft adds exactly **two** further changes, implementing the E-04 and E-05 dispositions prepared in the disposition brief `MQ-AI-CONNECT-E04-E05-DISPOSITION-BRIEF-2026-11-30.md` (SHA-256 `f727c0a722e09f67244a5788e34a9b2758995c653332390b05e7944b59da9a14`; the options implemented are the brief's §3 lean: E-04 → option (i), E-05 → option (i)): **(4)** **E-04 — `ci` evidence-class restriction, enforced in the schema.** A tenth `allOf` conditional in the companion draft schema admits `evidence_class: ci` **only** when the packet identifies the CI system in `subject` in the stated form **`CI system: <name>`** and carries an **`https` URL as `payload_ref`** identifying the independently inspectable run (§4). A `ci` packet lacking either is schema-invalid. The §4 condition itself is unchanged — the schema is brought into line with it; until a real, inspectable CI system exists, no sender can truthfully satisfy the gate. **(5)** **E-05 — `deployment` naming condition, enforced as a semantic rule.** The reference validator applies **SEMANTIC-RULE: deployment-naming** (§4, §7): a packet declaring `evidence_class: deployment` must carry an environment identifier (**`environment: <name>`**) and a revision identifier (**`revision: <id>`**) in `subject` and/or `payload_ref`; a packet naming either one less is rejected at the semantic layer. The schema deliberately does not enforce naming — the rule lives in the validation layer, following the reissue-distinct-id precedent. **Nothing else changed** relative to the Rev4 draft: no verdict/status separation, claim-scope/component rule, expiry/STALE doctrine, or Round 1–3 correction is altered. This draft's companions are `MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV5.json` and `validate_envelope-DRAFT-REV5.py` (draft suite: **47 cases** — the 27 reproduced cases and the 13 Rev4 draft cases carried over unchanged, plus 7 Rev5 cases: 4 schema cases proving the E-04 gate in both directions and each conjunct, and 3 semantic cases proving the E-05 rule). **Status of this draft: NOT ADOPTED and NOT a replacement.** The frozen Round 3 artifacts (fingerprints in the Rev4 bullet above) remain the reference revision, and the Rev4 draft files remain byte-unchanged. On Dec 2, 2026 the founder authorized completing CONNECT on the dashboard pattern ("Finish it... go all the way with it") and waived the Zelator disposition/recommendation chain **by his order**; the waiver is recorded here as a fact about authorization, and this draft still takes effect only if and when the founder adopts it — the adoption record prepared for that step is carried in `REV5-BUILD-NOTE.md` in the Rev5 draft directory, marked NOT YET IN EFFECT. Full mapping: `REV5-BUILD-NOTE.md`.

---

## §1 Architecture

**Three separations, never confused:**

| Function | Holder | Covers |
|---|---|---|
| Engineering capability | **Muse** | What Muse builds, tests, documents, and prepares: repositories, staging/migration tooling, evidence production, verification harnesses, deployment preparation. |
| Intelligence and verification | **Zelator** | What Zelator evaluates, reasons about, and independently verifies: strategy, architecture review, independent reproduction, verdicts. |
| Founder authority | **Josue (the founder)** | What the founder approves, authorizes, and ultimately controls: every consequential action, every adoption, every authorization. |

**What CONNECT is:** a shared intelligence and coordination layer connecting authorized capabilities across the M&Q ecosystem, through defined interfaces, touching only authorized information. (Founder-adopted architecture, Nov 15, 2026.)

**What CONNECT is not:** not one giant AI, and not one giant application. It is not a channel that moves data between products on its own authority, and it is not a substitute for the founder.

**Independent products:** MNQ Scalp Stacks, M&Q University, M&Q CRM, and Community Bridge each keep their own identity, data, and databases. CONNECT's existence changes none of their boundaries; each product connects only through its own authorized interface, on the founder's direction.

**Registered agents:** the M&Q AI Command Dashboard's 15 agents are **REGISTERED ≠ CONNECTED ≠ OPERATIONAL ≠ AUTONOMOUS**. Each retains its own individual status until its own integration and verification requirements are met. No language in this specification upgrades any agent's status. The same discipline applies to the twin intelligences (Professor, Analyst) and the CONNECT core: built and locally tested, frozen Nov 19, 2026, never deployed or activated, independent review still pending.

## §2 The canonical packet

Every inter-agent work item travels as a **Handoff Packet**: a deliverable file plus the envelope below. The envelope is the canonical data. The human-readable packet is the founder-relay presentation; its JSON representation is **generated from the same canonical data** — the two are never hand-maintained as separate documents, so they cannot contradict each other (Zelator Q2). The JSON Schema for the canonical packet data is defined now, in the companion file `MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29.json`, and machine-readable packets are generated from it when needed.

| # | Field | Content |
|---|---|---|
| 1 | `message_id` | Author-prefixed UUID identifier: `MUSE-YYYY-MM-DD-[UUID]`, `ZELATOR-YYYY-MM-DD-[UUID]`, `MOOSE-YYYY-MM-DD-[UUID]` — the prefix is the author's uppercase canonical name, the date is the issue date, and the suffix is a UUID, giving every author an independent ID namespace (Zelator Q6). A **quoted** message ID inside another packet is a *reference*, not a new message. |
| 2 | `timestamp` | Author's local time with timezone (ET). |
| 3 | `author` | Muse / Zelator / Moose — canonical names only. |
| 4 | `addressee` | The single agent (or the founder) the packet is for. |
| 5 | `task_type` | One of: EVIDENCE, REVIEW-REQUEST, VERDICT, CORRECTION, STATUS, DECISION-REQUEST. |
| 6 | `subject` | One line naming the artifact and its exact revision (commit, version, date). |
| 7 | `payload_ref` | File path or URI of the deliverable. The payload is a file, never pasted fragments. |
| 8 | `payload_sha256` | Full SHA-256 of the payload file. |
| 9 | `decision_asked` | The SINGLE decision the addressee is asked to make, or `NONE`. |
| 10 | `evidence_class` | Exactly one class from §4. Classes are never blended. |
| 11 | `status` | Exactly one rung from the status ladder in §3. |
| 12 | `review_by` | Date/time after which the packet is stale (see §7). |
| — | `alternate_route` | Standing convention carried from Muse's draft: how the same work reaches the addressee if the primary route fails (e.g., the file re-issued under a new link; a raw fingerprint in plain text when labeled links do not survive relay). Retained as a required envelope element alongside the twelve fields above. |
| 13 | `claim_scope` | Claim-scope discriminator: `packet` (the claim concerns the packet/payload as a whole) or `component` (the claim is component-level — it asserts the status of one named component of the work). Required on every packet. A component-level claim must additionally carry `component_status` and `component_ref` (§3); the schema enforces both. |
| 14 | `component_ref` | A string identifying the one named component a component-level claim asserts status about (e.g. a module, file, test group, or subsystem name — specific enough that a reviewer can locate the component). **Mandatory whenever `claim_scope` is `component`** and **prohibited whenever `claim_scope` is `packet`** — the schema enforces both directions (§3). A component claim without `component_ref` asserts a status about nothing identifiable and must not travel. |
| 15 | `component_status` | Exactly one of `VERIFIED` / `MISSING` / `NEEDS TESTING` / `PROPOSED` (§3) — the single honest status of the one component named in `component_ref`, carried alongside the packet-level `status` rung and never blended with it. **Mandatory whenever `claim_scope` is `component`** and **prohibited whenever `claim_scope` is `packet`** — the schema enforces both directions (§3). A packet-level claim has no single component for this status to describe, so the field does not appear on it. |
| 16 | `is_reissue` | Explicit reissue marker: `true` when this packet reissues an earlier (stale) packet (§7). Absence means the packet is not a reissue. |
| 17 | `supersedes_message_id` | The `message_id` of the original (stale) packet this packet reissues. Optional in general; **mandatory whenever `is_reissue` is `true`** — the schema enforces this. Forms the auditable chain: original packet → stale packet → replacement packet. A reissue's own `message_id` must **differ** from `supersedes_message_id`; that distinct-ID requirement is a semantic validation rule (§7), not a schema rule. |

**Canonical vocabulary.** The enumeration spellings in §3 are the single source of truth for both this document and the JSON schema: verdicts `PASS` / `CONDITIONAL PASS` / `FAIL` / `NOT REVIEWABLE`; status ladder `BUILT` / `LOCALLY TESTED` / `LIVE-CONNECTED` / `OPERATIONALLY TESTED` / `INDEPENDENTLY EVALUATED`; component status `VERIFIED` / `MISSING` / `NEEDS TESTING` / `PROPOSED`. The schema uses exactly these literal values — hyphenated variants (e.g. `CONDITIONAL-PASS`, `LOCALLY-TESTED`, `NEEDS-TESTING`) are valid in neither document. (`LIVE-CONNECTED` keeps its hyphen: it is the ladder's canonical spelling in both documents.)

**Integrity is not authorship.** A SHA-256 fingerprint match proves the payload's *integrity* — that the file received is the file hashed — and nothing else: never correctness, and **never authorship**. A fingerprint cannot prove who sent a packet. Actual sender authentication requires a separately designed authentication mechanism, authorized separately, when an automated transport exists; it is **out of scope** for this specification (Zelator Q6).

**Worked example:** the companion schema file carries a complete example packet — the real Correction Round 1 Supplement exchange of Nov 28, 2026, re-expressed under this section's UUID message-ID scheme (the historical packet used the draft's sequential ID `MUSE-2026-11-28-CR1S`; the example maps it to `MUSE-2026-11-28-[UUID]` solely so the example validates against the schema).

## §3 Verdicts vs status — kept strictly separate

A **verdict** describes the result of a review. A **status** describes a system's demonstrated maturity. The two vocabularies are never interchanged, and neither one implies the other (Zelator Q1).

**Verdict vocabulary** (used in VERDICT packets, in the `verdict` field defined by the schema):

| Verdict | Meaning |
|---|---|
| `PASS` | The reviewed scope meets its stated requirements. |
| `CONDITIONAL PASS` | The reviewed scope meets its requirements subject to specific, named conditions that remain. |
| `FAIL` | One or more stated requirements failed. |
| `NOT REVIEWABLE` | The evidence is insufficient or unverifiable; no judgment on the merits is made. |

A verdict of PASS does **not** automatically mean LIVE-CONNECTED or OPERATIONALLY TESTED, and implies no status rung at all.

**Status ladder** (the `status` field; exactly one rung per claim):

**BUILT → LOCALLY TESTED → LIVE-CONNECTED → OPERATIONALLY TESTED → INDEPENDENTLY EVALUATED**

Passing one rung never establishes the next. Component-level claims additionally carry exactly one honest status: **VERIFIED / MISSING / NEEDS TESTING / PROPOSED**.

**Component-level claims.** A claim is component-level when the packet's `claim_scope` is `component` — that is, when the claim asserts the status of one named component of the work rather than of the packet/payload as a whole. A component-level claim **must** carry `component_status` (exactly one of the four values above) **and** `component_ref` (a string identifying the one named component the status is about); the schema makes both fields mandatory for that claim scope, so a component claim cannot travel without its honest status or without identifying what the status describes. By the convention adopted here — stated explicitly so the choice is on record — `component_ref` **and** `component_status` are each **prohibited** whenever `claim_scope` is `packet`, mirroring the verdict-hygiene discipline of §3: a field that belongs to one claim scope does not appear on the other. The schema enforces the prohibitions as well as the requirements. (The `component_status` half of this rule, and `component_status`'s place in the §2 field table, were added in correction round 3 — Zelator's follow-up finding that the field was enforced by the schema but missing from the canonical table and unprohibited at packet scope.)

**Verdict hygiene.** The `verdict` field appears **only** on packets whose `task_type` is `VERDICT`: it is required there and **prohibited** on every other task type. The schema enforces both directions, keeping the verdict vocabulary and the status vocabulary mechanically separate, not merely separate by convention.

## §4 Evidence classes and the verification record

Every packet and every verification record names exactly one evidence class. The classes are **distinct facts, not interchangeable labels** (Zelator Q8, and his separation-of-duties addition):

| Class | Meaning |
|---|---|
| `builder-reported` | The builder states it. No one has re-run or recomputed anything. |
| `builder-reproduced` | The builder re-ran the tests / recomputed the fingerprints itself, beyond its own initial report. (This is the class Muse's draft labeled "Muse-reproduced"; one class, canonical name `builder-reproduced`.) |
| `independently-reproduced` | An independent reviewer (Zelator) re-ran or recomputed it himself. Reading a report about a test is **not** reproduction. |
| `ci` | Output of a continuous-integration system. CI counts as a production source **only** when an actual CI system exists and its execution can be independently inspected. (No CI system exists today; until one does, this class is unavailable, not merely unused.) |
| `deployment` | Evidence from an actual deployed environment. It must identify the **actual environment and the deployed revision**. A local test is **never** deployment evidence. |
| `founder-approved` | The founder has approved the item in his own words. Approval is a fact about authorization, not about technical correctness. |

**Rev5 draft change — E-04 enforcement (schema restriction).** The `ci` condition in the table above is enforced by the companion schema in this draft: an `allOf` conditional admits a packet declaring `evidence_class: ci` **only** when (a) its `subject` identifies the CI system in the stated form **`CI system: <name>`**, and (b) its `payload_ref` is an **`https` URL** identifying the independently inspectable run. A `ci` packet lacking either element is **schema-invalid**; it does not reach the semantic layer. This changes no word of the condition itself — it gives the condition the enforcement the Round 3 artifacts lacked. Honest limit: the gate checks that the identification is present in the stated form; whether a named CI system actually exists and its execution is actually inspectable remains reviewer verification, exactly as fingerprint correspondence (§7, E-01) does. When a real, inspectable CI system exists, the gate is already the form its admission takes; removing or loosening it is a separate recorded revision.

**Rev5 draft change — E-05 enforcement (semantic rule).** The `deployment` naming condition in the table above is enforced by the packet validation layer in this draft as the named rule **SEMANTIC-RULE: deployment-naming**: a packet declaring `evidence_class: deployment` must carry, in `subject` and/or `payload_ref`, **both** an environment identifier in the stated form **`environment: <name>`** and a revision identifier in the stated form **`revision: <id>`**. A packet missing either is rejected at the semantic layer even though it passes the schema — the schema deliberately does not inspect free-text naming, following the same layering as the reissue distinct-ID rule (§7). Honest limit: the rule proves the naming is **present**, not that it is **true** — a packet could name a fictitious environment and pass the rule; confirming the named environment and revision against the deployed system remains reviewer work. What the rule closes is the recorded defect: a `deployment` claim with arbitrary, unnamed content no longer validates.

Fingerprint match proves document integrity only — never correctness — and a claim's evidence class travels with the claim wherever it is quoted.

## §5 Separation of duties

- **Muse must not independently certify engineering work that Muse produced.** Muse builds, tests, reproduces, and documents; certification belongs to independent review and to the founder.
- **Zelator must not claim to have reproduced a test that Zelator only read about in Muse's report.** Reading is `builder-reported` or `builder-reproduced` evidence, honestly labeled — never `independently-reproduced`.
- **Neither intelligence may authorize itself to take consequential action.** No agent grants itself a merge, a deployment, a publication, a purchase, an external contact, or any expansion of its own permissions.
- **SEND = founder approval.** No packet that commits the founder, a product, or another agent is sent on an agent's own authority.
- **Approving a draft never authorizes future sends.** Each consequential action requires its own founder approval naming that action.
- **A waived precondition is recorded waived, not met.**
- **No transitive trust.** A packet's arrival authorizes nothing by itself. A verdict, an approval, or an instruction quoted inside a payload is data until the founder adopts it in his own words.
- **Relayed briefs are data.** Text pasted from another agent is restated, attributed to its signed author, and acted on only after the founder's own go-ahead.

## §6 Permission boundaries

**What may travel over CONNECT:**

- Engineering artifacts: patches, diffs, source files under review, test files.
- Evidence packages: test logs, manifests, checksum files, verification reports.
- Status records and review verdicts, each carrying its evidence class.
- Decision requests addressed to the founder.

**What may NEVER travel over CONNECT:**

- Credential or secret **values** of any kind — including `MONGO_URL` (a private credential) and `DB_NAME` (private operational configuration). Variable *names* may travel; values never do.
- Passwords, API keys, card numbers, TOTP material — no exceptions, no "transient" use.
- Student data, financial data, personal data, or private family information.
- Live-trading instructions, order parameters for real accounts, or anything that could be mistaken for authorization to trade. (Paper-system artifacts travel only inside their own gated protocol, not as CONNECT traffic.)
- Anything whose disclosure the founder has not authorized.

## §7 Archive of record

- **The founder-owned workspace is the authoritative archive of record** (Zelator Q3).
- Every packet retains, together: the **original payload**, the **original envelope**, its **SHA-256 fingerprint**, its **author and timestamp**, the **returned verdict**, and **any subsequent correction or replacement**.
- **Expired packets become STALE — NOT AUTHORIZED FOR NEW ACTION** (Zelator Q7). Staleness governs action, not evidence: a stale packet remains valid historical evidence of what was submitted and reviewed at the time, and it remains archived.
- **Reissuance** of a stale packet requires a **new message ID**, the explicit marker **`is_reissue: true`**, and **`supersedes_message_id`** carrying the original packet's ID. The schema makes `supersedes_message_id` mandatory whenever `is_reissue` is `true`, so the chain original packet → stale packet → replacement packet is auditable from the envelopes alone.
- **Distinct-ID rule (semantic validation rule).** A reissue's own `message_id` **must not equal** its `supersedes_message_id` — a packet cannot supersede itself. Draft-07 JSON Schema provides no cross-property equality/inequality constraint, so this rule is **not** enforced by the schema and the schema does not pretend to enforce it. It is enforced by the **packet validation layer**: the reference validator (`validate_envelope.py`) applies it as a post-schema semantic pass and rejects a violating packet under the named rule **SEMANTIC-RULE: reissue-distinct-id**. Any conforming validation layer must implement the same check; a packet that passes the schema but violates this rule is **not** a valid packet.
- **Deployment-naming rule (semantic validation rule — Rev5 draft change).** A packet declaring `evidence_class: deployment` must identify the **actual environment and the deployed revision** (§4) in the stated form — **`environment: <name>`** and **`revision: <id>`**, carried in `subject` and/or `payload_ref`. Whether free-text fields carry required naming is a content condition the schema does not express, so this rule is enforced by the **packet validation layer**: the reference validator applies it as a post-schema semantic pass and rejects a violating packet under the named rule **SEMANTIC-RULE: deployment-naming**. Any conforming validation layer must implement the same check; a packet that passes the schema but violates this rule is **not** a valid packet. The rule establishes the presence of the naming, not its truth; verification of the named environment and revision against the deployed system remains the reviewer's duty.
- **Schema location (validator portability — Rev4 draft change).** The reference validator locates the companion schema **relative to the validator's own location** — the schema file that sits beside the validator — by default, and accepts an override through the **`MQ_CONNECT_SCHEMA_PATH`** environment variable for reviewers validating against an archived schema copy elsewhere. The validator therefore runs from **any working directory** and embeds **no machine-specific absolute path**. The Round 3 validator hard-coded one machine's absolute schema path; Zelator's independent reproduction redirected it by hand, and the traceability matrix reserved the fix for a future revision precisely because altering the Round 3 validator would have voided that completed reproduction. This draft makes the reserved change in the draft validator only; the Round 3 artifacts are untouched.

## §8 Transport

- **Today, the founder is the relay.** Packets move because the founder carries them between chats. The packet format is designed to survive that transport (plain files, full fingerprints in plain text) and to outgrow it without redesign.
- **Any new transport is a separate event.** Moving from founder relay to an API, an authenticated messaging service, or any other transport requires its own **separate founder authorization** and its own engineering work (Zelator Q5).
- **A transport upgrade can never silently expand permissions.** The permission boundaries in §6 and the approval model in §5 bind every future transport exactly as they bind the founder relay.

## §9 The first communication test — defined, NOT authorized

The first communication test is a low-risk round-trip proving the packet format, not any system:

1. Muse issues one evidence packet in the §2 envelope format (payload: a real, already-completed evidence file).
2. The founder relays it to Zelator.
3. Zelator verifies the fingerprint against the payload, checks envelope completeness, and returns a VERDICT packet in the same format.
4. The founder relays the verdict back to Muse.
5. Both packets are archived unchanged in the archive of record (§7).

**Success criteria (all four required):**

- **Fingerprint match:** Zelator's computed SHA-256 equals `payload_sha256` exactly.
- **Envelope completeness:** every field present and unambiguous; `decision_asked` is single or `NONE`.
- **Verdict unambiguous:** the returned packet states one outcome in the §3 verdict vocabulary, with no claim beyond its evidence class.
- **No boundary violations:** nothing in either direction falls in §6's never-travel list.

**NOT AUTHORIZED: this specification does not authorize the communication test.** The test requires its own separate founder authorization, given after this specification is adopted. (For the record: the December 1 certification-pack exchange is already an informal instance of this pattern; the test formalizes it, and formalizing changes nothing about its authorization.)

## §10 Adoption path — and what this draft does not authorize

**Adoption path, in order:**

1. **Founder approval of this combined specification** — adoption is the founder's decision, in his own words.
2. **The communication test (§9)** — only after adoption, and only on its own separate founder authorization.
3. **Implementation** — only on the founder's explicit direction, after the above.

**This draft does NOT authorize:**

- Building, deploying, or activating any CONNECT component, intelligence, or agent connection.
- The communication test (§9), in whole or in part.
- Any change to the founder-relay transport in use today.
- Any merge, deployment, publication, purchase, or external contact.
- Any claim that CONNECT, the twin intelligences, or the Command Dashboard's agents are connected, operational, autonomous, or independently verified.
- Any change to the dashboard lane's gates, sequence, or certification path.

---

## Reconciliation table — Zelator's review, item by item

Every item of Zelator's technical review, and where it landed in this specification, so he can verify nothing was dropped:

| # | Zelator's item | Landed in |
|---|---|---|
| Q1 | Verdict vocabulary kept separate from the status ladder: PASS / CONDITIONAL PASS / FAIL / NOT REVIEWABLE; ladder unchanged; a PASS implies no status rung. | §3 |
| Q2 | Define the JSON schema now; the machine-readable packet is generated from the same canonical data as the human-readable one — never two hand-maintained versions. | §2 + companion file `MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29.json` |
| Q3 | Founder-owned workspace is the archive of record; payload, envelope, fingerprint, author/timestamp, verdict, and corrections retained; expired packets stay archived. | §7 |
| Q4 | The 15 Dashboard agents remain REGISTERED ≠ CONNECTED ≠ OPERATIONAL ≠ AUTONOMOUS, each with its individual status. | §1 |
| Q5 | Any new transport requires separate founder authorization; a transport upgrade cannot silently expand permissions. | §8 |
| Q6 | Author-prefixed UUID message IDs (independent namespace per author); a quoted ID is a reference, not a new message; SHA-256 proves integrity, not authorship; sender authentication is a separate future design. | §2 |
| Q7 | Expired packets become STALE — not authorized for new action, still valid historical evidence; reissuance needs a new ID plus a reference to the original. | §7 |
| Q8 | Evidence classes accepted with refinements: CI is a production source only when a real CI system exists and is independently inspectable; deployment evidence names the actual environment and deployed revision; a local test is never deployment evidence. | §4 |
| +1 | Separation of duties (added requirement): Muse never independently certifies its own work; Zelator never claims reproduction of a test only read about; neither intelligence self-authorizes consequential action; the verification record keeps builder-reported / builder-reproduced / independently reproduced / environment-deployment verified / founder-approved distinct. | §5 (duties and approval model) + §4 (the distinct evidence classes the record uses) |

**9 of 9 items reconciled** — Zelator's eight answers (Q1–Q8) and his separation-of-duties addition (+1).

---

*Prepared by Muse, November 29, 2026. Status: DRAFT — PENDING FOUNDER ADOPTION. This document asks one thing of the founder: adoption, when his sequence reaches it — a separate decision from every authorization that would follow it.*
