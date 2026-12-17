"""E2E: committed signed supervisor sample vs the PINNED supervisor key,
the verify CLI, and the EN/ES status page (Dec 17, 2026).

No private key is read here: verification uses only the public key
pinned in src/mqconnect/issued_keys.json. Founder/Zelator ISSUED/pinned
Dec 17, 2026; 0 LIVE_CONNECTED.
"""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from mqconnect.reports import verify_report
from mqconnect.status import build_status, render_status_html

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "SUPERVISOR-REPORT-SAMPLE-2026-12-17.json"


def test_committed_sample_verifies_against_pinned_supervisor_key():
    signed = json.loads(SAMPLE.read_text())
    issued = json.loads((ROOT / "src/mqconnect/issued_keys.json").read_text())
    assert signed["role"] == "supervisor"
    assert signed["fingerprint"] == issued["supervisor"]["fingerprint"]
    assert signed["report"]["environment"] == "PAPER"  # paper/watch only
    assert verify_report(signed)  # default = pinned issued_keys.json
    tampered = copy.deepcopy(signed)
    tampered["report"]["daily_pnl"] = 999999.0
    assert not verify_report(tampered)


def test_verify_cli_exit_codes(tmp_path):
    ok = subprocess.run(
        [sys.executable, str(ROOT / "scripts/verify_report.py"), str(SAMPLE)],
        capture_output=True, text=True)
    assert ok.returncode == 0 and "VERIFIED role=supervisor" in ok.stdout
    bad = json.loads(SAMPLE.read_text())
    bad["report"]["daily_trades"] = 999
    p = tmp_path / "tampered.json"
    p.write_text(json.dumps(bad))
    no = subprocess.run(
        [sys.executable, str(ROOT / "scripts/verify_report.py"), str(p)],
        capture_output=True, text=True)
    assert no.returncode == 1 and "FAILED" in no.stderr
    missing = subprocess.run(
        [sys.executable, str(ROOT / "scripts/verify_report.py"),
         str(tmp_path / "nope.json")], capture_output=True, text=True)
    assert missing.returncode == 2


def test_status_truth_locally_registered_vs_issued_anchors():
    st = build_status()
    assert "supervisor" in st["locally_registered"]
    assert "zelator" in st["locally_registered"]  # reviewer, ceiling local
    assert len(st["locally_registered"]) == 14  # earlier 13 + zelator
    assert st["live_connected"] == []  # local != live, claimed nowhere
    assert st["unissued_anchors"] == []
    assert st["founder_status"] == "ISSUED"
    assert st["zelator_status"] == "ISSUED"
    assert st["founder_fingerprint"] == "6e91e140c39ec03a8871574ae8dc84da934f5cb25f33e1bdc844e40b166e1b60"
    assert st["zelator_fingerprint"] == "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528"
    assert st["mode"] == "PAPER_WATCH_ONLY"


def test_status_page_en_es():
    en, es = render_status_html("en"), render_status_html("es")
    for page in (en, es):
        assert "LOCALLY_REGISTERED" in page and "ISSUED" in page
        assert "supervisor" in page and "Zelator" in page
        assert "bc9cdbe4" in page and "6e91e140" in page
    assert "Paper / watch only" in en and "No agent is LIVE_CONNECTED" in en
    assert "Solo papel" in es and "Ningún agente" in es


def test_dashboard_status_routes():
    spec = importlib.util.spec_from_file_location(
        "connect_dashboard", ROOT / "dashboard/app.py")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    assert "/status" in app.ROUTES and "/status/es" in app.ROUTES
    assert "LOCALLY_REGISTERED" in app.ROUTES["/status"]()
    assert "ISSUED" in app.ROUTES["/status/es"]()
