#!/usr/bin/env python3
"""Build the independent review packet, intaking signed A1-A9 reports.

    python3 scripts/review_packet.py [A1.json ... A9.json] \
        [--out-md REVIEW-PACKET-2026-12-17.md] \
        [--out-json REVIEW-PACKET-2026-12-17.json] [--issued PATH]

Exit 0 = packet built (verdict printed; INCOMPLETE is a successful,
honest build, not an error), 2 = unreadable input. Public keys only;
no private seed is read and nothing is connected live.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mqconnect.review_packet import (  # noqa: E402
    build_packet, load_signed_reports, render_packet_md)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    opts = {"--out-md": None, "--out-json": None, "--issued": None}
    paths = []
    i = 0
    while i < len(argv):
        if argv[i] in opts:
            if i + 1 >= len(argv):
                print(f"usage: review_packet.py [reports...] "
                      f"[{'|'.join(opts)} PATH]", file=sys.stderr)
                return 2
            opts[argv[i]] = argv[i + 1]
            i += 2
        else:
            paths.append(argv[i])
            i += 1
    try:
        signed = load_signed_reports(paths)
    except Exception as exc:
        print(f"ERROR: cannot read signed report: {exc}", file=sys.stderr)
        return 2
    packet = build_packet(signed, issued_path=opts["--issued"])
    md = render_packet_md(packet)
    if opts["--out-md"]:
        Path(opts["--out-md"]).write_text(md, encoding="utf-8")
    else:
        print(md)
    if opts["--out-json"]:
        Path(opts["--out-json"]).write_text(
            json.dumps(packet, indent=2) + "\n", encoding="utf-8")
    print(f"VERDICT {packet['verdict']} "
          f"verified={len(packet['verified_agents'])}/9 "
          f"local={len(packet['locally_registered'])} "
          f"live={len(packet['live_connected'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
