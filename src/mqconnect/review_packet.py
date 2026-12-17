"""Independent review packet for M&Q AI CONNECT (founder order Dec 17, 2026).

Purpose: let an independent reviewer (Zelator) judge the finished MNQ
agent reports against what Connect actually does today — without taking
any builder claim on faith.

- Capability matrix: each Connect capability with its evidence in this
  repo and its honest gap. Derived from the pinned public records
  (issued_keys.json / trusted_keys.json / state/connect_registry.json),
  never from invented state.
- Agent-report intake: signed A1-A9 reports are verified against the
  pinned public keys (mqconnect.reports.verify_report). A report only
  counts when the signature verifies AND the payload is well-formed
  (agent_id matches the signing role, verdict in the allowed set,
  summary/evidence/gaps present). Tampered, unsigned, wrong-role,
  duplicate, or malformed reports are recorded as INVALID, never
  silently dropped or counted.
- Honest verdict: this packet can never claim 100%. While 0 agents are
  LIVE_CONNECTED the ceiling is READY_FOR_INDEPENDENT_REVIEW (all nine
  signed reports in) or INCOMPLETE (reports missing/invalid).
  LOCALLY_REGISTERED / ISSUED is not LIVE_CONNECTED, and Zelator's
  ceiling is LOCALLY_REGISTERED (reviewer cannot self-review
  register_live).

Paper/watch only. No private seed is read here; verification uses
pinned public keys only. Nothing in this module connects anything
live or authorizes trading.
"""
from __future__ import annotations

import json
from pathlib import Path

from .reports import verify_report
from .status import build_status

# A1-A9 dashboard agent roles -> Connect signing role.
AGENT_ROLES = {
    "A1": "director",
    "A2": "market-data",
    "A3": "dom",
    "A4": "footprint-delta",
    "A5": "volume-candle",
    "A6": "market-structure",
    "A7": "cross-market",
    "A8": "validator",
    "A9": "sentinel",
}
ROLE_TO_AGENT = {role: agent for agent, role in AGENT_ROLES.items()}

ALLOWED_VERDICTS = {"PASS", "CONDITIONAL_PASS", "FAIL", "NOT_BUILT",
                    "FORMAT_ONLY", "UNVERIFIABLE", "WATCH_ONLY"}

BASELINE_MAIN = "0efdf4436f6bfad59a244fb931519c9872cba55b"  # PR #13 merge
BASELINE_TESTS = 191  # full suite at baseline main, Dec 17 2026


