# Integration Acceptance Tests & Independent Verification Requirements

> **STATUS: DOCUMENTED December 3, 2026** under the founder's Two-Project Completion Order. This is a **test plan and verification standard**. It defines how each integration contract in [integrations/](../integrations/) would be accepted *if and when* the founder authorizes building it. **No integration contract is implemented today**; nothing in this document is a test result.

## Part 1 — Acceptance test plan (per contract)

Every integration contract, before it may be called IMPLEMENTED — let alone TESTED — must pass all applicable rows below, with the evidence recorded in the Integration Registry. "Applicable" is decided per contract and recorded; a row may not be skipped silently.

| # | Test | Pass condition |
|---|---|---|
| A1 | **Boundary negative test — data** | Attempt to move a record from the source project's private data (a user, a listing dataset, a journal) across the integration. The attempt is refused or impossible by construction, and the refusal is evidenced (log, screenshot, or code path cited). |
| A2 | **Boundary negative test — credentials** | A packet/message containing a secret-shaped value (test string) is stopped by the §6 screen (C-SCR-001) before travel, with the finding naming pattern only. |
| A3 | **Separate-store proof** | Both projects' databases, auth systems, and user tables are enumerated before and after the integration runs: no new shared tables, no cross-project reads, no merged accounts. |
| A4 | **Allowed-types conformance** | Only the message types named in the contract are accepted; an unlisted type is rejected with a recorded reason. |
| A5 | **Founder-gate test** | Each gated action named in the contract is attempted without a recorded founder approval: it does not proceed. With the approval recorded: it proceeds exactly once, for exactly the approved action. |
| A6 | **No-autonomy test** | With no human instruction, the integration performs no publishing, spending, trading, or project mutation over a defined observation window (minimum: one full operating cycle of the slower project). |
| A7 | **Kill / rollback test** | The integration is disabled or removed; both projects continue operating independently, unchanged. Reversibility is demonstrated, not asserted. |
| A8 | **Audit completeness** | Every message that crossed is present in the hash-chained audit log (C-AUD-001), chain VERIFIED, including rejections. |
| A9 | **Identification-risk review** *(where any aggregate/anonymized content is involved)* | A written review of re-identification risk for the specific fields involved, decided by the founder, before the first real exchange (Blueprint §3 amendment). |
| A10 | **Language parity** *(where user-facing content is involved)* | The exchanged content behaves identically in every language the receiving project serves (EN/ES at minimum; PT/HT where the project carries them). |

## Part 2 — Independent verification requirements

An integration (or capability) may be labeled **INDEPENDENTLY VERIFIED** only when **all** of the following hold:

1. **A different party than the builder.** The verifier did not produce the work and does not report to the builder for this task. (In code: the registry refuses to record INDEPENDENTLY EVALUATED when actor = the agent described.)
2. **Recomputation from the artifacts, not the report.** The verifier independently recomputes every fingerprint the claim rests on (SHA-256 of spec, schema, validator, packet payloads, evidence files) from the original files — never from the builder's summary. A fingerprint quoted in a report is a claim, not evidence.
3. **Re-run, not re-read.** Where tests are claimed, the verifier re-runs them (or a stated, sufficient subset) and records collected / passed / failed themselves.
4. **Boundary evidence first-hand.** The verifier personally exercises at least the negative tests A1, A2, and A5, or states precisely why a row was not exercisable and grades accordingly (NOT REVIEWABLE for that row).
5. **One verdict, in the vocabulary.** PASS / CONDITIONAL PASS / FAIL / NOT REVIEWABLE, with conditions and unreviewed areas named. A CONDITIONAL PASS must enumerate exactly which checks were performed — the December 3, 2026 test #1 review is the model: "conditional pass *for the checks performed*," with the unperformed checks listed, not implied.
6. **Identity of the verifier is anchored.** A signed VERDICT packet (C-SIG-001) from a reviewer holding an ISSUED key is the strongest form. Where the reviewer's platform cannot hold a key — Zelator's case today — the founder's December 3, 2026 trust-model amendment applies: the review delivered inside the founder's signed-in account for that reviewer stands as the identity anchor, and the record states that this is an **amendment**, not the packet requirement having been met.
7. **The verdict is recorded where the claim lives.** The registry entry's status changes only with the verdict artifact attached (packet ID, message reference, or dated account-anchored record), the verifier named, and the date recorded.

## Part 3 — Standing prohibitions for verifiers and builders alike

- No verification by summary: a status report, however detailed, is never itself verification.
- No class upgrades in retelling: builder-reproduced stays builder-reproduced; founder-reported stays founder-reported.
- No partial-scope verdict presented as whole-scope: the scope of every verdict is written in the same sentence as the verdict.
- No backfilling: events that happened outside the audited system are documented in reports, never inserted into the audit chain after the fact.
