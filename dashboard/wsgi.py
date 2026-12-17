"""WSGI adapter for hosting the Connect dashboard (e.g. PythonAnywhere).

The dashboard's page functions return complete HTML documents; this
adapter dispatches WSGI requests to the same ROUTES table app.py
serves over HTTP, so the hosted page and the local page are the same
code. Configuration is by environment, exactly as in app.py:
MQCONNECT_STATE selects the Connect state directory to render.

The dashboard is a read-only view. It needs NO key material: never
upload the operator key store (~/.mqconnect-keys/) or any private
key to a host. See DEPLOYMENT-README.md before deploying anywhere —
deployment is a founder decision and has NOT been made.
"""
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parent / "src"))

import app as _dashboard  # noqa: E402  (dashboard/app.py)


def application(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    handler = _dashboard.ROUTES.get(path)
    if handler is None:
        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"not found"]
    body = handler().encode("utf-8")
    start_response(
        "200 OK",
        [("Content-Type", "text/html; charset=utf-8"),
         ("Content-Length", str(len(body)))],
    )
    return [body]
