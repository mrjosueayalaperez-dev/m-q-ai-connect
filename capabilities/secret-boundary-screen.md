# Capability: Secret Boundary Screen (§6 Screen)

- **Registry ID:** C-SCR-001
- **Version:** 0.1 · **First documented:** December 3, 2026 (Capability Library v0.1 build)
- **Category:** Integration Patterns / Security
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Implementation home:** the Connect implementation repository (local, `mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`, module `src/mqconnect/permissions.py`) — **not** this GitHub repository.
- **Status on the registry ladder:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(in the implementation repository)* · TESTED ✔ *(builder-reproduced — local suite)* · INDEPENDENTLY VERIFIED — **pending** · APPROVED FOR REUSE — **no**.

## Purpose

Enforce the Rev5 spec §6 boundary mechanically: what may **never** travel over CONNECT — credential or secret *values* of any kind, passwords, API keys, card numbers, TOTP material; student, financial, personal, or private family data; live-trading instructions. Variable *names* may travel; values never do. The screen runs at packet creation **and** at receipt, so a violation is caught on both sides of an exchange.

## Inputs / Outputs

- **Inputs:** the packet's free-text envelope fields (subject, decision_asked, alternate_route, payload_ref, component_ref) and the payload text.
- **Outputs:** a list of findings naming the **pattern** and field only. Excerpts are masked (first 4 characters at most) — a finding never echoes the secret it caught.

## What it detects

- Connection URIs with embedded credentials (MongoDB, Postgres)
- Private-key blocks (RSA / EC / OpenSSH / DSA)
- Known key shapes: AWS access key IDs, OpenAI-style keys, GitHub tokens and PATs, Slack tokens, `Authorization: Bearer` headers
- Credential assignments (`password` / `api_key` / `access_token` / `client_secret` / TOTP-secret assignments, name `=` value shapes)
- CONNECT-specific protected names with values (`MONGO_URL`, `DB_NAME` — both are private under the founder's database-identifier rule: the URL is a credential, the database name is private operational configuration)
- Payment-card numbers (13–19 digits passing the Luhn check)

## Evidence

- Implementation suite **66/66 passed** (re-run December 3, 2026), including screen tests in `tests/test_permissions.py` and packet-level screening exercised by the exchange tests; both real test packets (#1 and #2) passed the screen clean at creation. *(Builder-reproduced.)*

## Limits — stated plainly

- The screen is a **mechanical first line**. A clean screen proves no *known secret shape* was present; it does not prove a packet is safe. Novel encodings, split values, images of secrets, and non-secret private data (a student's name is not secret-shaped) are outside its reach.
- Human review remains mandatory: every packet that matters passes the Draft → Review → Approve workflow, and §6 judgment calls belong to the reviewer and the founder, not to this screen.
- The screen never stores findings' raw text; masked excerpts only.

## Versioning

Changes are versioned here, tagged with approval date and scope, and reviewed by the founder before they become the standard. New patterns are added when a real near-miss teaches one — not speculatively.
