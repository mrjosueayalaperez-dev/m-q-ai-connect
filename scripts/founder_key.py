#!/usr/bin/env python3
"""Founder master key — run BY THE FOUNDER, on the founder's own machine.

Stdlib only. The private seed is written to ~/.mqconnect-founder/
(mode 0600, outside any repo) and is NEVER printed. Only the public
key, its fingerprint, and signatures ever leave this script.

  python3 scripts/founder_key.py generate
      Create the keypair (refuses to overwrite). Prints PUBLIC_KEY_B64
      and FINGERPRINT_SHA256 — those two lines are safe to send Muse.
  python3 scripts/founder_key.py show-public
      Re-print the public key + fingerprint (e.g. to verify a pin).
  python3 scripts/founder_key.py sign-authorization AGENT FINGERPRINT ARTIFACT_SHA256
      Print the detached signature for one founder authorization.
      Muse supplies the three values; the signature is safe to send back.

If the seed file is lost, the anchor is dead: generate a fresh key and
re-pin by reviewed PR. Old signatures will not verify under the new key.
"""
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mqconnect.identity import KeyStore, ed25519_sign  # noqa: E402
from mqconnect.connect_registry import founder_authorization_signing_bytes  # noqa: E402

FOUNDER_DIR = Path.home() / ".mqconnect-founder"
SLUG = "founder"


def _print_public(store: KeyStore) -> None:
    print(f"PUBLIC_KEY_B64={store.public_key_b64(SLUG)}")
    print(f"FINGERPRINT_SHA256={store.fingerprint(SLUG)}")
    print("Send Muse ONLY the two lines above. Never send the seed file.")


def main(argv: list[str], keys_dir: Path = FOUNDER_DIR) -> int:
    store = KeyStore(keys_dir)
    cmd = argv[1] if len(argv) > 1 else "generate"
    if cmd == "generate":
        if store.has(SLUG):
            print("A founder key already exists — refusing to overwrite it.")
            print("Run 'show-public' to see its public key.")
            return 1
        store.generate(SLUG)
        print(f"Founder key created. Private seed: {keys_dir}/{SLUG}.ed25519.seed (0600)")
        print("Back that file up somewhere only you control. Never chat/repo/email it.")
        _print_public(store)
        return 0
    if cmd == "show-public":
        if not store.has(SLUG):
            print("No founder key yet — run 'generate' first.")
            return 1
        _print_public(store)
        return 0
    if cmd == "sign-authorization":
        if len(argv) != 5:
            print("usage: sign-authorization AGENT FINGERPRINT ARTIFACT_SHA256")
            return 2
        if not store.has(SLUG):
            print("No founder key yet — run 'generate' first.")
            return 1
        _, _, agent, fingerprint, artifact_sha256 = argv
        sig = ed25519_sign(
            store.load_seed(SLUG),
            founder_authorization_signing_bytes(agent, fingerprint, artifact_sha256),
        )
        print(f"SIGNATURE_B64={base64.b64encode(sig).decode()}")
        print("Send Muse ONLY the line above.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
