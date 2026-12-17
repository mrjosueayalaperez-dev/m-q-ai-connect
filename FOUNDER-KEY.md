# Founder master key — ISSUED/pinned Dec 17, 2026

**Update (Dec 17, 2026):** per your ruling that day — Muse makes the
Connect keys, you are the final approval (go-ahead 7:45 AM ET) — the
founder key was generated locally by Muse and its **public** half is
pinned in `src/mqconnect/trusted_keys.json` (fingerprint
`6e91e140c39ec03a8871574ae8dc84da934f5cb25f33e1bdc844e40b166e1b60`).
The private seed stays outside this repo in `~/.mqconnect-keys/`
(mode 0600), never in chat/email/repo. Zelator's reviewer key was
pinned the same day (fingerprint
`bc9cdbe44214ee3087f56e1bf85c6b2f6031aca2a9b8d8db14e73570f6b99528`);
his ceiling is LOCALLY_REGISTERED and he cannot self-review
`register_live`. **0 agents are LIVE_CONNECTED** — pinning connects
nothing live and authorizes no trading. The original founder-hand
steps below are kept as the record of the earlier plan and for
rotation/re-issue if ever needed.

---


Your master key proves founder authorization. Nobody generates it for
you, and the private half never enters chat, email, or this repo.
Until you do this, the founder anchor stays **UNISSUED** and
`register_live` fails closed — that is correct and safe. There is no
rush and nothing breaks while it waits.

Muse walks you through this live, one step at a time. You need a
computer with Python 3 (not your phone). Say "founder key" when ready.

## The steps (exact)

1. **Muse sends you this repo** (or opens it with you). You do nothing
   until Muse names the next tap.
2. **You run one command** in the repo folder:
   `python3 scripts/founder_key.py generate`
   It creates your private seed at `~/.mqconnect-founder/` (locked to
   your account, mode 0600) and refuses to ever overwrite it.
3. **You read the two printed lines** — `PUBLIC_KEY_B64=...` and
   `FINGERPRINT_SHA256=...`. Those two lines are public and safe.
   **Send Muse only those two lines.** Never send the seed file,
   never screenshot the folder, never paste anything else from it.
4. **You back up the seed file** (`~/.mqconnect-founder/founder.ed25519.seed`)
   somewhere only you control (your password manager's file storage,
   or an encrypted drive). If it's lost, the key is dead: you generate
   a fresh one and Muse re-pins it — recoverable, but don't lose it.
5. **Muse opens a PR** pinning your public key in
   `src/mqconnect/trusted_keys.json` (founder anchor UNISSUED → ISSUED,
   recording that it arrived from you, this date, this channel).
6. **You verify before merging:** run
   `python3 scripts/founder_key.py show-public` and check the
   fingerprint matches the PR character for character. Muse reads
   both aloud with you. Mismatch = do not merge, tell Muse.
7. **You tap Merge.** That merge is the pinning act. Only then can
   founder authorizations verify.

## Later, when an authorization needs your signature

Muse gives you one exact command with three values filled in:

`python3 scripts/founder_key.py sign-authorization <agent> <fingerprint> <artifact-sha256>`

You run it, it prints one `SIGNATURE_B64=...` line, you send Muse
only that line. Muse never sees your private key; the signature
proves you authorized that exact agent, key, and document — nothing else.

## What this does NOT do

Pinning your key does not register Zelator or anyone else, does not
connect anything live, and does not authorize trading. Each of those
stays its own separate founder decision. Zelator's reviewer key is ISSUED/pinned (see update above);
he still cannot self-review or register himself live.
