"""Register per-role agent keys (founder permission Dec 17, 2026).
Generates seeds into ~/.mqconnect-keys/ (0600, outside repo) if absent,
pins PUBLIC keys in issued_keys.json, registers roles LOCALLY in C5 state.
Founder master key is NOT generated here — see FOUNDER-KEY.md.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mqconnect.identity import KeyStore, DEFAULT_KEYS_DIR
from mqconnect.reports import ROLES
from mqconnect.connect_registry import ConnectRegistry

root = Path(__file__).resolve().parents[1]
issued_path = root / "src/mqconnect/issued_keys.json"
issued = json.loads(issued_path.read_text())
store = KeyStore(DEFAULT_KEYS_DIR)
reg = ConnectRegistry(root / "state/connect_registry.json")
evidence = "Founder permission Dec 17 2026 4:19 AM ET: each agent its own key; generated locally, private seed in ~/.mqconnect-keys 0600, public pinned"
for role, title in ROLES.items():
    if not store.has(role):
        store.generate(role)
    issued[role] = {"status": "ISSUED", "algorithm": "Ed25519",
        "public_key": store.public_key_b64(role),
        "fingerprint": store.fingerprint(role),
        "issued": "2026-12-17", "channel": evidence}
    try:
        reg.register_local(role, title, public_key_fingerprint=store.fingerprint(role), evidence=evidence)
    except Exception as e:
        print(role, "registry:", e)
    print(role, store.fingerprint(role))
issued_path.write_text(json.dumps(issued, indent=2) + "\n")
