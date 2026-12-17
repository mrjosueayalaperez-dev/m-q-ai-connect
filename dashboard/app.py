#!/usr/bin/env python3
"""M&Q AI CONNECT — local dashboard surface.

Renders the Connect view the founder asked for: the exchange (messages
and their statuses), the hash-chained audit log with its verification
state, and the 15-agent registry with charter-ladder statuses and
signing-key state.

It reads a Connect state directory (default: the repo's demo_state/,
override with MQCONNECT_STATE) and serves on 127.0.0.1:8765 by
default. Host and port are configurable for a future founder-approved
remote deployment (see DEPLOYMENT-README.md): MQCONNECT_HOST /
MQCONNECT_PORT (or PORT). It is NOT the deployed Command Dashboard
and modifies nothing there. A static snapshot can be rendered with:

    python dashboard/app.py --snapshot dashboard/snapshot.html
"""
from __future__ import annotations

import html
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mqconnect.audit import read_records, verify_chain  # noqa: E402
from mqconnect.connect_registry import (  # noqa: E402
    LIVE_CONNECTED,
    ConnectRegistry,
    default_state_path,
)
from mqconnect.registry import TEAMS, AgentRegistry  # noqa: E402
from mqconnect.status import render_status_html  # noqa: E402

STATE = Path(os.environ.get("MQCONNECT_STATE", REPO / "demo_state"))
HOST = os.environ.get("MQCONNECT_HOST", "127.0.0.1")
PORT = int(os.environ.get("MQCONNECT_PORT", os.environ.get("PORT", "8765")))

CSS = """
body{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1100px;padding:0 1rem;color:#1c2430}
h1{font-size:1.5rem} h2{margin-top:2rem;font-size:1.15rem}
table{border-collapse:collapse;width:100%;margin:.5rem 0}
th,td{border:1px solid #c9d2dd;padding:.35rem .5rem;text-align:left;font-size:.86rem;vertical-align:top}
th{background:#eef2f7}
.badge{display:inline-block;padding:.05rem .45rem;border-radius:.6rem;background:#e8edf3;font-size:.75rem}
.sim{background:#f6d860;color:#5b4a00;font-weight:600}
.ok{color:#137333;font-weight:600}.bad{color:#b3261e;font-weight:600}
nav a{margin-right:1rem}
code{font-size:.8rem;word-break:break-all}
.note{background:#f4f6f9;border:1px solid #d5dde6;padding:.6rem .8rem;border-radius:.4rem}
"""


def esc(x) -> str:
    return html.escape(str(x))


def load_state() -> dict:
    store = STATE / "exchange.json"
    data = {"messages": {}, "rejections": []}
    if store.exists():
        data = json.loads(store.read_text(encoding="utf-8"))
    return data


def page(title: str, body: str) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{esc(title)}</title><style>{CSS}</style></head><body>"
        "<h1>M&amp;Q AI CONNECT</h1>"
        "<nav><a href='/'>Overview</a><a href='/status'>Status</a>"
        "<a href='/status/es'>Estado</a><a href='/exchange'>Exchange</a>"
        "<a href='/audit'>Audit chain</a><a href='/agents'>Agent registry</a></nav>"
        f"{body}</body></html>"
    )


def key_cell(agent) -> str:
    """Signing-key state for the registry view: ISSUED with the public
    fingerprint, or UNISSUED — an UNISSUED agent's packets cannot be
    authenticated, and the dashboard says so."""
    if agent.key_status == "ISSUED" and agent.public_key_fingerprint:
        return (
            "<span class='badge'>ISSUED</span> "
            f"<code>{esc(agent.public_key_fingerprint[:16])}…</code>"
        )
    return "<span class='badge'>UNISSUED</span>"


def live_connected_agents() -> list[dict]:
    """Connection truth comes from the C5 registry of record
    (state/connect_registry.json). No state file = nobody is
    live-connected; the dashboard never claims otherwise."""
    path = default_state_path()
    if not path.exists():
        return []
    try:
        registry = ConnectRegistry(path)
    except Exception:
        return []
    return [r for r in registry.all()
            if r["connection_status"] == LIVE_CONNECTED]