def capability_matrix(status: dict | None = None) -> list[dict]:
    """Connect capabilities vs evidence vs honest gap (public records)."""
    st = status or build_status()
    n_local = len(st["locally_registered"])
    n_live = len(st["live_connected"])
    return [
        {
            "capability": "Supervisor (watch & report)",
            "state": "OPERATIONAL_LOCAL",
            "evidence": [
                "src/mqconnect/supervisor.py — GET-only, fail-closed on "
                "non-PAPER, alerts are observations, cannot arm/approve/"
                "flatten/trade",
                "scripts/supervisor_loop.py + "
                "SUPERVISOR-LOOP-PROOF-2026-12-17.json — 3 iterations, "
                "each signed + verified vs pinned key, tamper failed",
                "tests/test_supervisor.py, tests/test_supervisor_loop.py",
            ],
            "gap": "Local loop only; dashboard connectivity was "
                   "NOT_CONNECTED in the proof (live-feed truth "
                   "unproven). A local loop is not an external "
                   "LIVE_CONNECTED registration.",
        },
        {
            "capability": "Per-role keys (A1-A9 + supervisor/analyst/"
                          "moose/muse/zelator/founder)",
            "state": "ISSUED_PINNED",
            "evidence": [
                "src/mqconnect/issued_keys.json — public keys + "
                "fingerprints pinned, all ISSUED",
                "src/mqconnect/trusted_keys.json — founder + Zelator "
                "reviewer anchors ISSUED/pinned Dec 17, 2026 (Muse "
                "generated locally per founder ruling; Josue final "
                "approval)",
                "tests/test_agent_keys.py, tests/test_founder_key.py",
            ],
            "gap": "Private seeds live outside the repo "
                   "(~/.mqconnect-keys/, 0600) and are never in repo/"
                   "chat — by design the reviewer cannot re-derive "
                   "them; possession is proven only by signature. "
                   "ISSUED is not LIVE_CONNECTED.",
        },
        {
            "capability": "Signed reports (role-attributed)",
            "state": "OPERATIONAL_LOCAL",
            "evidence": [
                "src/mqconnect/reports.py — Ed25519 sign/verify, "
                "canonical MQCONNECT-REPORT-V1 bytes, fail-closed on "
                "unknown/unissued role or fingerprint mismatch",
                "scripts/verify_report.py — exit 0 VERIFIED / 1 FAILED "
                "/ 2 usage; public keys only",
                "SUPERVISOR-REPORT-SAMPLE-2026-12-17.json verifies "
                "against the pinned supervisor key",
            ],
            "gap": "Only the supervisor has a committed signed-report "
                   "proof so far; A1-A9 signed reports are what this "
                   "packet intakes and judges — until they arrive "
                   "verified, agent claims are unverified.",
        },
        {
            "capability": "Registry (C5, local record)",
            "state": f"{n_local}_LOCALLY_REGISTERED",
            "evidence": [
                "state/connect_registry.json — registry of record",
                "src/mqconnect/connect_registry.py — reload "
                "revalidation against pinned trust anchors, "
                "fail-closed",
                "tests/test_connect_registry.py, "
                "tests/test_registry_persistence.py",
            ],
            "gap": "LOCALLY_REGISTERED means local identity + pinned "
                   "public key only. It is not a live connection and "
                   "proves no two-way exchange.",
        },
        {
            "capability": "Status EN/ES (honest labels)",
            "state": "OPERATIONAL_LOCAL",
            "evidence": [
                "STATUS.md / STATUS.es.md; src/mqconnect/status.py "
                "rendered from pinned public records only",
                "dashboard /status (EN) and /status/es (ES)",
                "tests/test_status_verify_e2e.py",
            ],
            "gap": "Status is only as fresh as the pinned records; "
                   "it reports local state, not live agent health.",
        },
        {
            "capability": "Live registration (register_live)",
            "state": f"{n_live}_LIVE_CONNECTED",
            "evidence": [
                "src/mqconnect/connect_registry.py register_live — "
                "only path to LIVE_CONNECTED: proof of possession + "
                "unconditional PASS from an independent reviewer "
                "(self-review refused) + signed founder authorization "
                "naming the agent; CONDITIONAL PASS does not register",
                "tests/test_register_live.py",
            ],
            "gap": "0 agents are LIVE_CONNECTED. No agent has yet "
                   "presented the full evidence bundle. Zelator's "
                   "ceiling is LOCALLY_REGISTERED: as reviewer he "
                   "cannot self-review his own register_live.",
        },
    ]


def _validate_payload(agent: str, role: str, report) -> list[str]:
    errors = []
    if not isinstance(report, dict):
        return ["report payload is not an object"]
    if report.get("agent_id") != agent:
        errors.append(f"agent_id {report.get('agent_id')!r} does not "
                      f"match signing role {role!r} ({agent})")
    if report.get("verdict") not in ALLOWED_VERDICTS:
        errors.append(f"verdict {report.get('verdict')!r} not in "
                      f"{sorted(ALLOWED_VERDICTS)}")
    if not (isinstance(report.get("summary"), str)
            and report["summary"].strip()):
        errors.append("summary missing/empty")
    if not (isinstance(report.get("evidence"), list)
            and report["evidence"]
            and all(isinstance(e, str) and e.strip()
                    for e in report["evidence"])):
        errors.append("evidence must be a non-empty list of strings")
    if not (isinstance(report.get("gaps"), list)
            and all(isinstance(g, str) for g in report["gaps"])):
        errors.append("gaps must be a list of strings (may be empty "
                      "only if truly none)")
    return errors


