# M&Q AI CONNECT — Status (Dec 17, 2026)

Español: [STATUS.es.md](STATUS.es.md)

**Mode: PAPER / WATCH ONLY.** Connect supervises the MNQ paper
dashboard read-only (GET only, fail-closed on non-PAPER). It cannot
arm, approve, flatten, or trade. Nothing here is live-money automation.

## What is true today

- **14 identities LOCALLY_REGISTERED** in the C5 registry
  (`state/connect_registry.json`): the 13 from earlier Dec 17
  (`muse` Dec 2 plus A1–A9 dashboard roles `director`, `market-data`,
  `dom`, `footprint-delta`, `volume-candle`, `market-structure`,
  `cross-market`, `validator`, `sentinel` and reporting identities
  `supervisor`, `analyst`, `moose`) **plus `zelator`** (independent
  reviewer), whose key is now ISSUED/pinned. Each holds its own
  Ed25519 key; private seeds live outside the repo
  (`~/.mqconnect-keys/`, mode 0600), public keys are pinned in
  `src/mqconnect/issued_keys.json`.
- **Founder + Zelator keys: ISSUED/pinned Dec 17, 2026.** Per Josue's
  ruling that day ("Muse makes the Connect keys; I'm the final
  approval"; go-ahead 7:45 AM ET), Muse generated both locally;
  only the public halves are in this repo
  (`src/mqconnect/trusted_keys.json`: founder anchor + Zelator
  reviewer anchor). Founder fingerprint
  `6e91e140c39ec03a8871574ae8dc84da934f5cb25f33e1bdc844e40b166e1b60`;
  Zelator fingerprint
  `bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528`.
- **LOCALLY_REGISTERED / ISSUED is not LIVE_CONNECTED.** **0 agents
  are LIVE_CONNECTED**; no verified two-way live exchange is claimed
  from local registration or key pinning alone. Zelator's ceiling is
  LOCALLY_REGISTERED: as reviewer he **cannot self-review**
  `register_live` (self-review is refused in code), and live
  registration still requires proof of possession, an unconditional
  PASS verdict from an independent reviewer, and signed founder
  authorization naming the agent.
- **Signed supervisor reporting works and verifies.** The committed
  sample `SUPERVISOR-REPORT-SAMPLE-2026-12-17.json` verifies against
  the pinned supervisor public key:

      python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
      # VERIFIED role=supervisor fingerprint=83026ecd…  (exit 0)

- **Local supervisor loop: OPERATIONAL (Dec 17, 2026 proof).**
  `python3 scripts/supervisor_loop.py --iterations 3 --interval 5`
  ran 3 watch-only GETs of the paper dashboard status endpoint;
  each report was signed by the supervisor role key, verified
  against the pinned public key, and a tampered copy failed
  verification. Proof: `SUPERVISOR-LOOP-PROOF-2026-12-17.json`
  (PAPER, flat, daily P&L +$96.00, automation paused, connectivity
  NOT_CONNECTED alerted honestly — live-feed truth still unproven).
  **A local loop is not an external LIVE_CONNECTED registration:**
  0 agents are LIVE_CONNECTED and the `register_live` gates
  (proof of possession, independent unconditional PASS, signed
  founder authorization) are unchanged.
- **Independent review packet:** `REVIEW-PACKET-2026-12-17.md` /
  `.json` — capability matrix (supervisor, keys, signed reports,
  registry, status EN/ES, live registration) with evidence + honest
  gaps, and signed A1–A9 report intake/verify
  (`python3 scripts/review_packet.py <A1.json> ... <A9.json>`).
  All nine signed A1–A9 reports received and verified against pinned
  keys (PR #15, Dec 17, 2026; `review-reports-2026-12-17/`). Current
  packet verdict **READY_FOR_INDEPENDENT_REVIEW_NOT_100**
  (9/9 verified; 0 LIVE_CONNECTED — not 100%). A9 (sentinel) verdict
  is **WATCH_ONLY** (read-only watch, no enforcement authority)
  pending Zelator's unconditional PASS; all agent reports carry
  `trade_permission=false`. Signed reports prove authorship, not a
  live connection; `register_live` gates are unchanged.
- **Status page EN/ES:** run `python3 dashboard/app.py`, then
  `/status` (English) or `/status/es` (Español), rendered from the
  pinned public records — no invented state.

No secret material is in this repository. Pinning these keys
connects nothing live and authorizes no trading.

## Tests

Full suite: `~/.venvs/connect/bin/python -m pytest tests/ -q`
(main `594c82c` / PR #15: 195 passed + 12 A1–A9 signed-intake tests,
per Dec 17, 2026 build record).
