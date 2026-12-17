# M&Q AI CONNECT Dashboard — Deployment README

**Status: NOT DEPLOYED.** This document prepares a deployment; it does
not make one. Deploying the dashboard is a founder decision (charter
§8: no autonomous deployment), and per the founder directive it comes
after Zelator's independent review of the build evidence. Follow these
steps only when that decision is on record.

The dashboard is a **read-only view** of a Connect state directory:
the exchange, the audit chain, and the agent registry with ladder
statuses and signing-key state. It accepts no input and holds no
credentials.

## What must NEVER be uploaded or deployed

- **The operator key store `~/.mqconnect-keys/`** — it contains
  Muse's Ed25519 **private** key (`muse.ed25519.seed`). Private keys
  never leave the operator machine: not to a host, not to a repo, not
  to a chat. The dashboard needs no key material to render.
- Any `.keys/` directory, any `*.seed` file, any private key of any
  agent, in any form.
- Zelator has **no key to upload**: his registry slot is UNISSUED
  until his real public key arrives in a packet from him via the
  founder relay. (Public keys are not secrets; they live in
  `src/mqconnect/issued_keys.json` and travel with the code.)

## Option A — PythonAnywhere (free tier, $0)

PythonAnywhere hosts WSGI apps; `dashboard/wsgi.py` in this repo is
the adapter. Steps (founder's account, founder's hands):

1. Upload the repository (without `.git` is fine) to
   `/home/<user>/mq-ai-connect` using the Files tab or a git clone.
   Do **not** upload `~/.mqconnect-keys/` (it is not in the repo —
   keep it that way).
2. Decide which state the hosted page renders and set
   `MQCONNECT_STATE` to that directory's absolute path (e.g.
   `/home/<user>/mq-ai-connect/live_state`). The state directory must
   exist on the host; an empty state renders an empty-but-valid page.
3. Web tab → Add a new web app → Manual configuration → Python 3.12.
4. In the WSGI configuration file, replace the contents with:

   ```python
   import os, sys
   os.environ["MQCONNECT_STATE"] = "/home/<user>/mq-ai-connect/live_state"
   sys.path.insert(0, "/home/<user>/mq-ai-connect/dashboard")
   from wsgi import application
   ```

5. Reload the web app. Open the site URL and check all four views:
   `/`, `/exchange`, `/audit`, `/agents`. The Overview must show the
   audit chain VERIFIED and the signing-key line (Muse ISSUED,
   Zelator UNISSUED).
6. Free-tier note: the app sleeps when idle and must be renewed from
   the Web tab before its "best before" date — the same discipline as
   the existing Command Dashboard.

## Option B — Any host that runs a Python process ($0 tiers exist)

```bash
MQCONNECT_HOST=0.0.0.0 MQCONNECT_PORT=8765 MQCONNECT_STATE=/path/to/state \
    ~/.venvs/connect/bin/python dashboard/app.py
```

`MQCONNECT_PORT` falls back to `PORT` when unset, as most hosts set
`PORT`. Binding to `0.0.0.0` exposes the page to the network: the page
is read-only and carries no secrets, but it does display message
subjects and audit contents — put it behind the host's own access
controls if the state is anything but public demo data.

## After any deployment

- Record the deployed revision (commit hash) and environment in the
  evidence report — packets claiming `evidence_class: deployment`
  must name both (Rev5 spec §4, deployment-naming rule).
- The ladder discipline does not change with hosting: a reachable
  dashboard makes no agent LIVE-CONNECTED. Only an authenticated
  exchange with a real counterparty does that.