def overview() -> str:
    data = load_state()
    ok, bad_seq, detail = verify_chain(STATE / "audit.jsonl")
    registry = AgentRegistry()
    issued = [a for a in registry.agents.values() if a.key_status == "ISSUED"]
    unissued = [a for a in registry.agents.values()
                if a.key_status != "ISSUED"]
    auth_line = (
        "Signing keys issued: <strong>"
        + (", ".join(esc(a.name) for a in issued) if issued else "none")
        + "</strong>. "
        + (f"{len(unissued)} registered agents remain UNISSUED; packets "
           "from UNISSUED agents cannot be authenticated."
           if unissued else "Every registered agent has an issued key.")
    )
    live = live_connected_agents()
    if live:
        live_line = (
            f"<strong>{len(live)} agent(s) LIVE-CONNECTED</strong>: "
            + ", ".join(esc(r["agent_id"]) for r in live)
            + " (verified two-way exchange on record)."
        )
    else:
        live_line = "No agent is LIVE-CONNECTED yet."
    counts: dict[str, int] = {}
    for rec in data["messages"].values():
        counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    rows = "".join(
        f"<tr><td>{esc(k)}</td><td>{v}</td></tr>" for k, v in sorted(counts.items())
    ) or "<tr><td colspan='2'>No messages yet — run demo/run_demo.py</td></tr>"
    chain = (
        f"<span class='ok'>VERIFIED</span> — {esc(detail)}"
        if ok
        else f"<span class='bad'>BROKEN at seq {bad_seq}</span> — {esc(detail)}"
    )
    body = f"""
<h2>Overview</h2>
<p class='note'>Transport: <strong>founder relay</strong> (file packets the founder
carries). {live_line}
Simulated packets are labeled <span class='badge sim'>SIMULATED</span> wherever they appear.</p>
<table><tr><th>Message status</th><th>Count</th></tr>{rows}</table>
<p>Recorded rejections: <strong>{len(data['rejections'])}</strong></p>
<p>Audit chain: {chain}</p>
<p>{auth_line} Per-role dashboard keys (A1–A9, supervisor, analyst): see <a href='/status'>Status</a>.</p>
<p>Governing rules: Rev5 Combined Interface Specification (adopted Dec 2, 2026;
fingerprints in <code>reference/VERIFICATION.md</code>).</p>
"""
    return page("M&Q AI CONNECT — Overview", body)


def exchange_page() -> str:
    data = load_state()
    rows = ""
    for rec in data["messages"].values():
        env = rec["envelope"]
        sim = "<span class='badge sim'>SIMULATED</span>" if rec.get("simulated") else ""
        signed = "<span class='badge'>SIGNED</span>" if rec.get("signature") else ""
        rows += (
            "<tr>"
            f"<td><code>{esc(rec['message_id'])}</code>{sim}{signed}</td>"
            f"<td>{esc(env['author'])} → {esc(env['addressee'])}</td>"
            f"<td>{esc(env['task_type'])}</td>"
            f"<td>{esc(env['subject'])}</td>"
            f"<td><span class='badge'>{esc(rec['status'])}</span></td>"
            f"<td>{esc(rec.get('attempts', 0))}</td>"
            f"<td><code>{esc(rec.get('in_reply_to') or '—')}</code></td>"
            "</tr>"
        )
    rej = ""
    for r in data["rejections"]:
        rej += (
            "<tr>"
            f"<td><code>{esc(r['rejection_id'])}</code></td>"
            f"<td>{esc('; '.join(r['reasons']))}</td>"
            f"<td>{esc(r['ts'])}</td></tr>"
        )
    body = f"""
<h2>Exchange — messages</h2>
<table><tr><th>Message</th><th>Route</th><th>Type</th><th>Subject</th><th>Status</th><th>Attempts</th><th>In reply to</th></tr>
{rows or "<tr><td colspan='7'>No messages yet.</td></tr>"}</table>
<h2>Recorded rejections</h2>
<table><tr><th>Rejected packet</th><th>Reasons</th><th>When</th></tr>
{rej or "<tr><td colspan='3'>None.</td></tr>"}</table>
"""
    return page("M&Q AI CONNECT — Exchange", body)


