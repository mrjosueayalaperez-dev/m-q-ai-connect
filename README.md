# M&Q AI CONNECT

The shared intelligence and coordination layer for the M&Q ecosystem:
structured, fingerprinted, founder-relayed agent communication under the
adopted Rev5 Combined Interface Specification.

CONNECT is **not** one giant AI and **not** the MNQ trading system. It
contains no trading code paths, no credentials, and no cross-product
data access. Products keep their own identity, data, and databases;
CONNECT moves only authorized engineering packets (spec §6).

## Status (honest, per the charter ladder)

- Rev5 specification: ADOPTED Dec 2, 2026, frozen as reference
  (`reference/rev5/`, fingerprints verified — see
  `reference/VERIFICATION.md`).
- This repository: BUILT + LOCALLY TESTED on branch
  `feature/two-way-communication-2026-12-02`. Nothing here is
  LIVE-CONNECTED: the founder relay remains the only transport, and no
  agent is claimed connected or operational on local evidence.
- Communication test #1 (Muse → Zelator, founder relay): outbound
  packet issued Dec 2, 2026; Zelator's VERDICT packet is still pending.
  It is not modified or replaced by anything in this repository.

## Layout

- `reference/rev5/` — adopted spec, envelope schema, reference validator (copies; originals frozen elsewhere).
- `src/mqconnect/` — envelope library, exchange engine, agent registry, permissions, audit chain, relay transport, verdict workflow, simulated counterparty.
- `dashboard/` — local Connect view (exchange, audit chain, registry).
- `demo/` — runnable local demonstration (simulated round trip + founder-relay export/import cycle).
- `tests/` — full local suite (pytest).

## Run

    ~/.venvs/connect/bin/python -m pytest tests/ -q        # test suite
    ~/.venvs/connect/bin/python demo/run_demo.py           # build demo state
    ~/.venvs/connect/bin/python dashboard/app.py           # http://127.0.0.1:8765
