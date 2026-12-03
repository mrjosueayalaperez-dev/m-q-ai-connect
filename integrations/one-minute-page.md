# Integration Contract — One-Minute Page

> **STATUS: DOCUMENTED — NOT IMPLEMENTED** (as a CONNECT integration). December 3, 2026. One-Minute Page is the designated first *reuse* project for the Verified Local-Data Workflow pattern (Phase 1 reuse recorded in the Capability Registry: a candidate build exists and was agent-verified October 31, 2026; founder phone test pending; not counted as an adoption). That pattern reuse is not a technical integration, and this contract does not make it one.

## Parties

One-Minute Page (the One-Minute Answer Page — one-minute creative pages for local shops) and the M&Q AI CONNECT shared layer.

## Purpose

Let One-Minute Page follow shared-layer patterns — above all C-LDW-001 (collect → verify → date-stamp → publish, with owner-confirmed provenance) — so a page for a local shop carries the same trust standard as Community Bridge, with its own data collected for its own purpose.

## Data boundary

- One-Minute Page collects and owns its own shop information, inside its own boundary. **No Community Bridge dataset, listing, or provenance record is imported** — the pattern travels, the data doesn't.
- Shop details gathered for one shop's page are that shop's project data; they are not shared with other projects or pooled in the shared layer.
- What may travel: the pattern, its standards, and pattern-level feedback. What may not: any shop's collected data set as a set.

## Allowed message types (if built)

- `CAPABILITY-REQUEST` — adopt a registered capability (C-LDW-001 is the standing candidate).
- `PATTERN-FEEDBACK` — lessons about the pattern, no datasets attached.
- `STATUS` — project-level operational announcements.

## Founder-approval gates

- Counting the C-LDW-001 reuse as an adoption (requires the founder's phone test pass).
- Any publication of a generated page (per-item approval).
- Any change to what this contract allows.

## Explicitly prohibited

- Importing another project's dataset (Community Bridge's above all).
- Publishing a page with unverified or unconfirmed fields presented as verified — the pattern's date-stamp and provenance steps are the contract, not decoration.
- Autonomous publishing of any page.
- Any shop data crossing to another project.

## Acceptance criteria (if built)

Acceptance tests A1–A8 and A10 (EN/ES parity — pages are generated bilingually) from the acceptance-test document, plus: the generated page must show the verification date-stamp and provenance **only after owner confirmation**, and must exclude unconfirmed fields — the exact behavior agent-verified in the October 31, 2026 candidate, re-demonstrated against the live build, and confirmed by the founder's phone test before adoption is recorded.