def audit_page() -> str:
    records = read_records(STATE / "audit.jsonl")
    ok, bad_seq, detail = verify_chain(STATE / "audit.jsonl")
    banner = (
        f"<p class='ok'>Chain VERIFIED — {esc(detail)}</p>"
        if ok
        else f"<p class='bad'>Chain BROKEN at seq {bad_seq} — {esc(detail)}</p>"
    )
    rows = ""
    for rec in records:
        rows += (
            "<tr>"
            f"<td>{rec['seq']}</td><td>{esc(rec['ts'])}</td>"
            f"<td>{esc(rec['event'])}</td>"
            f"<td><code>{esc(json.dumps(rec['data'], ensure_ascii=False))}</code></td>"
            f"<td><code>{esc(rec['hash'][:16])}…</code></td>"
            f"<td><code>{esc(rec['prev_hash'][:16])}…</code></td>"
            "</tr>"
        )
    body = f"""
<h2>Audit chain (hash-linked, tamper-evident)</h2>
{banner}
<table><tr><th>Seq</th><th>Time (ET)</th><th>Event</th><th>Data</th><th>Hash</th><th>Prev hash</th></tr>
{rows or "<tr><td colspan='6'>No audit records yet.</td></tr>"}</table>
"""
    return page("M&Q AI CONNECT — Audit chain", body)


def agents_page() -> str:
    registry = AgentRegistry()
    body = "<h2>Agent registry — charter status ladder</h2>"
    live = live_connected_agents()
    live_note = (
        f"{len(live)} agent(s) LIVE-CONNECTED: "
        + ", ".join(esc(r["agent_id"]) for r in live) + "."
        if live else "No agent is LIVE-CONNECTED yet."
    )
    body += (
        "<p class='note'>REGISTERED means listed — nothing more. "
        + live_note + "</p>"
    )
    for team in TEAMS:
        agents = registry.team_agents(team["slug"])
        if not agents:
            continue
        body += f"<h3>{esc(team['name'])}</h3>"
        body += "<table><tr><th>Agent</th><th>Role</th><th>Project</th><th>Status</th><th>Signing key</th><th>Evidence</th></tr>"
        for a in agents:
            ev = "<br>".join(esc(e) for e in a.status_evidence) or "—"
            body += (
                f"<tr><td>{esc(a.name)}</td><td>{esc(a.role)}</td>"
                f"<td>{esc(a.owner_project)}</td>"
                f"<td><span class='badge'>{esc(a.status)}</span></td>"
                f"<td>{key_cell(a)}</td><td>{ev}</td></tr>"
            )
        body += "</table>"
    unteamed = [a for a in registry.agents.values() if a.team is None]
    if unteamed:
        body += "<h3>No team assignment</h3>"
        body += "<table><tr><th>Agent</th><th>Role</th><th>Project</th><th>Status</th><th>Signing key</th><th>Evidence</th></tr>"
        for a in unteamed:
            ev = "<br>".join(esc(e) for e in a.status_evidence) or "—"
            body += (
                f"<tr><td>{esc(a.name)}</td><td>{esc(a.role)}</td>"
                f"<td>{esc(a.owner_project)}</td>"
                f"<td><span class='badge'>{esc(a.status)}</span></td>"
                f"<td>{key_cell(a)}</td><td>{ev}</td></tr>"
            )
        body += "</table>"
    return page("M&Q AI CONNECT — Agent registry", body)


def status_page() -> str:
    return page("M&Q AI CONNECT — Status", render_status_html("en"))


def status_page_es() -> str:
    return page("M&Q AI CONNECT — Estado", render_status_html("es"))


ROUTES = {"/": overview, "/status": status_page, "/status/es": status_page_es,
          "/exchange": exchange_page, "/audit": audit_page, "/agents": agents_page}


def render_all() -> str:
    parts = []
    for path in ("/", "/status", "/status/es", "/exchange", "/audit", "/agents"):
        parts.append(ROUTES[path]())
    return "\n<hr>\n".join(parts)


def main() -> int:
    if "--snapshot" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--snapshot") + 1])
        out.write_text(render_all(), encoding="utf-8")
        print(f"snapshot written: {out}")
        return 0
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            handler = ROUTES.get(self.path)
            if handler is None:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"not found")
                return
            body = handler().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # keep the console quiet
            pass

    server = HTTPServer((HOST, PORT), Handler)
    print(f"M&Q AI CONNECT dashboard: http://{HOST}:{PORT}  (state: {STATE})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