def intake_reports(signed_reports, issued_path=None) -> dict:
    """Verify signed A1-A9 reports; one slot per agent, fail-closed.

    Returns {agent: {role, state: VERIFIED|MISSING|INVALID, ...}}.
    Duplicates, wrong roles, bad signatures and malformed payloads are
    INVALID with reasons — never counted, never silently dropped.
    """
    slots = {agent: {"agent": agent, "role": role, "state": "MISSING",
                     "verdict": None, "summary": None, "evidence": [],
                     "gaps": [], "errors": []}
             for agent, role in AGENT_ROLES.items()}
    seen = set()
    for signed in signed_reports or []:
        role = signed.get("role") if isinstance(signed, dict) else None
        agent = ROLE_TO_AGENT.get(role)
        if agent is None:
            continue  # non-A1-A9 role: not part of this intake
        slot = slots[agent]
        if agent in seen:
            slot["state"] = "INVALID"
            slot["errors"].append("duplicate report for agent; "
                                  "intake accepts exactly one")
            continue
        seen.add(agent)
        if not verify_report(signed, issued_path=issued_path):
            slot["state"] = "INVALID"
            slot["errors"].append(
                "signature does not verify against the pinned "
                f"public key for role {role!r} (tampered, unsigned, "
                "or wrong key)")
            continue
        errors = _validate_payload(agent, role, signed.get("report"))
        if errors:
            slot["state"] = "INVALID"
            slot["errors"].extend(errors)
            continue
        report = signed["report"]
        slot.update(state="VERIFIED", verdict=report["verdict"],
                    summary=report["summary"],
                    evidence=list(report["evidence"]),
                    gaps=list(report["gaps"]),
                    fingerprint=signed.get("fingerprint"))
    return slots


def build_packet(signed_reports=None, issued_path=None,
                 status: dict | None = None) -> dict:
    """Assemble the independent review packet (dict; render separately)."""
    st = status or build_status()
    intake = intake_reports(signed_reports, issued_path=issued_path)
    verified = [a for a, s in intake.items() if s["state"] == "VERIFIED"]
    n_live = len(st["live_connected"])
    if len(verified) < len(AGENT_ROLES):
        verdict = "INCOMPLETE"
        verdict_note = (f"{len(verified)}/9 A1-A9 signed reports "
                        "verified; missing/invalid reports must arrive "
                        "signed before independent review can judge "
                        "the agents. Not 100%.")
    elif n_live == 0:
        verdict = "READY_FOR_INDEPENDENT_REVIEW_NOT_100"
        verdict_note = ("All 9 signed reports verified against pinned "
                        "keys, but 0 agents are LIVE_CONNECTED: local "
                        "registration + signed reports are not a live "
                        "connection. Reviewer judges; register_live "
                        "gates unchanged. Not 100%.")
    else:
        verdict = "READY_FOR_INDEPENDENT_REVIEW"
        verdict_note = (f"All 9 signed reports verified; {n_live} "
                        "LIVE_CONNECTED. Reviewer still judges — this "
                        "packet claims no verdict of its own.")
    return {
        "packet": "MQ-AI-CONNECT-INDEPENDENT-REVIEW",
        "date": "2026-12-17",
        "mode": "PAPER_WATCH_ONLY",
        "baseline": {"repo": "mrjosueayalaperez-dev/m-q-ai-connect",
                     "main": BASELINE_MAIN, "tests_passed": BASELINE_TESTS},
        "locally_registered": st["locally_registered"],
        "live_connected": st["live_connected"],
        "founder_status": st["founder_status"],
        "zelator_status": st["zelator_status"],
        "capability_matrix": capability_matrix(st),
        "agent_intake": intake,
        "verified_agents": sorted(verified),
        "honest_gaps": [
            "0 agents LIVE_CONNECTED; LOCALLY_REGISTERED / ISSUED is "
            "not LIVE_CONNECTED.",
            "Zelator ceiling is LOCALLY_REGISTERED — reviewer cannot "
            "self-review register_live.",
            "Supervisor proof ran with dashboard connectivity "
            "NOT_CONNECTED; live-feed truth still unproven.",
            "Private seeds never in repo/chat; possession is proven "
            "only by verified signature.",
            "Paper/watch only: Connect cannot arm, approve, flatten, "
            "or trade; nothing here authorizes live money.",
        ],
        "verdict": verdict,
        "verdict_note": verdict_note,
        "reviewer_instructions": [
            "Re-run: ~/.venvs/connect/bin/python -m pytest tests/ -q",
            "Verify the sample: python3 scripts/verify_report.py "
            "SUPERVISOR-REPORT-SAMPLE-2026-12-17.json",
            "Intake agent reports: python3 scripts/review_packet.py "
            "<A1.json> ... <A9.json> --out-md PACKET.md "
            "--out-json PACKET.json",
            "Judge each A1-A9 claim against the capability matrix "
            "evidence; a VERIFIED signature proves who said it, not "
            "that it is true.",
        ],
    }


