import json
from pathlib import Path
from mqconnect.reports import ROLES, sign_report, verify_report
ROOT = Path(__file__).resolve().parents[1]
def test_all_roles_pinned_issued():
    issued = json.loads((ROOT/"src/mqconnect/issued_keys.json").read_text())
    for role in ROLES:
        assert issued[role]["status"] == "ISSUED" and len(issued[role]["fingerprint"]) == 64
    # Founder + Zelator issued/pinned Dec 17 2026 (founder ruling)
    assert issued["zelator"]["status"] == "ISSUED"
    assert issued["zelator"]["fingerprint"] == "bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528"
    assert issued["founder"]["status"] == "ISSUED"
    assert issued["founder"]["fingerprint"] == "6e91e140c39ec03a8871574ae8dc84da934f5cb25f33e1bdc844e40b166e1b60"
def test_signed_report_verifies_and_tamper_fails(tmp_path):
    from mqconnect.identity import KeyStore
    store = KeyStore(tmp_path); store.generate("supervisor")
    issued = {"supervisor": {"status":"ISSUED","public_key":store.public_key_b64("supervisor"),"fingerprint":store.fingerprint("supervisor")}}
    p = tmp_path/"issued.json"; p.write_text(json.dumps(issued))
    s = sign_report("supervisor", {"pnl": 96, "flat": True}, keys_dir=tmp_path)
    assert verify_report(s, issued_path=p)
    s["report"]["pnl"] = 9999
    assert not verify_report(s, issued_path=p)
def test_wrong_role_signature_fails(tmp_path):
    from mqconnect.identity import KeyStore
    store = KeyStore(tmp_path); store.generate("analyst"); store.generate("supervisor")
    issued = {r: {"status":"ISSUED","public_key":store.public_key_b64(r),"fingerprint":store.fingerprint(r)} for r in ("analyst","supervisor")}
    p = tmp_path/"issued.json"; p.write_text(json.dumps(issued))
    s = sign_report("analyst", {"x":1}, keys_dir=tmp_path); s["role"]="supervisor"
    assert not verify_report(s, issued_path=p)
