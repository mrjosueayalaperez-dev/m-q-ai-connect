# M&Q AI CONNECT

The shared intelligence and coordination layer for the M&Q ecosystem:
structured, fingerprinted, founder-relayed agent communication under the
adopted Rev5 Combined Interface Specification.

CONNECT is **not** one giant AI and **not** the MNQ trading system. It
contains no trading code paths, no credentials, and no cross-product
data access. Products keep their own identity, data, and databases;
CONNECT moves only authorized engineering packets (spec §6).

## Status (honest, per the charter ladder)

Full detail: [STATUS.md](STATUS.md) · [STATUS.es.md](STATUS.es.md)
(Dec 17, 2026).

- **PAPER / WATCH ONLY.** Connect supervises the MNQ paper dashboard
  read-only (GET only, fail-closed on non-PAPER); it cannot arm,
  approve, flatten, or trade.
- **13 identities LOCALLY_REGISTERED** (`muse` + 12 per-role keys
  issued Dec 17, 2026 per founder permission; public keys pinned in
  `src/mqconnect/issued_keys.json`, private seeds outside the repo).
  LOCALLY_REGISTERED is **not** LIVE_CONNECTED — no agent is
  live-connected and none is claimed operational on local evidence.
- **Founder master key and Zelator key: UNISSUED**, by design. The
  founder generates his by his own hand only (`FOUNDER-KEY.md`);
  Zelator's key is his to supply. `register_live` fails closed until
  then.
- Signed supervisor reports verify against the pinned supervisor key:
  `python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json`
- Rev5 specification: ADOPTED Dec 2, 2026, frozen as reference
  (`reference/rev5/`, fingerprints verified — see
  `reference/VERIFICATION.md`).

## Layout

- `reference/rev5/` — adopted spec, envelope schema, reference validator (copies; originals frozen elsewhere).
- `src/mqconnect/` — envelope library, exchange engine, agent registry, permissions, audit chain, relay transport, verdict workflow, simulated counterparty.
- `dashboard/` — local Connect view (status EN `/status`, ES `/status/es`, exchange, audit chain, registry).
- `demo/` — runnable local demonstration (simulated round trip + founder-relay export/import cycle).
- `tests/` — full local suite (pytest).

## Run

    ~/.venvs/connect/bin/python -m pytest tests/ -q        # test suite
    ~/.venvs/connect/bin/python demo/run_demo.py           # build demo state
    ~/.venvs/connect/bin/python dashboard/app.py           # http://127.0.0.1:8765/status
    python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