def render_packet_md(packet: dict) -> str:
    lines = [
        "# M&Q AI CONNECT — Independent Review Packet (Dec 17, 2026)",
        "",
        "**Mode: PAPER / WATCH ONLY.** Connect supervises the MNQ paper "
        "dashboard read-only. It cannot arm, approve, flatten, or trade.",
        "",
        f"- Baseline: `{packet['baseline']['repo']}` main "
        f"`{packet['baseline']['main'][:7]}`, "
        f"{packet['baseline']['tests_passed']} tests passed",
        f"- **{len(packet['locally_registered'])} LOCALLY_REGISTERED, "
        f"{len(packet['live_connected'])} LIVE_CONNECTED**",
        f"- Founder anchor: {packet['founder_status']}; Zelator "
        f"reviewer anchor: {packet['zelator_status']} (ceiling "
        "LOCALLY_REGISTERED, cannot self-review)",
        f"- **Packet verdict: {packet['verdict']}** — "
        f"{packet['verdict_note']}",
        "",
        "## Capability matrix (evidence vs honest gap)",
        "",
        "| Capability | State | Evidence | Honest gap |",
        "|---|---|---|---|",
    ]
    for row in packet["capability_matrix"]:
        ev = "<br>".join(row["evidence"])
        lines.append(f"| {row['capability']} | {row['state']} | {ev} "
                     f"| {row['gap']} |")
    lines += ["", "## A1–A9 signed-report intake", "",
              "| Agent | Role | Intake | Verdict | Summary / errors |",
              "|---|---|---|---|---|"]
    for agent in sorted(packet["agent_intake"]):
        s = packet["agent_intake"][agent]
        detail = s["summary"] if s["state"] == "VERIFIED" else \
            "; ".join(s["errors"]) or "no signed report received yet"
        lines.append(f"| {agent} | {s['role']} | {s['state']} | "
                     f"{s['verdict'] or '—'} | {detail} |")
    lines += ["", "Report payload required per agent: "
              "`{agent_id, verdict, summary, evidence[], gaps[]}` "
              "signed by the agent's pinned role key "
              "(`mqconnect.reports.sign_report`). A VERIFIED signature "
              "proves who said it, not that it is true — judge claims "
              "against the matrix evidence above.",
              "", "## Honest gaps", ""]
    lines += [f"- {g}" for g in packet["honest_gaps"]]
    lines += ["", "## Reviewer instructions", ""]
    lines += [f"1. {i}" for i in packet["reviewer_instructions"]]
    lines += ["",
              "## Resumen (ES)",
              "",
              f"**{len(packet['locally_registered'])} "
              f"LOCALLY_REGISTERED, {len(packet['live_connected'])} "
              "LIVE_CONNECTED.** Solo papel/observación: Connect no "
              "puede armar, aprobar, cerrar posiciones ni operar. "
              "LOCALLY_REGISTERED/ISSUED no es LIVE_CONNECTED; el "
              "techo de Zelator es LOCALLY_REGISTERED y no puede "
              "auto-revisar `register_live`. Veredicto del paquete: "
              f"**{packet['verdict']}** (no es 100% mientras existan "
              "brechas). Las semillas privadas nunca van en el "
              "repositorio ni en el chat.",
              ""]
    return "\n".join(lines)


def load_signed_reports(paths) -> list[dict]:
    reports = []
    for path in paths:
        reports.append(json.loads(Path(path).read_text(encoding="utf-8")))
    return reports
