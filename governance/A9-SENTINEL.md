# A9 Sentinel — Eight Watch/Report Responsibilities

Founder-approved Dec 20, 2026: finish the A9 agent, make it real
smart, test against what is built. One Sentinel agent with eight
clearly separated responsibilities — not eight overlapping agents.

## Responsibilities
1. **Risk Monitor** — configured risk limits ($369/trade incl.
   fees/slippage, $600/day paper), approaching/breached flags.
2. **Position Watcher** — open paper position, exposure (1 MNQ, no
   stacking), duration, unrealized vs cap.
3. **Rule Compliance Monitor** — deviations from founder-approved
   Strategy B rules (entry windows 09:30–15:15 / 18:00–03:45 ET,
   bracket geometry, Analyst cap).
4. **Market Condition Watcher** — volatility / abnormal movement
   flags (AI INTERPRETATION, never a trade call).
5. **Feed Health Monitor** — stale/delayed supplied tape, missing
   updates, inconsistent timestamps; DELAYED/STALE labels, never
   dressed as real-time CME.
6. **Safety Watchdog** — kill-switch, automation state, broker
   connection state, unauthorized permission changes.
7. **Incident Reporter** — timestamped evidence records with
   VERIFIED / ESTIMATED / DELAYED / PROPOSED / UNVERIFIABLE /
   AI INTERPRETATION labels, disagreements stated.
8. **Independent Escalation Monitor** — escalates critical findings
   to the founder; overrides nobody.

## Authority boundaries (hard)
- Mode: **WATCH_ONLY**. `trade_permission = false`.
- No order placement or modification. No broker access or execution
  authority. No deployment or configuration authority.
- No self-approval or permission escalation.
- Founder retains final decision-making authority. Paper only.

## Registration status
- Founder approved A9 live registration Dec 20, 2026 (watch/report
  only). Registration (`register_live`) still requires Zelator's
  **unconditional PASS** as independent reviewer; a conditional or
  watch-only verdict does not register. Until that PASS is received
  and registration verified, A9 remains **LOCALLY_REGISTERED, not
  LIVE_CONNECTED**. No PASS is forged or self-issued.

## Implementation
Dashboard backend `backend/sentinel/` (pure read-only evaluator,
stdlib only, no I/O, no execution path), wired into
`GET /api/agent-context` (A9 entry carries `sentinel.roles`,
`sentinel.incidents`, `sentinel.escalation`), displayed EN/ES in
Connect Oversight. Tests: `test_sentinel_readonly.py`,
`test_sentinel_eight_roles_dec20.py`.
