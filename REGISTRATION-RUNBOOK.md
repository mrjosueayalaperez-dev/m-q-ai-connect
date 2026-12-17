# M&Q AI Connect — Registration Runbook

Built Dec 12, 2026 (founder order: finish both projects; Zelator tests
after). This runbook is the finished path from "verdict + key arrive"
to "1 of 8 live-connected" — no improvisation, no invented evidence.

## Records of record (ruled Dec 12, 2026)

- **Authentication record:** charter roster + `src/mqconnect/issued_keys.json`
  (what `exchange.py` consults). Durable key registration:
  `AgentRegistry.persist_public_key(slug, public_key_b64, evidence=...,
  issued=..., channel=...)` — fingerprint recomputed in code, never
  trusted from the caller. Commit the JSON change; it is the record.
- **Connection record:** C5 `ConnectRegistry` at
  `state/connect_registry.json` (override `MQCONNECT_REGISTRY_STATE`).
  Dashboard renders live-connected truth from this file only; no file =
  nobody live-connected.
- **Ladder record:** `src/mqconnect/ladder_state.json`, written by
  `AgentRegistry.save_ladder_state()`, applied at construction.
  Rung-skipping is refused by `set_status` before anything saves.
- Both registries must agree on fingerprints. Registration updates both.

## Registration execution (only when ALL preconditions hold)

Preconditions: completed independent verdict (condition 2 closed,
criterion 10 in Zelator's explicit words), Zelator's issued Ed25519
public key received via founder relay, fingerprint recomputed and
matched, proof of possession (signed packet verifies under the key),
founder confirmation in his own words.

1. `persist_public_key("zelator", ...)` → commit `issued_keys.json`.
2. Seed/open C5 state: `ConnectRegistry.seeded(state/connect_registry.json)`
   if absent; then `register_local("zelator", "Strategy & Independent
   Review", public_key_fingerprint=<64-hex>, evidence="<verdict ref +
   channel + date>")`.
3. Ladder evidence, no skipping: `set_status` BUILT, then LOCALLY
   TESTED, each with evidence; `save_ladder_state()`; commit.
4. First live exchange: one signed packet each direction via founder
   relay, verified by `verify_packet_signature`, recorded in audit.
5. `register_live("zelator", public_key_b64=..., verdict={ref, path,
   sha256, verdict="PASS", reviewer, signature},
   proof_of_possession={challenge, signature},
   founder_authorization={ref, path, sha256, signature})` — the only
   path to LIVE_CONNECTED. Hardened Dec 13 + Dec 14, 2026 (Zelator
   CONDITIONAL PASSes): evidence is AUTHENTICATED, not merely
   present — PoP signature checked against the issued key;
   verdict/founder artifacts must exist and hash-match; verdict must
   be unconditional PASS from a reviewer independent of the agent;
   both artifacts carry detached Ed25519 signatures
   (`verdict_signing_bytes` / `founder_authorization_signing_bytes`,
   agent + fingerprint + artifact hash bound in) verified against
   the trust anchors pinned in `src/mqconnect/trusted_keys.json`.
   Bare/unsigned evidence is refused; an UNISSUED anchor fails
   closed. Registry reload revalidates everything (re-hash +
   re-verify all signatures) or refuses the file.

   Trust-anchor pinning (before step 5 can ever succeed): the
   founder generates his Ed25519 keypair by his own hand (private
   key never enters this repo) and his PUBLIC key is pinned in
   `trusted_keys.json` by a reviewed commit recording how it
   arrived; likewise the reviewer's public key under
   `reviewers.<name>`. No agent pins its own key or invents one for
   another party. As of Dec 14, 2026 the founder anchor is UNISSUED
   and no reviewer anchor is pinned — registration correctly cannot
   complete until both exist. Zelator's staged keypair likewise
   remains his side to supply; a fingerprint alone cannot sign.
6. `set_status("zelator", "LIVE-CONNECTED", ...)`; save ladder; commit.
7. Redeploy dashboard (below); verify overview/agents pages show the
   true count; snapshot filed as evidence; founder sees it himself.

## Rollback

`rollback_live("zelator", evidence=...)` → SPECIFIED, history preserved
in audit chain and on the record. Revert the `issued_keys.json` commit
to return the key to UNISSUED (packets then fail authentication
closed). Key-compromise variant: that key is dead permanently; new
keypair + fresh proof of possession required.

## PythonAnywhere redeploy procedure (parent/founder executes)

Surface: https://josueayala369.pythonanywhere.com/connect/ (read-only).
Do not redeploy from an agent without founder word.

1. Upload the finished repo tree (src/, dashboard/, state/ if seeded)
   to the PythonAnywhere account `josueayala369`, replacing the app
   directory; keep `dashboard/wsgi.py` pointing at the app.
2. Set env `MQCONNECT_STATE` to the deployed state directory and
   `MQCONNECT_REGISTRY_STATE` to the deployed
   `state/connect_registry.json` if it differs from the repo default.
3. Reload the web app from the PythonAnywhere Web tab.
4. Verify: overview live-connected line matches C5 state; agents page
   key badges match `issued_keys.json`; audit chain VERIFIED.
5. Snapshot (`python dashboard/app.py --snapshot ...`) filed as evidence.

## Test lineage for Zelator's final independent test

`8d786bb` (39-test suite; 38 passed independently, 1 blocked by the
out-of-repo Test #1 packet path) → `d47df9f` → `0454ae4` → `3ea2882`
(C5/C6) → `ca01a24` (C3/C7/C9 incorporated; Test #1 packet vendored;
full suite green on any machine) → registration-path commits. Final
test target = finished branch head. Rev5 validator 47/47 stands.
