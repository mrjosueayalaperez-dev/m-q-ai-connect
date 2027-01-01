"""Bilingual EN/ES mobile TechOps Command Center (static HTML generator).
Honest states only; unverified never rendered operational."""
import html, time
L={"en":dict(title="TechOps Command Center",health="Infrastructure health",agents="Agent status",
 conn="Connectivity / heartbeat",inc="Active incidents",diag="Diagnostics",rep="Proposed repairs",
 rec="Recovery verification",opex="Operating expenses",val="Independent validation",
 paper="PAPER ONLY — trading permission FALSE"),
"es":dict(title="Centro de Comando TechOps",health="Salud de infraestructura",agents="Estado de agentes",
 conn="Conectividad / latido",inc="Incidentes activos",diag="Diagnósticos",rep="Reparaciones propuestas",
 rec="Verificación de recuperación",opex="Gastos operativos",val="Validación independiente",
 paper="SOLO PAPEL — permiso de trading FALSO")}
OPEX=[("Render backend+worker","~$14/mo"),("Temporal","pay-go, credits verify live"),
 ("GitHub","$0 free tier"),("OpenAI Analyst","pay-per-token, cap required"),
 ("TechOps incremental (assumption)","$0-75/mo"),("Specialist escalation","$150-250/hr on demand")]
def render(checks, incidents, proposals, validation, lang="en"):
    t=L[lang]; rows="".join(
      f"<tr><td>{html.escape(c.provider)}</td><td class='{c.state}'>{c.state}</td>"
      f"<td>{html.escape(c.detail)}</td><td>{time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime(c.ts))}</td></tr>"
      for c in checks)
    inc="".join(f"<li>{html.escape(i['provider'])} {i['state']} {i['severity']} → {i['escalation']}</li>" for i in incidents) or "<li>—</li>"
    rep="".join(f"<li>{html.escape(p['provider'])}: {html.escape(p['proposal'])}</li>" for p in proposals) or "<li>—</li>"
    opex="".join(f"<li>{html.escape(a)}: {html.escape(b)}</li>" for a,b in OPEX)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{t['title']}</title>
<style>body{{font-family:system-ui;margin:12px}}table{{width:100%;border-collapse:collapse;font-size:14px}}
td,th{{border:1px solid #ccc;padding:6px}}.OPERATIONAL{{color:green}}.BLOCKED,.OFFLINE{{color:#b00}}
.UNVERIFIED,.DEGRADED{{color:#a60}}</style></head><body><h1>{t['title']}</h1><p><b>{t['paper']}</b></p>
<p>T1 Ops Watch · T2 Ops Engineer · T3 Independent Validator</p>
<h2>{t['health']} / {t['conn']}</h2><table>{rows}</table>
<h2>{t['agents']}</h2><p>A1-A9 supporting-only · Connect 0 live-connected · TechOps separate</p>
<h2>{t['inc']}</h2><ul>{inc}</ul><h2>{t['diag']} / {t['rep']}</h2><ul>{rep}</ul>
<h2>{t['rec']}</h2><p>{html.escape(str(validation))}</p>
<h2>{t['opex']}</h2><ul>{opex}</ul><h2>{t['val']}</h2><p>{html.escape(validation.get('operational_acceptance','PENDING'))}</p>
</body></html>"""
