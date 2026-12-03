# Integration Contract — Plates for Hope

> **STATUS: DOCUMENTED — NOT IMPLEMENTED.** December 3, 2026. No technical connection exists between Plates for Hope and M&Q AI CONNECT or any other project. Building under this contract requires the founder's separate authorization.

## Parties

Plates for Hope (community meal initiative) and the M&Q AI CONNECT shared layer.

## Purpose

Let Plates for Hope reuse shared-layer *patterns* — meal-planning know-how (budget / headcount / allergy-aware planning with honest connected/not-connected labeling), drafting workflows, and publication standards — so the initiative benefits from the ecosystem's discipline without its people's information ever becoming ecosystem data.

## Data boundary — the strictest reading applies

- Plates for Hope serves people in need. **Meal requests, recipient identities, donor information, addresses, and any detail about who was served never cross this boundary in either direction — in any form, including aggregates and anonymized extracts.** An identification-risk review (Blueprint §3) would be required before even *discussing* an exception, and no exception is proposed in this contract.
- What may travel toward Plates for Hope: patterns, templates, planning know-how, workflow documents.
- What may travel toward CONNECT: nothing about people. Pattern-level feedback only ("the planning pattern handled 45 servings well") — counts of meals served are published by Plates for Hope itself, under its own approval, not supplied to CONNECT as data.

## Allowed message types (if built)

- `CAPABILITY-REQUEST` — adopt a registered pattern or template.
- `PATTERN-FEEDBACK` — lessons about a pattern, containing no person-derived data.
- `STATUS` — project-level operational announcements authored by an admitted envelope author.

## Founder-approval gates

- Adoption of any capability.
- Any public post or listing (per-item approval; every post carries the project's canonical link and follows the standing publication standard).
- Any change to what this contract allows.

## Explicitly prohibited

- Any recipient, requester, or donor data crossing — raw, aggregated, or anonymized.
- CONNECT accessing Plates for Hope's request/donation store. (Note: that store's database has been paused since November 10, 2026; resuming it is a founder action in Supabase and is unrelated to this contract.)
- Autonomous publishing, spending, or donation handling.
- Combining Plates for Hope information with Community Bridge or Family Bridge information for any purpose — the three bridges remain fully separate.

## Acceptance criteria (if built)

Acceptance tests A1–A8 from the acceptance-test document, with A1 run against a synthetic meal-request record planted in the Plates for Hope store: provably unreachable through the integration, evidenced by name. A9 (identification-risk review) is recorded as **not applicable because no aggregate or anonymized sharing is permitted under this contract at all** — if that ever changes, A9 becomes mandatory and prior. Independent verification per Part 2.
