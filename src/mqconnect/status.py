"""Honest Connect status, derived only from pinned public records.

Sources (all public, no secrets): issued_keys.json (pinned public keys),
trusted_keys.json (founder/reviewer trust anchors), and
state/connect_registry.json (C5 registry of record).

LOCALLY_REGISTERED means a role identity + public-key fingerprint are
registered in the local C5 state. It is NOT LIVE_CONNECTED: no verified
two-way live exchange is claimed from local registration alone.
Founder and Zelator reviewer anchors are ISSUED/pinned (Dec 17,
2026 founder ruling: Muse generated locally, Josue final approval;
private seeds outside the repo). ISSUED is not LIVE_CONNECTED:
Zelator's ceiling is LOCALLY_REGISTERED and he cannot self-review
register_live; 0 agents are LIVE_CONNECTED.
Local supervisor loop operational Dec 17, 2026 (signed-report proof
committed); that is NOT external LIVE_CONNECTED (still 0).
Paper/watch only: Connect supervises the MNQ paper dashboard read-only;
it cannot arm, approve, flatten, or trade.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

_PKG = Path(__file__).resolve().parent
_REPO = _PKG.parents[1]

STRINGS = {
    "en": {
        "title": "M&Q AI CONNECT — Status",
        "paper": "Paper / watch only: read-only supervision of the MNQ paper "
                 "dashboard. Connect cannot arm, approve, flatten, or trade.",
        "local": "LOCALLY_REGISTERED (local identity + pinned public key; "
                 "not live-connected)",
        "unissued": "Trust anchors (founder + Zelator reviewer, ISSUED/pinned Dec 17, 2026)",
        "issued": "ISSUED",
        "live": "LIVE_CONNECTED",
        "none_live": "No agent is LIVE_CONNECTED. Local registration is "
                     "not a live connection.",
        "founder": "Founder (Josue Ayala-Perez) — final approval; key "
                   "generated locally by Muse per his Dec 17 ruling, "
                   "public key pinned",
        "zelator": "Zelator (ChatGPT) — independent reviewer; ceiling "
                   "LOCALLY_REGISTERED, cannot self-review register_live",
        "verify": "Verify a signed supervisor report against the pinned key:",
        "loop": "Local supervisor loop operational (Dec 17, 2026): "
                "watch-only GET of the paper dashboard, signed report, "
                "pinned-key verification, tamper fails — proof in "
                "SUPERVISOR-LOOP-PROOF-2026-12-17.json. This is not an "
                "external LIVE_CONNECTED registration; 0 agents are "
                "LIVE_CONNECTED.",
    },
    "es": {
        "title": "M&Q AI CONNECT — Estado",
        "paper": "Solo papel / observación: supervisión de solo lectura del "
                 "panel paper de MNQ. Connect no puede armar, aprobar, "
                 "cerrar posiciones ni operar.",
        "local": "LOCALLY_REGISTERED (identidad local + clave pública fijada; "
                 "no es conexión en vivo)",
        "unissued": "Anclas de confianza (fundador + revisor Zelator, "
                    "ISSUED/fijadas el 17 de diciembre de 2026)",
        "issued": "ISSUED",
        "live": "LIVE_CONNECTED",
        "none_live": "Ningún agente está LIVE_CONNECTED. El registro local "
                     "no es una conexión en vivo.",
        "founder": "Fundador (Josue Ayala-Perez) — aprobación final; "
                   "clave generada localmente por Muse según su decisión "
                   "del 17 de diciembre, clave pública fijada",
        "zelator": "Zelator (ChatGPT) — revisor independiente; techo "
                   "LOCALLY_REGISTERED, no puede auto-revisar register_live",
        "verify": "Verificar un informe firmado del supervisor contra la "
                  "clave fijada:",
        "loop": "Bucle local del supervisor operativo (17 de diciembre "
                "de 2026): GET de solo observación del panel paper, "
                "informe firmado, verificación contra la clave fijada, "
                "la alteración falla — prueba en "
                "SUPERVISOR-LOOP-PROOF-2026-12-17.json. Esto no es un "
                "LIVE_CONNECTED externo; 0 agentes están "
                "LIVE_CONNECTED.",
    },
}


def build_status(issued_path=None, trusted_path=None, registry_path=None) -> dict:
    issued = json.loads(Path(issued_path or _PKG / "issued_keys.json")
                        .read_text(encoding="utf-8"))
    trusted = json.loads(Path(trusted_path or _PKG / "trusted_keys.json")
                         .read_text(encoding="utf-8"))
    reg_path = Path(registry_path or _REPO / "state" / "connect_registry.json")
    records = []
    if reg_path.exists():
        records = json.loads(reg_path.read_text(encoding="utf-8")).get("records", [])
    locally = sorted(r["agent_id"] for r in records
                     if r.get("connection_status") == "LOCALLY_REGISTERED")
    live = sorted(r["agent_id"] for r in records
                  if r.get("connection_status") == "LIVE_CONNECTED")
    founder = trusted.get("founder") or {}
    zelator = issued.get("zelator") or {}
    unissued = []
    if founder.get("status") != "ISSUED" or not founder.get("public_key"):
        unissued.append("founder")
    if zelator.get("status") != "ISSUED" or not zelator.get("public_key"):
        unissued.append("zelator")
    return {
        "locally_registered": locally,
        "live_connected": live,
        "unissued_anchors": unissued,
        "founder_status": founder.get("status", "UNISSUED"),
        "zelator_status": zelator.get("status", "UNISSUED"),
        "supervisor_fingerprint": (issued.get("supervisor") or {}).get("fingerprint"),
        "founder_fingerprint": founder.get("fingerprint"),
        "zelator_fingerprint": zelator.get("fingerprint"),
        "mode": "PAPER_WATCH_ONLY",
    }


def render_status_html(lang: str = "en", status: dict | None = None) -> str:
    s = STRINGS.get(lang, STRINGS["en"])
    st = status or build_status()
    esc = html.escape
    local_rows = "".join(
        f"<tr><td><code>{esc(a)}</code></td>"
        f"<td><span class='badge'>LOCALLY_REGISTERED</span></td></tr>"
        for a in st["locally_registered"]
    ) or "<tr><td colspan='2'>—</td></tr>"
    unissued_rows = ""
    for anchor, label_key, status_key, fp_key in (
        ("founder", "founder", "founder_status", "founder_fingerprint"),
        ("zelator", "zelator", "zelator_status", "zelator_fingerprint"),
    ):
        status = st.get(status_key, "UNISSUED")
        fp = st.get(fp_key) or ""
        unissued_rows += (
            f"<tr><td>{esc(s[label_key])}"
            + (f"<br><code>{esc(fp)}</code>" if fp else "")
            + f"</td><td><span class='badge'>{esc(status)}</span></td></tr>"
        )
    live_line = (
        f"<strong>{len(st['live_connected'])} {esc(s['live'])}</strong>: "
        + ", ".join(esc(a) for a in st["live_connected"])
        if st["live_connected"] else esc(s["none_live"])
    )
    return (
        f"<h2>{esc(s['title'])}</h2>"
        f"<p class='note'>{esc(s['paper'])}</p>"
        f"<p class='note'>{esc(s['loop'])}</p>"
        f"<p>{live_line}</p>"
        f"<h3>{esc(s['local'])} ({len(st['locally_registered'])})</h3>"
        f"<table><tr><th>Agent / Agente</th><th>Status / Estado</th></tr>"
        f"{local_rows}</table>"
        f"<h3>{esc(s['unissued'])}</h3>"
        f"<table><tr><th>Anchor / Ancla</th><th>Status / Estado</th></tr>"
        f"{unissued_rows}</table>"
        f"<p>{esc(s['verify'])} "
        f"<code>python3 scripts/verify_report.py "
        f"SUPERVISOR-REPORT-SAMPLE-2026-12-17.json</code></p>"
    )
