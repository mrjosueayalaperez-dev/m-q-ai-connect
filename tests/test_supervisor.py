"""Connect supervisor: read-only paper supervision, fail-closed."""
import copy

import pytest

from mqconnect.supervisor import (
    DAILY_MAX_LOSS,
    DashboardSupervisor,
    SupervisorRefusal,
)

STATUS = {
    "environment": "PAPER",
    "risk": {
        "automation_paused": False, "kill_switch": False,
        "daily_pnl": 96.0, "daily_trades": 3, "max_daily_loss": -300.0,
        "risk_approval_status": "APPROVED",
        "risk_approval": {"expires_at": "2026-12-17T09:00:00+00:00"},
    },
    "paper": {"position": {"side": None, "qty": 0}, "journal_entries": 15523},
    "analyst": {"provider_status": "CONNECTED", "reviews_recorded": 510},
    "connectivity": {"provider": "CONNECTED"},
}


def sup(payload):
    calls = []
    def fetch(url):
        calls.append(url)
        return copy.deepcopy(payload)
    return DashboardSupervisor(fetch=fetch), calls


def test_reads_paper_status_truthfully():
    s, calls = sup(STATUS)
    r = s.check()
    assert calls == ["https://mnq-scalp-stacks-backend.onrender.com"
                     "/api/paper-bridge/status"]  # one GET, nothing else
    assert r.flat and r.daily_pnl == 96.0 and r.daily_trades == 3
    assert r.max_daily_loss == DAILY_MAX_LOSS == -300.0
    assert r.journal_entries == 15523 and r.analyst_status == "CONNECTED"
    assert r.alerts == []  # approved, connected, flat: nothing to flag
    assert "PAPER supervision" in r.summary()


def test_refuses_non_paper_fail_closed():
    bad = copy.deepcopy(STATUS); bad["environment"] = "LIVE"
    with pytest.raises(SupervisorRefusal):
        sup(bad)[0].check()
    missing = copy.deepcopy(STATUS); del missing["environment"]
    with pytest.raises(SupervisorRefusal):
        sup(missing)[0].check()


def test_alerts_on_wrong_daily_limit_and_lockout():
    bad = copy.deepcopy(STATUS)
    bad["risk"]["max_daily_loss"] = -100.0  # the Dec 16 bug
    bad["risk"]["daily_pnl"] = -300.0
    r = sup(bad)[0].check()
    assert any("founder ruling" in a for a in r.alerts)
    assert any("lockout" in a for a in r.alerts)


def test_alerts_open_position_without_approval_and_kill():
    bad = copy.deepcopy(STATUS)
    bad["paper"]["position"] = {"side": "LONG", "qty": 1}
    bad["risk"]["kill_switch"] = True
    bad["risk"]["risk_approval_status"] = "UNAPPROVED"
    r = sup(bad)[0].check()
    assert not r.flat
    assert any("position open" in a for a in r.alerts)
    assert any("kill switch" in a for a in r.alerts)


def test_missing_fields_unknown_never_invented():
    r = sup({"environment": "PAPER"})[0].check()
    assert r.daily_pnl is None and r.risk_approval_status == "UNKNOWN"
    assert "UNKNOWN" in r.summary()


def test_alerts_disconnected_feed_and_unpaused_without_approval():
    # The Dec 17, 2026 live shape: flat, +$96, approval expired,
    # automation not paused, connectivity NOT_CONNECTED. Neither fact
    # may pass silently.
    live = copy.deepcopy(STATUS)
    live["connectivity"] = {"provider": "NOT_CONNECTED"}
    live["risk"]["risk_approval_status"] = "UNAPPROVED"
    r = sup(live)[0].check()
    assert any("connectivity NOT_CONNECTED" in a for a in r.alerts)
    assert any("not paused" in a for a in r.alerts)


def test_signed_report_wiring_verifies(tmp_path, monkeypatch):
    # Supervisor check -> sign with supervisor role key -> verify
    # against pinned issued_keys. Uses a temp key + temp issued file.
    import json as _json

    import mqconnect.reports as reports
    from mqconnect.identity import KeyStore
    from mqconnect.supervisor import signed_supervision_report

    store = KeyStore(tmp_path)
    store.generate("supervisor")
    issued = {"supervisor": {"status": "ISSUED",
                             "public_key": store.public_key_b64("supervisor"),
                             "fingerprint": store.fingerprint("supervisor")}}
    p = tmp_path / "issued.json"
    p.write_text(_json.dumps(issued))
    monkeypatch.setattr(reports, "_ISSUED", p)
    s, calls = sup(STATUS)
    signed = signed_supervision_report(s, keys_dir=tmp_path)
    assert calls and signed["role"] == "supervisor"
    assert signed["report"]["daily_pnl"] == 96.0
    assert reports.verify_report(signed, issued_path=p)
