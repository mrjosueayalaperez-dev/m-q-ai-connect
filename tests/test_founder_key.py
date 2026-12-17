"""Founder key script: his hand, public-only output, signing path."""
import base64
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "founder_key", ROOT / "scripts/founder_key.py")
fk = importlib.util.module_from_spec(spec)
sys.modules["founder_key"] = fk
spec.loader.exec_module(fk)

from mqconnect.identity import b64d, ed25519_verify, public_key_fingerprint  # noqa: E402
from mqconnect.connect_registry import founder_authorization_signing_bytes  # noqa: E402


def _public_lines(out):
    lines = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    return lines["PUBLIC_KEY_B64"], lines["FINGERPRINT_SHA256"]


def test_generate_prints_public_only_and_refuses_overwrite(tmp_path, capsys):
    assert fk.main(["founder_key.py", "generate"], keys_dir=tmp_path) == 0
    out = capsys.readouterr().out
    public_b64, fingerprint = _public_lines(out)
    assert len(b64d(public_b64)) == 32
    assert public_key_fingerprint(b64d(public_b64)) == fingerprint
    seed = (tmp_path / "founder.ed25519.seed").read_bytes()
    assert base64.b64encode(seed).decode() not in out  # private never printed
    assert oct((tmp_path / "founder.ed25519.seed").stat().st_mode)[-3:] == "600"
    assert fk.main(["founder_key.py", "generate"], keys_dir=tmp_path) == 1


def test_sign_authorization_verifies_under_public_key(tmp_path, capsys):
    fk.main(["founder_key.py", "generate"], keys_dir=tmp_path)
    public_b64, _ = _public_lines(capsys.readouterr().out)
    rc = fk.main(["founder_key.py", "sign-authorization", "zelator",
                  "a" * 64, "b" * 64], keys_dir=tmp_path)
    assert rc == 0
    sig = dict(l.split("=", 1) for l in capsys.readouterr().out.splitlines()
               if "=" in l)["SIGNATURE_B64"]
    assert ed25519_verify(
        b64d(public_b64),
        founder_authorization_signing_bytes("zelator", "a" * 64, "b" * 64),
        b64d(sig))
