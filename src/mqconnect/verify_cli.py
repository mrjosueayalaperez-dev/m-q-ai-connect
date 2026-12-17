"""Verify a signed agent report against its pinned public key.

Usage:
    python3 scripts/verify_report.py <report.json | -> [--issued PATH]

Exit 0 = VERIFIED, 1 = FAILED (tampered, wrong/unissued role, bad
signature), 2 = usage / unreadable input. Public keys only; this tool
never reads a private key and issues nothing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .reports import verify_report


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    issued_path = None
    if "--issued" in argv:
        i = argv.index("--issued")
        if i + 1 >= len(argv):
            print("usage: verify_report.py <report.json|-> [--issued PATH]",
                  file=sys.stderr)
            return 2
        issued_path = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) != 1:
        print("usage: verify_report.py <report.json|-> [--issued PATH]",
              file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if argv[0] == "-" else \
            Path(argv[0]).read_text(encoding="utf-8")
        signed = json.loads(text)
    except Exception as exc:
        print(f"ERROR: cannot read signed report: {exc}", file=sys.stderr)
        return 2
    if verify_report(signed, issued_path=issued_path):
        print(f"VERIFIED role={signed.get('role')} "
              f"fingerprint={signed.get('fingerprint')}")
        return 0
    print(f"FAILED role={signed.get('role') if isinstance(signed, dict) else '?'}"
          " — signature does not verify against the pinned public key",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
