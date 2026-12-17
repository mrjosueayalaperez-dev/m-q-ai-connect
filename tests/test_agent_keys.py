import json
from pathlib import Path
from mqconnect.reports import ROLES, sign_report, verify_report
ROOT = Path(__file__).resolve().parents[1]
def test_all_roles_pinned_issued():
    issued = json.loads((ROOT/"src/mqconnect/issued_keys.json").read_text())
    for role in ROLES:
        assert issued[role]["status"] == "ISSUED" and len(issued[role]["fingerprint"]) == 64
    assert issued["zelator"]["status"] == "UNISSUED"  # his key is his to supply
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
