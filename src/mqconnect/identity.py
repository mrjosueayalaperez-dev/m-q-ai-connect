"""Agent identity: Ed25519 envelope signatures for M&Q AI CONNECT.

Charter §4 requires an *authenticated* message exchange, and §9
criterion 5 requires authentication tests. The Rev5 envelope schema
forbids additional fields (``additionalProperties: false``), so — like
the origin reference (``in_reply_to``) — the signature travels
DETACHED: a signature block carried with the packet (in the relay
file's Signature section and in the exchange record), never inside
the canonical envelope.

Cryptography: Ed25519 as specified in RFC 8032, implemented here in
pure Python on the standard library alone (hashlib SHA-512). The
``cryptography`` package is not present in the Connect venv, and the
charter's $0 rule plus this repo's stdlib-only discipline favor a
self-contained implementation; correctness is pinned by the RFC 8032
§7.1 test vectors in the test suite. The implementation favors
clarity over speed — packet volumes here are tiny.

What a signature proves, stated precisely: the holder of the private
key matching the signer's registered public key produced this exact
envelope + payload. A payload fingerprint alone proves integrity,
never authorship; the signature is the authorship leg. Key
*distribution* still rides the founder relay: a public key is only as
trustworthy as the channel that delivered it, and the registry
records how each key arrived.

Private keys NEVER enter this repository: they live in a keys
directory OUTSIDE the repo tree (default ``~/.mqconnect-keys/``,
files mode 0600), are never printed, logged, screened into packets,
or written to any report. (An in-repo ``.keys/`` location was tried
first and abandoned the same day: the workspace sync mount made the
file intermittently invisible — a private key's home must be boring,
local, and stable.) Public keys are not secrets and are published
in the registry (``issued_keys.json``).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path

# ---------------- Ed25519 (RFC 8032) --------------------------------
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493


def _inv(x: int) -> int:
    return pow(x, _Q - 2, _Q)


_D = (-121665 * _inv(121666)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * _inv(_D * y * y + 1) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * _inv(5)) % _Q
_B = (_xrecover(_BY), _BY)


def _point_add(P, Q):
    x1, y1 = P
    x2, y2 = Q
    t = _D * x1 * x2 * y1 * y2 % _Q
    return (
        (x1 * y2 + x2 * y1) * _inv(1 + t) % _Q,
        (y1 * y2 + x1 * x2) * _inv(1 - t) % _Q,
    )


def _point_mul(P, e: int):
    Q = (0, 1)
    while e > 0:
        if e & 1:
            Q = _point_add(Q, P)
        P = _point_add(P, P)
        e >>= 1
    return Q


def _encode_point(P) -> bytes:
    x, y = P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decode_point(s: bytes):
    raw = int.from_bytes(s, "little")
    y = raw & ((1 << 255) - 1)
    sign = (raw >> 255) & 1
    x = _xrecover(y)
    if (x & 1) != sign:
        x = _Q - x
    return (x, y)


def _hint(m: bytes) -> int:
    return int.from_bytes(hashlib.sha512(m).digest(), "little")


def _clamp(h32: bytearray) -> int:
    h32[0] &= 248
    h32[31] &= 63
    h32[31] |= 64
    return int.from_bytes(bytes(h32), "little")


def ed25519_public_key(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte seed."""
    if len(seed) != 32:
        raise ValueError("an Ed25519 seed is exactly 32 bytes")
    h = bytearray(hashlib.sha512(seed).digest())
    a = _clamp(h[:32])
    return _encode_point(_point_mul(_B, a))


def ed25519_sign(seed: bytes, message: bytes) -> bytes:
    """Produce the 64-byte Ed25519 signature of `message` under `seed`."""
    if len(seed) != 32:
        raise ValueError("an Ed25519 seed is exactly 32 bytes")
    h = bytearray(hashlib.sha512(seed).digest())
    a = _clamp(h[:32])
    prefix = bytes(h[32:])
    public = _encode_point(_point_mul(_B, a))
    r = _hint(prefix + message) % _L
    r_enc = _encode_point(_point_mul(_B, r))
    s = (r + _hint(r_enc + public + message) * a) % _L
    return r_enc + s.to_bytes(32, "little")


