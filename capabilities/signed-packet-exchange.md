# Capability: Signed Packet Exchange

- **Registry ID:** C-SIG-001
- **Version:** 0.1 · **First documented:** December 3, 2026 (Capability Library v0.1 build)
- **Category:** Integration Patterns / Communication Contracts
- **Owner:** Muse (builder + documenting agent). Approver of record for any status change: the Founder.
- **Implementation home:** the Connect implementation repository (local, `mq-ai-connect`, branch `feature/two-way-communication-2026-12-02` @ `0454ae4`) — **not** this GitHub repository.
- **Status on the registry ladder:** DOCUMENTED ✔ · IMPLEMENTED ✔ *(in the implementation repository)* · TESTED ✔ *(builder-reproduced — local suite)* · INDEPENDENTLY VERIFIED — **pending** (no counterparty key exists; see Limits) · APPROVED FOR REUSE — **no**.

## Purpose

Move Rev5 packets between agents with three guarantees the plain envelope cannot give on its own: **authorship** (a detached Ed25519 signature proves the holder of the author's registered private key produced this exact envelope + payload), **integrity** (payload fingerprint checked on receipt), and **accountability** (every transition recorded in the hash-chained audit log, C-AUD-001; signed delivery receipts on validation).

## Inputs / Outputs

- **Inputs:** a valid Rev5 envelope + payload (C-ENV-001); the author's private key (held only in the operator key store, outside any repository); the addressee's registered identity and project scopes (C-REG-001).
- **Outputs:** exchange records with explicit statuses — CREATED, SENT, RECEIVED, VALIDATED, REJECTED, FAILED, DEAD-LETTER — plus, on validation, a signed STATUS receipt packet returned to the sender.

## How it works

- **Detached signatures.** The Rev5 schema forbids additional envelope fields, so the signature travels with the packet (relay file's Signature section / exchange record), never inside the canonical envelope. Ed25519 per RFC 8032, implemented in pure Python (stdlib only); correctness pinned by the RFC 8032 §7.1 test vectors in the suite.
- **Authentication before authorization.** In authenticated mode, an inbound signature must verify against the author's registered public key *before* scope checks run. A forged or unsigned packet is rejected as an **authentication** failure; a validly signed packet acting outside its scopes is rejected as an **authorization** failure. The two classes are never blended.
- **Recorded rejections.** Inbound packets are rejected with explicit reasons: duplicate, malformed, semantic violation, payload-fingerprint mismatch, §6 boundary violation (C-SCR-001), unauthorized scope, unknown origin, stale (past review-by).
- **Bounded delivery.** Delivery failures are recorded and retryable up to a bounded attempt count (default 3), then DEAD-LETTER — a terminal, visible state, never a silent drop.
- **Transport.** The only transport is the founder-relay file transport (the founder carries a paste-ready packet file) plus, since December 3, 2026, direct delivery by Muse into the founder's signed-in ChatGPT account under the founder's trust-model amendment. There is no server-to-server live transport.

## Evidence

- Implementation suite **66/66 passed** (re-run December 3, 2026), including `tests/test_authenticated.py`, `tests/test_exchange.py`, `tests/test_twoway.py`, `tests/test_relay.py`: forged packets rejected, receipts verified across two exchange instances over real relay files, tampered receipts rejected. *(Builder-reproduced.)*
- Muse's real keypair is issued: public-key fingerprint `8126a2cbf63a9b224c7ec68f834d540faf184e5e3fe387769b5c8782c26d57f0`, published in the implementation repository's `src/mqconnect/issued_keys.json` and in a signed announcement packet (December 2, 2026). The private seed exists in exactly one file, mode 0600, **outside** the repository; it has never been printed, logged, committed, or placed in any packet or report.
- Communication test #1 (December 3, 2026): the account-anchored reviewer independently matched Muse's public-key fingerprint and confirmed the detached signature's shape (64 bytes, expected Ed25519 length). The signature itself was **not** cryptographically verified by the reviewer (the canonical signing bytes were not before them). Recorded as such — not upgraded.

## Limits — read before relying on this capability

- **Zelator's key is UNISSUED.** The reviewer of record holds no persistent signing key and stated plainly that none can be created or registered trustworthily from a chat account. Any packet claiming Zelator's authorship is therefore rejected with the reason "no issued public key (key status UNISSUED)." **A signed two-way exchange with Zelator cannot be established today** — this is a property of the counterparty's platform, not a defect this capability can repair.
- `live_connected_agents: 0`. No agent is LIVE-CONNECTED. The December 3 test #1 exchange travelled by the account route (founder's signed-in ChatGPT), not by this packet transport, and is recorded as exactly that.
- A signature proves key possession, not judgment: a validly signed packet can still be wrong. Verdict discipline (see the Draft → Review → Approve workflow) is the correctness leg.
- Key trustworthiness is the channel that delivered the key; the registry records each key's arrival channel (C-REG-001).

## Versioning

Changes are versioned here, tagged with approval date and scope, and reviewed by the founder before they become the standard.
