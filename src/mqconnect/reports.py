"""Signed, role-attributed agent reports (founder order Dec 17, 2026).

Each agent role holds its own Ed25519 keypair (private seed in
~/.mqconnect-keys/, mode 0600, never in repo/chat; public key pinned in
issued_keys.json). A report is signed by its role so Connect knows who
reported what. Verification fails closed on unknown/unissued roles.
"""
from __future__ import annotations
import base64, json
from pathlib import Path
from .identity import KeyStore, ed25519_verify, b64d, public_key_fingerprint

ROLES = {
 "director": "A1 Intelligence Director",
 "dom": "A3 DOM Intelligence",
 "market-structure": "A6 Market Structure Intelligence",
 "sentinel": "A9 Risk & Execution Sentinel (proposed ninth)",
 "supervisor": "Connect Supervisor (dashboard watch & report)",
 "analyst": "Analyst AI (proposal-only review)",
 "market-data": "A2 Market Data",
 "footprint-delta": "A4 Footprint & Delta",
 "volume-candle": "A5 Volume & Candle",
 "cross-market": "A7 Cross-Market",
 "validator": "A8 Independent Validator",
 "moose": "Moose — Lead Developer (Muse building)",
 "zelator": "Zelator — Strategy & Independent Review (reviewer; ceiling LOCALLY_REGISTERED, cannot self-review)",
 "founder": "Founder (Josue Ayala-Perez) — final approval",
}
_ISSUED = Path(__file__).with_name("issued_keys.json")

def _canonical(role: str, report: dict) -> bytes:
    return b"MQCONNECT-REPORT-V1\n" + role.encode() + b"\n" + json.dumps(
        report, sort_keys=True, separators=(",", ":")).encode()

def sign_report(role: str, report: dict, keys_dir=None) -> dict:
    from .identity import DEFAULT_KEYS_DIR, ed25519_sign
    store = KeyStore(keys_dir or DEFAULT_KEYS_DIR)
    sig = ed25519_sign(store.load_seed(role), _canonical(role, report))
    return {"role": role, "report": report,
            "signature": base64.b64encode(sig).decode(),
            "fingerprint": store.fingerprint(role)}

def verify_report(signed: dict, issued_path=None) -> bool:
    try:
        role, report = signed["role"], signed["report"]
        entry = json.loads(Path(issued_path or _ISSUED).read_text())[role]
        if entry.get("status") != "ISSUED" or not entry.get("public_key"):
            return False
        public = b64d(entry["public_key"])
        if public_key_fingerprint(public) != entry.get("fingerprint"):
            return False
        if signed.get("fingerprint") != entry["fingerprint"]:
            return False
        return ed25519_verify(public, _canonical(role, report),
                              base64.b64decode(signed["signature"]))
    except Exception:
        return False
