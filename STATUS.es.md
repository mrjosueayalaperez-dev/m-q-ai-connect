# M&Q AI CONNECT — Estado (17 de diciembre de 2026)

English: [STATUS.md](STATUS.md)

**Modo: SOLO PAPEL / OBSERVACIÓN.** Connect supervisa el panel paper
de MNQ en solo lectura (solo GET, falla cerrado si no es PAPER). No
puede armar, aprobar, cerrar posiciones ni operar. Nada aquí es
automatización con dinero real.

## Lo que es verdad hoy

- **14 identidades LOCALLY_REGISTERED** en el registro C5
  (`state/connect_registry.json`): las 13 anteriores del 17 de
  diciembre (`muse` del 2 de diciembre, roles A1–A9 del panel
  `director`, `market-data`, `dom`, `footprint-delta`,
  `volume-candle`, `market-structure`, `cross-market`, `validator`,
  `sentinel`, y las identidades de reporte `supervisor`, `analyst`,
  `moose`) **más `zelator`** (revisor independiente), cuya clave ya
  está ISSUED/fijada. Cada uno tiene su propia clave Ed25519; las
  semillas privadas viven fuera del repositorio
  (`~/.mqconnect-keys/`, modo 0600) y las claves públicas están
  fijadas en `src/mqconnect/issued_keys.json`.
- **Claves del fundador y de Zelator: ISSUED/fijadas el 17 de
  diciembre de 2026.** Según la decisión de Josue ese día (Muse crea
  las claves de Connect; él es la aprobación final; autorización
  7:45 AM ET), Muse generó ambas localmente; solo las mitades
  públicas están en este repositorio
  (`src/mqconnect/trusted_keys.json`: ancla del fundador + ancla del
  revisor Zelator). Huella del fundador
  `6e91e140c39ec03a8871574ae8dc84da934f5cb25f33e1bdc844e40b166e1b60`;
  huella de Zelator
  `bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528`.
- **LOCALLY_REGISTERED / ISSUED no es LIVE_CONNECTED.** **0 agentes
  están LIVE_CONNECTED**; el registro local ni la fijación de claves
  prueban un intercambio en vivo verificado. El techo de Zelator es
  LOCALLY_REGISTERED: como revisor **no puede auto-revisar**
  `register_live` (la auto-revisión se rechaza en el código), y el
  registro en vivo aún requiere prueba de posesión, veredicto PASS
  incondicional de un revisor independiente y autorización firmada
  del fundador nombrando al agente.
- **Los informes firmados del supervisor funcionan y verifican:**

      python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
      # VERIFIED role=supervisor fingerprint=83026ecd…  (salida 0)

- **Bucle local del supervisor: OPERATIVO (prueba del 17 de
  diciembre de 2026).**
  `python3 scripts/supervisor_loop.py --iterations 3 --interval 5`
  ejecutó 3 GET de solo observación del estado del panel paper;
  cada informe fue firmado con la clave del rol supervisor,
  verificado contra la clave pública fijada, y una copia alterada
  falló la verificación. Prueba:
  `SUPERVISOR-LOOP-PROOF-2026-12-17.json` (PAPER, sin posición,
  P&L diario +$96.00, automatización en pausa, conectividad
  NOT_CONNECTED alertada con honestidad — la verdad del feed en
  vivo sigue sin probarse). **Un bucle local no es un
  LIVE_CONNECTED externo:** 0 agentes están LIVE_CONNECTED y las
  puertas de `register_live` (prueba de posesión, PASS
  incondicional independiente, autorización firmada del fundador)
  no cambian.
- **Paquete de revisión independiente:**
  `REVIEW-PACKET-2026-12-17.md` / `.json` — matriz de capacidades
  (supervisor, claves, informes firmados, registro, estado EN/ES,
  registro en vivo) con evidencia y brechas honestas, y recepción/
  verificación de informes firmados A1–A9
  (`python3 scripts/review_packet.py <A1.json> ... <A9.json>`).
  Los nueve informes firmados A1–A9 fueron recibidos y verificados
  contra las claves fijadas (PR #15, 17 dic 2026;
  `review-reports-2026-12-17/`). Veredicto actual
  **READY_FOR_INDEPENDENT_REVIEW_NOT_100** (9/9 verificados;
  0 LIVE_CONNECTED — no es 100%). A9 (centinela) es **WATCH_ONLY**
  (solo observación, sin autoridad de ejecución) en espera del PASS
  incondicional de Zelator; todos los informes llevan
  `trade_permission=false`. Un informe firmado prueba autoría, no
  una conexión en vivo; las puertas de `register_live` no cambian.
- **Página de estado EN/ES:** ejecute `python3 dashboard/app.py` y
  abra `/status` (inglés) o `/status/es` (español), generada desde
  los registros públicos fijados — sin estado inventado.

No hay material secreto en este repositorio. Fijar estas claves no
conecta nada en vivo ni autoriza operar.

## Pruebas

Suite completa: `~/.venvs/connect/bin/python -m pytest tests/ -q`
(main `594c82c` / PR #15: 195 pasadas + 12 pruebas de recepción
firmada A1–A9, según el registro de construcción del 17 dic 2026).
