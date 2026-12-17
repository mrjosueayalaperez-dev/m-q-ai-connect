"""Tamper-evident, hash-chained audit log (charter: audit trail).

Append-only JSONL. Every record carries the hash of the previous
record; a record's own hash is computed over its canonical content plus
the previous hash. Editing, deleting, or reordering any record breaks
the chain at that point, and :func:`verify_chain` reports exactly
where. This is tamper-EVIDENT, not tamper-proof: it proves the record
was altered, which is what the audit requirement asks for.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .envelope import iso_ts

GENESIS_HASH = "0" * 64


def _canonical(obj) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _record_hash(prev_hash: str, body: dict) -> str:
    return hashlib.sha256(prev_hash.encode("utf-8") + _canonical(body)).hexdigest()


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("", encoding="utf-8")
        self._seq, self._last_hash = self._tip()

    def _tip(self) -> tuple[int, str]:
        last_seq, last_hash = 0, GENESIS_HASH
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            last_seq, last_hash = rec["seq"], rec["hash"]
        return last_seq, last_hash

    def append(self, event: str, data: dict | None = None) -> dict:
        body = {
            "seq": self._seq + 1,
            "ts": iso_ts(),
            "event": event,
            "data": data or {},
            "prev_hash": self._last_hash,
        }
        record = dict(body)
        record["hash"] = _record_hash(self._last_hash, body)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._seq, self._last_hash = record["seq"], record["hash"]
        return record


def read_records(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    return [
        json.loads(line)
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def verify_chain(path: str | Path) -> tuple[bool, int | None, str]:
    """Recompute the whole chain.

    Returns (ok, first_bad_seq, detail). ok=True means every record's
    hash and every prev_hash link recompute exactly.
    """
    records = read_records(path)
    prev = GENESIS_HASH
    for expected_seq, rec in enumerate(records, start=1):
        if rec.get("seq") != expected_seq:
            return False, expected_seq, (
                f"sequence gap/reorder: expected seq {expected_seq}, "
                f"found {rec.get('seq')}"
            )
        if rec.get("prev_hash") != prev:
            return False, rec["seq"], "prev_hash link broken"
        body = {k: rec[k] for k in ("seq", "ts", "event", "data", "prev_hash")}
        if _record_hash(prev, body) != rec.get("hash"):
            return False, rec["seq"], "record hash mismatch — content altered"
        prev = rec["hash"]
    return True, None, f"chain intact: {len(records)} records verified"