def ed25519_verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Verify an Ed25519 signature. Returns False on any defect —
    malformed lengths, an out-of-range S, or a failed equation."""
    if len(public) != 32 or len(signature) != 64:
        return False
    try:
        R = _decode_point(signature[:32])
        A = _decode_point(public)
    except Exception:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    return _point_mul(_B, s) == _point_add(R, _point_mul(A, _hint(signature[:32] + public + message)))


# ---------------- encodings ------------------------------------------
def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def public_key_fingerprint(public: bytes) -> str:
    """SHA-256 of the raw public key bytes — the key's public name.
    A fingerprint identifies a key; it is not the key and not a secret."""
    return hashlib.sha256(public).hexdigest()


# ---------------- packet signing --------------------------------------
SIGNATURE_ALGORITHM = "Ed25519"
_SIGNING_DOMAIN = b"MQ-AI-CONNECT SIGNATURE v1\n"


def canonical_envelope_bytes(envelope: dict) -> bytes:
    """Canonical JSON of the envelope — the same canonicalization the
    audit chain uses (sorted keys, tight separators, UTF-8)."""
    return json.dumps(
        envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def signing_bytes(envelope: dict, payload_bytes: bytes | None) -> bytes:
    """The exact byte string a signature covers: the canonical
    envelope (which itself carries the payload SHA-256) plus the
    payload bytes. When the payload itself is not at hand, the
    envelope's payload_sha256 hex stands in — signer and verifier
    apply the same rule, so both forms verify consistently."""
    payload_part = (
        payload_bytes
        if payload_bytes is not None
        else envelope["payload_sha256"].encode("ascii")
    )
    return _SIGNING_DOMAIN + canonical_envelope_bytes(envelope) + b"\n" + payload_part


def sign_packet(seed: bytes, *, signer: str, agent_slug: str,
                envelope: dict, payload_bytes: bytes | None) -> dict:
    """Produce the detached signature block for a packet."""
    public = ed25519_public_key(seed)
    signature = ed25519_sign(seed, signing_bytes(envelope, payload_bytes))
    return {
        "algorithm": SIGNATURE_ALGORITHM,
        "signer": signer,
        "agent": agent_slug,
        "public_key_fingerprint": public_key_fingerprint(public),
        "signature": b64e(signature),
    }


def verify_packet_signature(signature_block, envelope: dict,
                            payload_bytes: bytes | None,
                            public_key_b64: str | None) -> list[str]:
    """Verify a detached signature block against a registered public
    key. Returns a list of failure reasons (empty = verified). Every
    reason is prefixed ``authentication:`` so the exchange records the
    rejection class distinctly from authorization failures."""
    if signature_block is None:
        return ["authentication: signature required but no signature block was supplied"]
    if not isinstance(signature_block, dict):
        return ["authentication: malformed signature block (not a JSON object)"]
    for field_name in ("algorithm", "signer", "public_key_fingerprint", "signature"):
        if field_name not in signature_block:
            return [f"authentication: malformed signature block (missing {field_name!r})"]
    if signature_block["algorithm"] != SIGNATURE_ALGORITHM:
        return [f"authentication: unsupported signature algorithm {signature_block['algorithm']!r}"]
    if signature_block["signer"] != envelope.get("author"):
        return [
            "authentication: signer "
            f"{signature_block['signer']!r} does not match envelope author "
            f"{envelope.get('author')!r}"
        ]
    if public_key_b64 is None:
        return [
            "authentication: author "
            f"{envelope.get('author')!r} has no issued public key in the registry "
            "(key status UNISSUED) — authorship cannot be verified"
        ]
    try:
        public = b64d(public_key_b64)
    except Exception:
        return ["authentication: the registry public key for the author is malformed"]
    if signature_block["public_key_fingerprint"] != public_key_fingerprint(public):
        return [
            "authentication: the signature block names a different public key "
            "than the registry holds for the author (fingerprint mismatch)"
        ]
    try:
        signature = b64d(signature_block["signature"])
    except Exception:
        return ["authentication: malformed signature block (signature is not base64)"]
    if not ed25519_verify(public, signing_bytes(envelope, payload_bytes), signature):
        return ["authentication: Ed25519 signature verification failed"]
    return []


# ---------------- key store -------------------------------------------
class KeyStoreError(Exception):
    pass


#: Default private-key home: OUTSIDE the repository, in the operator's
#: home directory. Never inside a synced or tracked tree.
DEFAULT_KEYS_DIR = Path.home() / ".mqconnect-keys"


class KeyStore:
    """On-disk private-key store. One seed file per agent slug:
    ``<slug>.ed25519.seed`` (raw 32 bytes, mode 0600). The directory
    is gitignored and outside every packet, report, and log. Nothing
    in this class ever returns key material to a log or a packet —
    signing happens in-process and only the signature leaves."""

    def __init__(self, keys_dir: str | os.PathLike):
        self.dir = Path(keys_dir)

    def _path(self, slug: str) -> Path:
        return self.dir / f"{slug}.ed25519.seed"

    def has(self, slug: str) -> bool:
        return self._path(slug).exists()

    def generate(self, slug: str, *, force: bool = False) -> str:
        """Create a fresh keypair for `slug`; returns the public key
        fingerprint. Refuses to overwrite an existing key unless
        forced — silently replacing a key would break every signature
        the old key ever made."""
        path = self._path(slug)
        if path.exists() and not force:
            raise KeyStoreError(f"a key for {slug!r} already exists at {path}")
        self.dir.mkdir(parents=True, exist_ok=True)
        seed = os.urandom(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, seed)
        finally:
            os.close(fd)
        os.chmod(path, 0o600)
        return public_key_fingerprint(ed25519_public_key(seed))

    def load_seed(self, slug: str) -> bytes:
        path = self._path(slug)
        if not path.exists():
            raise KeyStoreError(f"no key for {slug!r} in {self.dir}")
        seed = path.read_bytes()
        if len(seed) != 32:
            raise KeyStoreError(f"key file for {slug!r} is malformed (not 32 bytes)")
        return seed

    def public_key(self, slug: str) -> bytes:
        return ed25519_public_key(self.load_seed(slug))

    def public_key_b64(self, slug: str) -> str:
        return b64e(self.public_key(slug))

    def fingerprint(self, slug: str) -> str:
        return public_key_fingerprint(self.public_key(slug))

    def sign(self, slug: str, *, signer: str, envelope: dict,
             payload_bytes: bytes | None) -> dict:
        return sign_packet(
            self.load_seed(slug), signer=signer, agent_slug=slug,
            envelope=envelope, payload_bytes=payload_bytes,
        )
