"""Hash-chained audit log: verification and tamper detection."""
import json

from mqconnect.audit import AuditLog, read_records, verify_chain


def _make_log(tmp_path, n=4):
    log = AuditLog(tmp_path / "audit.jsonl")
    for i in range(n):
        log.append(f"EVENT_{i}", {"i": i})
    return log


def test_chain_verifies(tmp_path):
    log = _make_log(tmp_path)
    ok, bad, detail = verify_chain(log.path)
    assert ok and bad is None
    records = read_records(log.path)
    assert len(records) == 4
    assert records[0]["prev_hash"] == "0" * 64
    assert records[1]["prev_hash"] == records[0]["hash"]


def test_tampered_record_detected(tmp_path):
    log = _make_log(tmp_path)
    lines = log.path.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[1])
    rec["data"]["i"] = 999  # alter history
    lines[1] = json.dumps(rec)
    log.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, bad, detail = verify_chain(log.path)
    assert not ok
    assert bad == 2  # seq of the altered record


def test_deleted_record_detected(tmp_path):
    log = _make_log(tmp_path)
    lines = log.path.read_text(encoding="utf-8").splitlines()
    del lines[1]
    log.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, bad, detail = verify_chain(log.path)
    assert not ok


def test_empty_log_verifies(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    ok, bad, detail = verify_chain(log.path)
    assert ok
