"""C5 — Registry component for M&Q AI CONNECT (9+9 spec §B3, C5).

The roster registry in :mod:`mqconnect.registry` is the charter
roster (15 agents, status ladder, issued-key state) and is untouched
by this module. This component is the C5 registry *of record* for
Connect identities: a persistent, file-backed registry that other
roles consult before addressing, trusting, or routing to an identity.

Connection-status discipline (the honesty rule of this component):
every record carries exactly one of

- ``SPECIFIED`` — the identity is named in the specification/record
  but is NOT registered: no public key is on record for it, and its
  packets cannot be authenticated;
- ``LOCALLY_REGISTERED`` — the identity is registered in this local
  registry with a real public-key fingerprint on record;
- ``LIVE_CONNECTED`` — a live two-way connection has been established
  and independently verified.

``LIVE_CONNECTED`` is reachable ONLY through
:meth:`ConnectRegistry.register_live` (built Dec 12, 2026, founder
order to finish the product; registration itself remains a separate
founder-confirmed act). That path requires, all recorded AND
cryptographically authenticated (hardened Dec 14, 2026, Zelator
CONDITIONAL PASS): an existing LOCALLY_REGISTERED record with an
issued-key fingerprint, proof of possession signed under that key, an
unconditional-PASS verdict artifact carrying a detached Ed25519
signature verified against the trusted reviewer key pinned in
``trusted_keys.json``, and a founder-authorization artifact carrying
a detached Ed25519 signature verified against the trusted founder
key pinned in the same file, with the agent identity bound into both
signed contents. Unsigned, bare, or untrusted-key evidence is
refused, fail-closed; while a trust anchor is UNISSUED (null) no
registration can complete at all. ``set_connection_status`` still
refuses LIVE_CONNECTED, and loading a state file claiming it
revalidates the whole evidence record — artifacts re-hashed, all
three signatures re-verified against the current trust anchors — or
fails closed. Building this path connects NO agent to anything; no
agent is live-connected until register_live is actually executed with
real evidence.

Seeding: :meth:`ConnectRegistry.seeded` creates a registry holding
exactly the two identities the Connect record establishes — Muse
(issued Dec 2, 2026) and Zelator (reviewer key issued/pinned Dec 17,
2026 per founder ruling: Muse generated locally, Josue final
approval). Both are read from ``issued_keys.json`` beside this
module and re-verified at seed time (fingerprint must recompute
from the public key) and seed as LOCALLY_REGISTERED — Zelator's
ceiling here; he cannot self-review ``register_live`` and neither
identity is LIVE_CONNECTED. If Zelator's entry were UNISSUED he
would seed SPECIFIED / KEY_UNISSUED instead.

Every mutation, when an audit chain is attached, is recorded in the
C6 audit chain as a ``REGISTRY_CHANGE`` event (spec C5 output format:
"registry entries and change records — what changed, on whose word,
when" — the chain entry carries the timestamp and this component
carries the recorded evidence string).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .envelope import iso_ts
from .identity import b64d, ed25519_verify, public_key_fingerprint

_ISSUED_KEYS_PATH = Path(__file__).with_name("issued_keys.json")
_TRUSTED_KEYS_PATH = Path(__file__).with_name("trusted_keys.json")

# Ruled Dec 12, 2026 (finishing the product): the C5 registry of
# record lives at <repo>/state/connect_registry.json (override with
# MQCONNECT_REGISTRY_STATE). The charter roster + issued_keys.json
# remain the authentication record exchange.py consults; C5 is the
# connection-status record the dashboard renders. Both must agree on
# fingerprints; registration updates both (see REGISTRATION-RUNBOOK.md).
DEFAULT_STATE_PATH = (
    Path(__file__).resolve().parents[2] / "state" / "connect_registry.json"
)


def default_state_path() -> Path:
    import os
    override = os.environ.get("MQCONNECT_REGISTRY_STATE")
    return Path(override) if override else DEFAULT_STATE_PATH

SPECIFIED = "SPECIFIED"
LOCALLY_REGISTERED = "LOCALLY_REGISTERED"
LIVE_CONNECTED = "LIVE_CONNECTED"
CONNECTION_STATUSES = (SPECIFIED, LOCALLY_REGISTERED, LIVE_CONNECTED)

KEY_ISSUED = "ISSUED"
KEY_UNISSUED = "KEY_UNISSUED"

_HEX = set("0123456789abcdef")


class ConnectRegistryError(Exception):
    pass


def _is_fingerprint(value) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in _HEX for c in value.lower())
        and value == value.lower()
    )


_POP_DOMAIN = b"MQ-AI-CONNECT PROOF-OF-POSSESSION v1\n"


def pop_signing_bytes(agent_id: str, fingerprint: str, challenge: str) -> bytes:
    """Exact bytes a proof-of-possession signature must cover: binds the
    agent, its issued-key fingerprint, and a fresh challenge."""
    return (_POP_DOMAIN + agent_id.encode() + b"\n" + fingerprint.encode()
            + b"\n" + challenge.encode())


def _verified_artifact(evidence, *, label: str) -> dict:
    """Resolve an evidence artifact reference to a real file and verify
    its SHA-256. A bare string reference is refused: evidence must be
    {ref, path, sha256} and the file at path must hash to sha256."""
    if not isinstance(evidence, dict):
        raise ConnectRegistryError(
            f"{label} must be a structured evidence artifact "
            "{ref, path, sha256}; a bare reference string is not evidence")
    ref, path, sha = evidence.get("ref"), evidence.get("path"), evidence.get("sha256")
    if not (isinstance(ref, str) and ref.strip()):
        raise ConnectRegistryError(f"{label} evidence requires a ref")
    if not (isinstance(path, str) and path.strip()):
        raise ConnectRegistryError(f"{label} evidence requires an artifact path")
    if not _is_fingerprint(sha):
        raise ConnectRegistryError(f"{label} evidence requires a SHA-256 (64 hex)")
    artifact = Path(path)
    if not artifact.is_file():
        raise ConnectRegistryError(f"{label} artifact not found: {path}")
    actual = hashlib.sha256(artifact.read_bytes()).hexdigest()
    if actual != sha:
        raise ConnectRegistryError(
            f"{label} artifact hash mismatch: recorded {sha[:12]}…, "
            f"file hashes to {actual[:12]}… — evidence is not authentic")
    return {"ref": ref, "path": path, "sha256": sha,
            "text": artifact.read_text(encoding="utf-8", errors="replace")}


_FOUNDER_DOMAIN = b"MQ-AI-CONNECT FOUNDER AUTHORIZATION v1\n"
_VERDICT_DOMAIN = b"MQ-AI-CONNECT REVIEWER VERDICT v1\n"


def founder_authorization_signing_bytes(
        agent_id: str, fingerprint: str, artifact_sha256: str) -> bytes:
    """Exact bytes the founder's detached signature must cover: binds
    the authorized agent, its issued-key fingerprint, and the exact
    authorization artifact. A signature for another agent, key, or
    artifact does not verify."""
    return (_FOUNDER_DOMAIN + agent_id.encode() + b"\n"
            + fingerprint.encode() + b"\n" + artifact_sha256.encode())


def verdict_signing_bytes(agent_id: str, fingerprint: str,
                          verdict_value: str, reviewer: str,
                          artifact_sha256: str) -> bytes:
    """Exact bytes the reviewer's detached signature must cover: binds
    the reviewed agent, its issued-key fingerprint, the verdict value
    itself, the reviewer identity, and the exact verdict artifact."""
    return (_VERDICT_DOMAIN + agent_id.encode() + b"\n"
            + fingerprint.encode() + b"\n" + verdict_value.encode()
            + b"\n" + reviewer.encode() + b"\n"
            + artifact_sha256.encode())


def _load_trusted_keys(override) -> dict:
    """Trust anchors: {"founder_public_key": b64|None,
    "reviewer_public_keys": {reviewer: b64}}. Default: pinned in
    trusted_keys.json beside this module (a reviewed commit is the
    pinning act). An override is for tests / alternate deployments;
    it never widens trust silently in production; the default file
    pins the founder + Zelator reviewer public keys (Dec 17, 2026)."""
    if override is not None:
        if not isinstance(override, dict):
            raise ConnectRegistryError("trusted_keys override must be a dict")
        return {
            "founder_public_key": override.get("founder_public_key"),
            "reviewer_public_keys": dict(
                override.get("reviewer_public_keys") or {}),
        }
    founder_key, reviewers = None, {}
    if _TRUSTED_KEYS_PATH.exists():
        try:
            payload = json.loads(
                _TRUSTED_KEYS_PATH.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ConnectRegistryError(
                f"trusted_keys.json is unreadable: {exc}")
        founder_key = (payload.get("founder") or {}).get("public_key")
        for name, entry in (payload.get("reviewers") or {}).items():
            if isinstance(entry, dict) and entry.get("public_key"):
                reviewers[name] = entry["public_key"]
    return {"founder_public_key": founder_key,
            "reviewer_public_keys": reviewers}


def _trusted_public_key(b64, *, label: str) -> bytes:
    if not (isinstance(b64, str) and b64.strip()):
        raise ConnectRegistryError(
            f"no trusted {label} public key is pinned "
            "(trusted_keys.json anchor UNISSUED); authenticated "
            "evidence cannot be verified and registration fails closed")
    try:
        public = b64d(b64)
    except Exception:
        raise ConnectRegistryError(
            f"trusted {label} public key is not valid base64")
    if len(public) != 32:
        raise ConnectRegistryError(
            f"trusted {label} public key is not a 32-byte Ed25519 key")
    return public


def _verify_detached_signature(evidence: dict, public: bytes,
                               signing_bytes: bytes, *, label: str) -> str:
    """Verify evidence['signature'] (detached, base64) under a trusted
    public key. Missing/unsigned/forged evidence is refused."""
    signature_b64 = evidence.get("signature") if isinstance(
        evidence, dict) else None
    if not (isinstance(signature_b64, str) and signature_b64.strip()):
        raise ConnectRegistryError(
            f"{label} evidence is unsigned; a detached Ed25519 "
            "signature is required — an artifact alone does not prove "
            "who authored it")
    try:
        signature = b64d(signature_b64)
    except Exception:
        raise ConnectRegistryError(
            f"{label} signature is not valid base64")
    if not ed25519_verify(public, signing_bytes, signature):
        raise ConnectRegistryError(
            f"{label} signature does not verify against the trusted "
            "public key — authorship not authenticated")
    return signature_b64


class ConnectRegistry:
    """Persistent C5 registry backed by one JSON state file."""

    def __init__(self, path: str | Path, *, audit=None,
                 trusted_keys: dict | None = None):
        self.path = Path(path)
        self._audit = audit
        self._trusted = _load_trusted_keys(trusted_keys)
        self._records: dict[str, dict] = {}
        if self.path.exists():
            self._load()

    # -- construction ----------------------------------------------------
    @classmethod
    def seeded(cls, path: str | Path, *, audit=None,
               trusted_keys: dict | None = None) -> "ConnectRegistry":
        """Create a fresh registry seeded with the two identities the
        Connect record establishes — and no others. Refuses to
        overwrite an existing registry file."""
        registry = cls.__new__(cls)
        registry.path = Path(path)
        registry._audit = audit
        registry._trusted = _load_trusted_keys(trusted_keys)
        registry._records = {}
        if registry.path.exists():
            raise ConnectRegistryError(
                f"registry file already exists at {registry.path}; "
                "seeding would overwrite its history"
            )
        issued = {}
        if _ISSUED_KEYS_PATH.exists():
            issued = json.loads(_ISSUED_KEYS_PATH.read_text(encoding="utf-8"))
        muse_entry = issued.get("muse") or {}
        if muse_entry.get("status") != "ISSUED" or not muse_entry.get("public_key"):
            raise ConnectRegistryError(
                "issued_keys.json does not record an ISSUED key for Muse; "
                "refusing to seed a registry on an unverified identity"
            )
        try:
            public = b64d(muse_entry["public_key"])
        except Exception:
            raise ConnectRegistryError("Muse's recorded public key is not valid base64")
        fingerprint = public_key_fingerprint(public)
        if muse_entry.get("fingerprint") != fingerprint:
            raise ConnectRegistryError(
                "Muse's recorded fingerprint does not recompute from the "
                "recorded public key; refusing to seed on a mismatched identity"
            )
        registry._records["muse"] = {
            "agent_id": "muse",
            "role": "Chief of Staff",
            "public_key_fingerprint": fingerprint,
            "key_status": KEY_ISSUED,
            "connection_status": LOCALLY_REGISTERED,
            "registered": True,
            "source": (
                "issued_keys.json: Ed25519 keypair generated locally "
                "Dec 2, 2026; fingerprint re-verified at seed time"
            ),
            "recorded_at": iso_ts(),
        }
        zelator_entry = issued.get("zelator") or {}
        if zelator_entry.get("status") == "ISSUED" and zelator_entry.get("public_key"):
            try:
                z_public = b64d(zelator_entry["public_key"])
            except Exception:
                raise ConnectRegistryError(
                    "Zelator's recorded public key is not valid base64")
            z_fingerprint = public_key_fingerprint(z_public)
            if zelator_entry.get("fingerprint") != z_fingerprint:
                raise ConnectRegistryError(
                    "Zelator's recorded fingerprint does not recompute "
                    "from the recorded public key; refusing to seed")
            registry._records["zelator"] = {
                "agent_id": "zelator",
                "role": "Strategy & Independent Review",
                "public_key_fingerprint": z_fingerprint,
                "key_status": KEY_ISSUED,
                "connection_status": LOCALLY_REGISTERED,
                "registered": True,
                "source": (
                    "issued_keys.json: reviewer key issued/pinned Dec 17, "
                    "2026 per founder ruling (Muse generated locally, "
                    "Josue final approval); ceiling LOCALLY_REGISTERED, "
                    "cannot self-review register_live, not LIVE_CONNECTED"
                ),
                "recorded_at": iso_ts(),
            }
        else:
            registry._records["zelator"] = {
                "agent_id": "zelator",
                "role": "Strategy & Independent Review",
                "public_key_fingerprint": None,
                "key_status": KEY_UNISSUED,
                "connection_status": SPECIFIED,
                "registered": False,
                "source": "NOT REGISTERED — no public key on record",
                "recorded_at": iso_ts(),
            }
        registry._save()
        registry._record_change("muse", "SEEDED", {
            "connection_status": LOCALLY_REGISTERED, "key_status": KEY_ISSUED,
        })
        z_rec = registry._records["zelator"]
        registry._record_change("zelator", "SEEDED", {
            "connection_status": z_rec["connection_status"],
            "key_status": z_rec["key_status"],
        })
        return registry

    # -- registration ------------------------------------------------------
    def add_specified(self, agent_id: str, role: str, *, source: str) -> dict:
        """Name an identity in the registry as SPECIFIED — present in
        the record, NOT registered, no key on record."""
        self._require_new(agent_id)
        if not source or not source.strip():
            raise ConnectRegistryError("a registry entry requires its source record")
        record = {
            "agent_id": agent_id,
            "role": role,
            "public_key_fingerprint": None,
            "key_status": KEY_UNISSUED,
            "connection_status": SPECIFIED,
            "registered": False,
            "source": source,
            "recorded_at": iso_ts(),
        }
        self._records[agent_id] = record
        self._save()
        self._record_change(agent_id, "ADDED_SPECIFIED", {"source": source})
        return dict(record)

    def register_local(self, agent_id: str, role: str, *,
                       public_key_fingerprint: str, evidence: str) -> dict:
        """Register an identity LOCALLY with a real public-key
        fingerprint on record. The evidence string states how the key
        arrived — a key is only as trustworthy as its channel, so the
        channel is part of the record."""
        if not _is_fingerprint(public_key_fingerprint):
            raise ConnectRegistryError(
                "LOCALLY_REGISTERED requires a real public-key fingerprint "
                "(64 lowercase hex chars — the SHA-256 of the public key)"
            )
        if not evidence or not evidence.strip():
            raise ConnectRegistryError("registering an identity requires recorded evidence")
        existing = self._records.get(agent_id)
        if existing is not None and existing["registered"]:
            raise ConnectRegistryError(f"agent {agent_id!r} is already registered")
        record = {
            "agent_id": agent_id,
            "role": role,
            "public_key_fingerprint": public_key_fingerprint,
            "key_status": KEY_ISSUED,
            "connection_status": LOCALLY_REGISTERED,
            "registered": True,
            "source": evidence,
            "recorded_at": iso_ts(),
        }
        self._records[agent_id] = record
        self._save()
        self._record_change(agent_id, "REGISTERED_LOCAL", {
            "public_key_fingerprint": public_key_fingerprint,
        })
        return dict(record)

    def set_connection_status(self, agent_id: str, status: str, *,
                              evidence: str) -> dict:
        """Move an identity between SPECIFIED and LOCALLY_REGISTERED.

        LIVE_CONNECTED is refused unconditionally: this local
        component has no live connection to record, and no evidence
        string can change that."""
        if status == LIVE_CONNECTED:
            raise ConnectRegistryError(
                "LIVE_CONNECTED cannot be recorded by this local registry: "
                "no live two-way connection exists, and recording one "
                "requires a founder-authorized live-connection process "
                "with the counterparty's issued key and an independently "
                "reviewed connection test"
            )
        if status not in CONNECTION_STATUSES:
            raise ConnectRegistryError(f"unknown connection status {status!r}")
        record = self._records.get(agent_id)
        if record is None:
            raise ConnectRegistryError(f"unknown agent {agent_id!r}")
        if not evidence or not evidence.strip():
            raise ConnectRegistryError("a status change requires recorded evidence")
        if status == LOCALLY_REGISTERED and not record["public_key_fingerprint"]:
            raise ConnectRegistryError(
                f"agent {agent_id!r} has no public key on record and cannot "
                "be LOCALLY_REGISTERED (key state KEY_UNISSUED)"
            )
        record["connection_status"] = status
        record["registered"] = status == LOCALLY_REGISTERED
        record["source"] = evidence
        record["recorded_at"] = iso_ts()
        self._save()
        self._record_change(agent_id, "STATUS_CHANGED", {
            "connection_status": status,
        })
        return dict(record)

    def register_live(self, agent_id: str, *, public_key_b64: str,
                      verdict: dict, proof_of_possession: dict,
                      founder_authorization: dict) -> dict:
        """Record a live connection — the ONLY path to LIVE_CONNECTED.

        Hardened Dec 13 + Dec 14, 2026 (Zelator CONDITIONAL PASSes):
        evidence is AUTHENTICATED, not merely present.
        - public_key_b64 must hash to the fingerprint on record.
        - proof_of_possession {challenge, signature}: Ed25519 signature
          over pop_signing_bytes(agent, fingerprint, challenge),
          verified against that public key.
        - verdict {ref, path, sha256, verdict, reviewer, signature}:
          artifact must exist and hash-match; verdict must be PASS
          (CONDITIONAL PASS does not register); reviewer must not be
          the agent itself; signature is a detached Ed25519 signature
          over verdict_signing_bytes(...) verified against the
          trusted reviewer key pinned for that reviewer.
        - founder_authorization {ref, path, sha256, signature}:
          artifact must exist, hash-match, and name this agent_id;
          signature is a detached Ed25519 signature over
          founder_authorization_signing_bytes(...) verified against
          the trusted founder key.
        Any defect — including an UNISSUED trust anchor — refuses,
        fail-closed. Bare/unsigned evidence is refused everywhere."""
        record = self._records.get(agent_id)
        if record is None:
            raise ConnectRegistryError(f"unknown agent {agent_id!r}")
        if record["connection_status"] == LIVE_CONNECTED:
            raise ConnectRegistryError(
                f"agent {agent_id!r} is already LIVE_CONNECTED")
        if record["connection_status"] != LOCALLY_REGISTERED:
            raise ConnectRegistryError(
                f"agent {agent_id!r} is {record['connection_status']}; "
                "LIVE_CONNECTED requires LOCALLY_REGISTERED first "
                "(issued key on record, no rung-skipping)")
        if record["key_status"] != KEY_ISSUED or not _is_fingerprint(
            record.get("public_key_fingerprint")
        ):
            raise ConnectRegistryError(
                f"agent {agent_id!r} has no issued-key fingerprint on "
                "record; a live connection cannot be authenticated")
        fingerprint = record["public_key_fingerprint"]
        try:
            public = b64d(public_key_b64)
        except Exception:
            raise ConnectRegistryError("public_key_b64 is not valid base64")
        if public_key_fingerprint(public) != fingerprint:
            raise ConnectRegistryError(
                "supplied public key does not match the fingerprint on "
                "record for this agent")
        # proof of possession: real signature, verified
        if not isinstance(proof_of_possession, dict):
            raise ConnectRegistryError(
                "proof_of_possession must be {challenge, signature}; "
                "a bare reference string is not evidence")
        challenge = proof_of_possession.get("challenge")
        signature_b64 = proof_of_possession.get("signature")
        if not (isinstance(challenge, str) and len(challenge) >= 16):
            raise ConnectRegistryError(
                "proof_of_possession requires a challenge of >=16 chars")
        try:
            signature = b64d(signature_b64 or "")
        except Exception:
            raise ConnectRegistryError(
                "proof_of_possession signature is not valid base64")
        if not ed25519_verify(
            public, pop_signing_bytes(agent_id, fingerprint, challenge),
            signature,
        ):
            raise ConnectRegistryError(
                "proof_of_possession signature does not verify against "
                "the issued public key — possession not proven")
        # verdict artifact: exists, hash-matches, unconditional PASS,
        # reviewer authenticated by detached signature under the
        # trusted reviewer key pinned for that reviewer identity
        verdict_ev = _verified_artifact(verdict, label="verdict")
        if verdict.get("verdict") != "PASS":
            raise ConnectRegistryError(
                "verdict must be an unconditional PASS to register live; "
                f"got {verdict.get('verdict')!r}")
        reviewer = verdict.get("reviewer")
        if not (isinstance(reviewer, str) and reviewer.strip()):
            raise ConnectRegistryError("verdict evidence requires a reviewer")
        if reviewer == agent_id:
            raise ConnectRegistryError(
                "reviewer must be independent of the agent being "
                "registered; self-review does not register")
        reviewer_public = _trusted_public_key(
            self._trusted["reviewer_public_keys"].get(reviewer),
            label=f"reviewer {reviewer!r}")
        verdict_signature = _verify_detached_signature(
            verdict, reviewer_public,
            verdict_signing_bytes(agent_id, fingerprint, "PASS",
                                  reviewer, verdict_ev["sha256"]),
            label="verdict")
        # founder authorization: exists, hash-matches, names agent,
        # authenticated by detached signature under the trusted
        # founder key, agent identity bound into the signed content
        founder_ev = _verified_artifact(
            founder_authorization, label="founder_authorization")
        if agent_id not in founder_ev["text"]:
            raise ConnectRegistryError(
                "founder authorization artifact does not name this agent")
        founder_public = _trusted_public_key(
            self._trusted["founder_public_key"], label="founder")
        founder_signature = _verify_detached_signature(
            founder_authorization, founder_public,
            founder_authorization_signing_bytes(
                agent_id, fingerprint, founder_ev["sha256"]),
            label="founder_authorization")
        record["connection_status"] = LIVE_CONNECTED
        record["registered"] = True
        record["live_evidence"] = {
            "verdict": {**{k: verdict_ev[k]
                           for k in ("ref", "path", "sha256")},
                        "signature": verdict_signature},
            "verdict_value": "PASS",
            "reviewer": reviewer,
            "reviewer_public_key_fingerprint":
                public_key_fingerprint(reviewer_public),
            "proof_of_possession": {
                "challenge": challenge, "signature": signature_b64,
                "verified": True,
            },
            "founder_authorization": {
                **{k: founder_ev[k] for k in ("ref", "path", "sha256")},
                "signature": founder_signature},
            "founder_public_key_fingerprint":
                public_key_fingerprint(founder_public),
            "public_key_b64": public_key_b64,
            "public_key_fingerprint": fingerprint,
            "recorded_at": iso_ts(),
        }
        record["recorded_at"] = iso_ts()
        self._save()
        self._record_change(agent_id, "REGISTERED_LIVE", {
            "connection_status": LIVE_CONNECTED,
            "verdict_ref": verdict_ev["ref"],
        })
        return dict(record)

    def rollback_live(self, agent_id: str, *, evidence: str) -> dict:
        """Roll a LIVE_CONNECTED record back to SPECIFIED with recorded
        evidence (packet §4). History is preserved in the audit chain;
        the live_evidence block is retained on the record, marked
        rolled back — never erased."""
        record = self._records.get(agent_id)
        if record is None:
            raise ConnectRegistryError(f"unknown agent {agent_id!r}")
        if not evidence or not evidence.strip():
            raise ConnectRegistryError("rollback requires recorded evidence")
        if record["connection_status"] != LIVE_CONNECTED:
            raise ConnectRegistryError(
                f"agent {agent_id!r} is not LIVE_CONNECTED; nothing to roll back")
        record["connection_status"] = SPECIFIED
        record["registered"] = False
        if isinstance(record.get("live_evidence"), dict):
            record["live_evidence"]["rolled_back"] = evidence
        record["source"] = evidence
        record["recorded_at"] = iso_ts()
        self._save()
        self._record_change(agent_id, "LIVE_ROLLED_BACK", {
            "connection_status": SPECIFIED,
        })
        return dict(record)

    # -- lookups -----------------------------------------------------------
    def get(self, agent_id: str) -> dict | None:
        record = self._records.get(agent_id)
        return dict(record) if record is not None else None

    def is_registered(self, agent_id: str) -> bool:
        record = self._records.get(agent_id)
        return bool(record and record["registered"])

    def by_fingerprint(self, fingerprint: str) -> dict | None:
        for record in self._records.values():
            if record["public_key_fingerprint"] == fingerprint:
                return dict(record)
        return None

    def all(self) -> list[dict]:
        return [dict(r) for r in self._records.values()]

    # -- persistence ---------------------------------------------------------
    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "component": "C5-REGISTRY",
            "records": [self._records[k] for k in sorted(self._records)],
        }
        self.path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def _load(self) -> None:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            records = payload["records"]
        except Exception as exc:
            raise ConnectRegistryError(
                f"registry file at {self.path} is unreadable: {exc}"
            )
        loaded: dict[str, dict] = {}
        for record in records:
            self._validate_record(record)
            loaded[record["agent_id"]] = record
        self._records = loaded

    def _revalidate_live_evidence(self, record) -> None:
        """Reload revalidation (Dec 14, 2026): a stored LIVE_CONNECTED
        claim is re-proven, not format-checked — artifacts re-hashed
        from disk, proof of possession and both detached signatures
        re-verified against the CURRENT trust anchors. Any defect,
        including a missing artifact or an UNISSUED anchor, fails
        closed. Pre-hardening evidence without signatures is refused."""
        agent_id = record.get("agent_id")
        ev = record.get("live_evidence")
        def refuse(why):
            raise ConnectRegistryError(
                f"registry file claims LIVE_CONNECTED for {agent_id!r} "
                f"but reload revalidation fails: {why} — the file is "
                "not trusted")
        if record.get("key_status") != KEY_ISSUED or not _is_fingerprint(
                record.get("public_key_fingerprint")):
            refuse("no issued-key fingerprint on record")
        if not isinstance(ev, dict) or "rolled_back" in ev:
            refuse("no live_evidence record")
        fingerprint = record["public_key_fingerprint"]
        if ev.get("public_key_fingerprint") != fingerprint:
            refuse("evidence fingerprint does not match the record")
        if ev.get("verdict_value") != "PASS":
            refuse("verdict is not an unconditional PASS")
        reviewer = ev.get("reviewer")
        if not (isinstance(reviewer, str) and reviewer.strip()):
            refuse("no reviewer recorded")
        if reviewer == agent_id:
            refuse("reviewer is the agent itself (self-review)")
        try:
            public = b64d(ev.get("public_key_b64") or "")
        except Exception:
            refuse("stored public key is missing or malformed")
        if public_key_fingerprint(public) != fingerprint:
            refuse("stored public key does not match the fingerprint")
        pop = ev.get("proof_of_possession")
        if not isinstance(pop, dict) or pop.get("verified") is not True:
            refuse("proof of possession not recorded as verified")
        challenge = pop.get("challenge")
        if not (isinstance(challenge, str) and len(challenge) >= 16):
            refuse("proof-of-possession challenge malformed")
        try:
            pop_signature = b64d(pop.get("signature") or "")
        except Exception:
            refuse("proof-of-possession signature malformed")
        if not ed25519_verify(
                public,
                pop_signing_bytes(agent_id, fingerprint, challenge),
                pop_signature):
            refuse("proof-of-possession signature does not re-verify")
        try:
            verdict_ev = _verified_artifact(ev.get("verdict"),
                                            label="verdict")
            founder_ev = _verified_artifact(
                ev.get("founder_authorization"),
                label="founder_authorization")
            reviewer_public = _trusted_public_key(
                self._trusted["reviewer_public_keys"].get(reviewer),
                label=f"reviewer {reviewer!r}")
            founder_public = _trusted_public_key(
                self._trusted["founder_public_key"], label="founder")
            _verify_detached_signature(
                ev["verdict"], reviewer_public,
                verdict_signing_bytes(agent_id, fingerprint, "PASS",
                                      reviewer, verdict_ev["sha256"]),
                label="verdict")
            _verify_detached_signature(
                ev["founder_authorization"], founder_public,
                founder_authorization_signing_bytes(
                    agent_id, fingerprint, founder_ev["sha256"]),
                label="founder_authorization")
        except ConnectRegistryError as exc:
            refuse(str(exc))
        if ev.get("reviewer_public_key_fingerprint") != \
                public_key_fingerprint(reviewer_public):
            refuse("recorded reviewer key fingerprint does not match "
                   "the pinned trust anchor")
        if ev.get("founder_public_key_fingerprint") != \
                public_key_fingerprint(founder_public):
            refuse("recorded founder key fingerprint does not match "
                   "the pinned trust anchor")
        if agent_id not in founder_ev["text"]:
            refuse("founder authorization artifact does not name "
                   "this agent")

    def _validate_record(self, record) -> None:
        """Fail closed on any record this component could not have
        produced — above all, on any claim of LIVE_CONNECTED."""
        if not isinstance(record, dict) or not record.get("agent_id"):
            raise ConnectRegistryError("registry record is malformed (no agent_id)")
        status = record.get("connection_status")
        if status == LIVE_CONNECTED:
            self._revalidate_live_evidence(record)
        if status not in CONNECTION_STATUSES:
            raise ConnectRegistryError(
                f"registry record for {record.get('agent_id')!r} carries "
                f"unknown connection status {status!r}"
            )
        if status == LOCALLY_REGISTERED and not _is_fingerprint(
            record.get("public_key_fingerprint")
        ):
            raise ConnectRegistryError(
                f"registry record for {record.get('agent_id')!r} claims "
                "LOCALLY_REGISTERED without a valid public-key fingerprint"
            )
        if record.get("key_status") not in (KEY_ISSUED, KEY_UNISSUED):
            raise ConnectRegistryError(
                f"registry record for {record.get('agent_id')!r} carries "
                f"unknown key status {record.get('key_status')!r}"
            )

    # -- internals -----------------------------------------------------------
    def _require_new(self, agent_id: str) -> None:
        if agent_id in self._records:
            raise ConnectRegistryError(f"agent {agent_id!r} is already in the registry")

    def _record_change(self, agent_id: str, action: str, detail: dict) -> None:
        if self._audit is not None:
            self._audit.record_registry_change(
                agent_id=agent_id, action=action, detail=detail
            )
