# MNQ Technology Operations — Architecture & Integration Report
Jan 1, 2027 · Controlled development + paper testing ONLY · Draft PR, founder merges
PAPER ONLY · Strategy B frozen · 1 MNQ · $369/-$600 · trading_permission=false
live_order_authorization=false · autonomous_production_modifications=false

## Identifier verification
T1/T2/T3 checked against M&Q AI Connect: GitHub search_code `repo:mrjosueayalaperez-dev/m-q-ai-connect T1` = 0 results; CAPABILITY-REGISTRY (a0c9952) and integration register use A1-A9, Z1-Z3, G1-G3, K1, M1-M3, C1. **No conflict.** Asserted in code + test.

## Roles
- T1 Ops Watch: read-only probes, incident detection, hash-chained audit log, founder escalation. No Connect dependency — works if Connect fails.
- T2 Ops Engineer: diagnostics + repair *proposals* only (`applies_automatically=False`, founder required). PR-only repairs.
- T3 Independent Validator: separate module/state, re-derives verdict, operational acceptance PENDING until gate met. Zelator final review.
Separate from A1-A9 trading intelligence; coordinates with Connect via audit/incident records (no keys issued in this PR; Connect 0 live-connected unchanged).

## Command Center
Bilingual EN/ES mobile static HTML (`command-center-en/es.html`): health, agent status, connectivity/heartbeat timestamps, incidents, diagnostics, proposed repairs, recovery verification, opex, validation. Stale heartbeat >300s can never render OPERATIONAL.

## Adapters (read-only; simulated where no permission, labeled)
GitHub, Render, Vercel, Supabase, MongoDB, Temporal, OpenAI, NinjaTrader Sim101, TradingView Paper, Discord, University. No credentials accepted by design.

## Before / after health (Jan 1 2027 live reads)
Before: no unified ops view; blockers scattered. After (this package, simulated adapters + verified baseline): github/render/openai/university OPERATIONAL; temporal/ninjatrader_sim101/tradingview_paper BLOCKED; discord OFFLINE; vercel/supabase/mongodb UNVERIFIED. Backend verified PAPER flat paused, ATI bridge_online=false heartbeat null, TV armed=false can_place_orders=false. **No system newly claimed operational.**

## Tests
14/14 unittest pass: id conflict, safety flags, honest baseline, stale heartbeat, simulated failures all providers, Connect-outage independence, audit tamper, proposals never apply, journal dup/missing, validator PENDING, 14-day/5-session gate, EN/ES mobile, backup/restore simulated, notification failure escalation. Isolated only; production untouched.

## Security / permission audit
No secrets in code, no credential inputs, no network writes, no order/arm/deploy/purchase paths, proposals founder-gated, audit hash-chain tamper-evident, least privilege (read-only/simulated). Residual: real probes need founder-approved read-only tokens per provider — not in this PR.

## Costs (assumptions labeled, from Jan 1 research)
Incremental TechOps $0-75/mo on existing stack; Render ~$7/service; Temporal pay-go; GitHub free; specialist break-fix $150-250/hr on demand. No purchase authorized.

## Blockers / acceptance
Ninja heartbeat screenshot + host link; TV Pine secret/alert NOT_ARMED; Discord webhook (founder hand); Temporal correlation/worker; Supabase/Vercel/Mongo probe permissions; 14 consecutive green days incl ≥5 sessions before commercial launch request. Zelator: Architecture PASS, operational acceptance PENDING.
