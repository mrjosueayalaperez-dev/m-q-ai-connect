# M&Q AI CONNECT — Status (Dec 17, 2026)

Español: [STATUS.es.md](STATUS.es.md)

**Mode: PAPER / WATCH ONLY.** Connect supervises the MNQ paper
dashboard read-only (GET only, fail-closed on non-PAPER). It cannot
arm, approve, flatten, or trade. Nothing here is live-money automation.

## What is true today

- **13 identities LOCALLY_REGISTERED** in the C5 registry
  (`state/connect_registry.json`): `muse` (Dec 2) plus 12 roles issued
  Dec 17 per founder permission — A1–A9 dashboard roles (`director`,
  `market-data`, `dom`, `footprint-delta`, `volume-candle`,
  `market-structure`, `cross-market`, `validator`, `sentinel`) and the
  reporting identities `supervisor`, `analyst`, `moose`. Each holds its
  own Ed25519 key; private seeds live outside the repo
  (`~/.mqconnect-keys/`, mode 0600), public keys are pinned in
  `src/mqconnect/issued_keys.json`.
- **LOCALLY_REGISTERED is not LIVE_CONNECTED.** No agent is
  LIVE_CONNECTED; no verified two-way live exchange is claimed from
  local registration alone.
- **Signed supervisor reporting works and verifies.** The committed
  sample `SUPERVISOR-REPORT-SAMPLE-2026-12-17.json` verifies against
  the pinned supervisor public key. Check it yourself (public key only,
  no secret involved):

      python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
      # VERIFIED role=supervisor fingerprint=83026ecd…  (exit 0)
      # Any tampering prints FAILED and exits 1.

- **Status page EN/ES:** run `python3 dashboard/app.py`, then
  `/status` (English) or `/status/es` (Español). Both are rendered
  from the pinned public records above — no invented state.

## UNISSUED — founder-hand only, by design

- **Founder master key: UNISSUED.** Josue generates it by his own hand
  only (`FOUNDER-KEY.md`); nobody generates it for him and the private
  half never enters chat, email, or this repo. Until he does,
  `register_live` fails closed — correct and safe.
- **Zelator key: UNISSUED.** His key is his to supply; no agent may
  invent or pin a key for another party.

No new keys were issued by the status/verify work, and no secret
material is in this repository.

## Tests

Full suite: `~/.venvs/connect/bin/python -m pytest tests/ -q`
(baseline at main `7ebc3cc`: 182 passed; this change adds the
pinned-key e2e, verify-CLI, and EN/ES status tests).
