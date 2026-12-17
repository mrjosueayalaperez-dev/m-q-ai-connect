#!/usr/bin/env python3
"""Verify a signed report vs its pinned public key (see mqconnect.verify_cli).

    python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mqconnect.verify_cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
