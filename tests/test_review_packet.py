"""Independent review packet: matrix honesty + A1-A9 signed intake.

Dec 17, 2026. Temp keys only (no real seed read). The packet must
never claim 100% while 0 agents are LIVE_CONNECTED, and tampered /
malformed / duplicate agent reports must be INVALID, never counted.
"""
import copy
import json

from mqconnect.identity import KeyStore
from mqconnect.reports import sign_report
from mqconnect.review_packet import (
    AGENT_ROLES, build_packet, capability_matrix, intake_reports,
    render_packet_md)


def _env(tmp_path):
    store = KeyStore(tmp_path)
    issued = {}
    for role in AGENT_ROLES.values():
        store.generate(role)
        issued[role] = {"status": "ISSUED",
                        "public_key": store.public_key_b64(role),
                        "fingerprint": store.fingerprint(role)}
    p = tmp_path / "issued.json"
    p.write_text(json.dumps(issued))
    return p


def _signed(agent, tmp_path, **over):
    report = {"agent_id": agent, "verdict": "WATCH_ONLY",
              "summary": f"{agent} report", "evidence": ["tests/"],
              "gaps": ["not live"]}
    report.update(over)
    return sign_report(AGENT_ROLES[agent], report, keys_dir=tmp_path)


def test_matrix_honest_counts_and_gaps():
    rows = {r["capability"]: r for r in capability_matrix()}
    assert rows["Registry (C5, local record)"]["state"] == \
        "14_LOCALLY_REGISTERED"
    assert rows["Live registration (register_live)"]["state"] == \
        "0_LIVE_CONNECTED"
    assert "self-review" in \
        rows["Live registration (register_live)"]["gap"]
    assert all(r["evidence"] and r["gap"] for r in rows.values())


def test_packet_without_reports_is_incomplete_not_100():
    packet = build_packet([])
    assert packet["verdict"] == "INCOMPLETE"
    assert packet["verified_agents"] == []
    assert len(packet["locally_registered"]) == 14
    assert packet["live_connected"] == []
    md = render_packet_md(packet)
    assert "14 LOCALLY_REGISTERED, 0 LIVE_CONNECTED" in md
    assert "Resumen (ES)" in md and "no es 100%" in md


def test_all_nine_verified_still_not_100_while_zero_live(tmp_path):
    issued = _env(tmp_path)
    signed = [_signed(a, tmp_path) for a in AGENT_ROLES]
    packet = build_packet(signed, issued_path=issued)
    assert len(packet["verified_agents"]) == 9
    assert packet["verdict"] == "READY_FOR_INDEPENDENT_REVIEW_NOT_100"


def test_tampered_malformed_duplicate_are_invalid(tmp_path):
    issued = _env(tmp_path)
    good = _signed("A1", tmp_path)
    tampered = _signed("A2", tmp_path)
    tampered["report"]["summary"] = "forged"
    malformed = _signed("A3", tmp_path, verdict="PERFECT", evidence=[])
    wrong_agent = _signed("A4", tmp_path, agent_id="A5")
    intake = intake_reports(
        [good, copy.deepcopy(good), tampered, malformed, wrong_agent],
        issued_path=issued)
    assert intake["A1"]["state"] == "INVALID"  # duplicate poisons slot
    assert intake["A2"]["state"] == "INVALID"
    assert intake["A3"]["state"] == "INVALID"
    assert intake["A4"]["state"] == "INVALID"
    assert intake["A9"]["state"] == "MISSING"
