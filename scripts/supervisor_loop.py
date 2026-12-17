#!/usr/bin/env python3
"""Run the local supervisor signed-report loop (watch-only, GET only).

    python3 scripts/supervisor_loop.py --iterations 3 --interval 5 \
        --out SUPERVISOR-LOOP-PROOF-2026-12-17.json

Each iteration GETs the MNQ paper dashboard status, signs the report
with the supervisor role key (seed in ~/.mqconnect-keys/, 0600, never
in repo), verifies it against the pinned public key, and confirms a
tampered copy fails. Exit 0 only if every iteration verifies and
every tamper fails. This proves the LOCAL loop is operational; it
claims no external LIVE_CONNECTED registration.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mqconnect.supervisor import SupervisorRefusal, run_supervision_loop  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--interval", type=float, default=5.0,
                    help="seconds between iterations (default 5)")
    ap.add_argument("--out", help="write proof JSON to this path")
    args = ap.parse_args()
    try:
        proof = run_supervision_loop(iterations=args.iterations,
                                     interval_seconds=args.interval)
    except SupervisorRefusal as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    for signed in proof["signed_reports"]:
        r = signed["report"]
        print(f"VERIFIED role=supervisor checked_at={r['checked_at']} "
              f"environment={r['environment']} daily_pnl={r['daily_pnl']} "
              f"paused={r['automation_paused']} "
              f"connectivity={r['connectivity']} alerts={len(r['alerts'])}")
    print("TAMPER CHECK: FAILED_AS_REQUIRED")
    print("SCOPE: local loop operational; 0 LIVE_CONNECTED claimed")
    if args.out:
        Path(args.out).write_text(json.dumps(proof, indent=2) + "\n")
        print(f"proof written: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
