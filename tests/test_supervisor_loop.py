"""Local supervisor loop proof: GET -> sign -> pinned verify -> tamper fail.

Dec 17, 2026. Uses a temp supervisor key + temp issued file (no real
seed read). The loop is watch-only PAPER and claims no LIVE_CONNECTED.
"""
import copy
import json

import pytest

import mqconnect.reports as reports
from mqconnect.identity import KeyStore
from mqconnect.supervisor import (
    DashboardSupervisor,
    SupervisorRefusal,
    run_supervision_loop,
)
from mqconnect.status import build_status, render_status_html
from test_supervisor import STATUS


@pytest.fixture()
def loop_env(tmp_path, monkeypatch):
    store = KeyStore(tmp_path)
    store.generate("supervisor")
    issued = {"supervisor": {"status": "ISSUED",
                             "public_key": store.public_key_b64("supervisor"),
                             "fingerprint": store.fingerprint("supervisor")}}
    p = tmp_path / "issued.json"
    p.write_text(json.dumps(issued))
    monkeypatch.setattr(reports, "_ISSUED", p)
    calls = []
    def fetch(url):
        calls.append(url)
        return copy.deepcopy(STATUS)
    return DashboardSupervisor(fetch=fetch), calls, tmp_path


def test_loop_three_iterations_verify_and_tamper_fails(loop_env):
    sup, calls, keys = loop_env
    proof = run_supervision_loop(iterations=3, supervisor=sup, keys_dir=keys)
    assert len(calls) == 3
    assert all(c.endswith("/api/paper-bridge/status") for c in calls)
    assert proof["verified_against_pinned_key"] is True
    assert proof["tamper_check"] == "FAILED_AS_REQUIRED"
    assert proof["live_connected_claim"] is False
    assert proof["mode"] == "PAPER_WATCH_ONLY"
    for signed in proof["signed_reports"]:
        assert reports.verify_report(signed)
        bad = copy.deepcopy(signed)
        bad["report"]["daily_pnl"] = -999999.0
        assert not reports.verify_report(bad)


def test_loop_refuses_non_paper_and_bad_iterations(loop_env):
    sup, _, keys = loop_env
    live = copy.deepcopy(STATUS); live["environment"] = "LIVE"
    bad_sup = DashboardSupervisor(fetch=lambda url: copy.deepcopy(live))
    with pytest.raises(SupervisorRefusal):
        run_supervision_loop(iterations=1, supervisor=bad_sup, keys_dir=keys)
    with pytest.raises(SupervisorRefusal):
        run_supervision_loop(iterations=0, supervisor=sup, keys_dir=keys)


def test_status_loop_operational_honest_en_es():
    st = build_status()
    assert st["live_connected"] == []  # local loop != external live
    en, es = render_status_html("en"), render_status_html("es")
    assert "Local supervisor loop operational" in en
    assert "not an external LIVE_CONNECTED" in en
    assert "Bucle local del supervisor operativo" in es
    assert "no es un LIVE_CONNECTED externo" in es
