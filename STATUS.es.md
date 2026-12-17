# M&Q AI CONNECT — Estado (17 de diciembre de 2026)

English: [STATUS.md](STATUS.md)

**Modo: SOLO PAPEL / OBSERVACIÓN.** Connect supervisa el panel paper
de MNQ en solo lectura (solo GET, falla cerrado si no es PAPER). No
puede armar, aprobar, cerrar posiciones ni operar. Nada aquí es
automatización con dinero real.

## Lo que es verdad hoy

- **13 identidades LOCALLY_REGISTERED** en el registro C5
  (`state/connect_registry.json`): `muse` (2 de diciembre) más 12
  roles emitidos el 17 de diciembre con permiso del fundador — roles
  A1–A9 del panel (`director`, `market-data`, `dom`,
  `footprint-delta`, `volume-candle`, `market-structure`,
  `cross-market`, `validator`, `sentinel`) y las identidades de
  reporte `supervisor`, `analyst`, `moose`. Cada uno tiene su propia
  clave Ed25519; las semillas privadas viven fuera del repositorio
  (`~/.mqconnect-keys/`, modo 0600) y las claves públicas están
  fijadas en `src/mqconnect/issued_keys.json`.
- **LOCALLY_REGISTERED no es LIVE_CONNECTED.** Ningún agente está
  LIVE_CONNECTED; el registro local por sí solo no prueba un
  intercambio en vivo verificado.
- **Los informes firmados del supervisor funcionan y verifican.** La
  muestra `SUPERVISOR-REPORT-SAMPLE-2026-12-17.json` verifica contra
  la clave pública fijada del supervisor. Compruébelo usted mismo
  (solo clave pública, sin ningún secreto):

      python3 scripts/verify_report.py SUPERVISOR-REPORT-SAMPLE-2026-12-17.json
      # VERIFIED role=supervisor fingerprint=83026ecd…  (salida 0)
      # Cualquier alteración imprime FAILED y sale con 1.

- **Página de estado EN/ES:** ejecute `python3 dashboard/app.py` y
  abra `/status` (inglés) o `/status/es` (español). Ambas se generan
  desde los registros públicos fijados — sin estado inventado.

## UNISSUED — solo por mano del fundador, por diseño

- **Clave maestra del fundador: UNISSUED.** Josue la genera solo por
  su propia mano (`FOUNDER-KEY.md`); nadie la genera por él y la mitad
  privada nunca entra en chat, correo ni este repositorio. Hasta que
  lo haga, `register_live` falla cerrado — correcto y seguro.
- **Clave de Zelator: UNISSUED.** Su clave la suministra él; ningún
  agente puede inventar ni fijar una clave por otra parte.

Este trabajo de estado/verificación no emitió claves nuevas y no hay
material secreto en este repositorio.

## Pruebas

Suite completa: `~/.venvs/connect/bin/python -m pytest tests/ -q`
(base en main `7ebc3cc`: 182 pasadas; este cambio añade las pruebas
e2e de clave fijada, del CLI de verificación y de estado EN/ES).
