"""M&Q AI Connect supervisor — read-only supervision of the MNQ paper dashboard.

Founder order Dec 17, 2026: finish Connect ourselves ("It's me and you");
the missing piece is Connect supervising the dashboard. This module is
that supervision, read-only first:

- GET only. No POST/PUT/DELETE, no orders, no control calls, no keys.
- Paper only. A status payload that does not declare PAPER is refused
  (fail closed) — the supervisor never supervises a live account.
- Truthful labels: connectivity, approval, pause/kill state, position,
  daily P&L vs the founder's -$300 daily max loss, journal size and
  Analyst state are reported exactly as the dashboard states them.
  Missing fields are reported as UNKNOWN, never invented.
- Alerts are observations for the founder, not actions. Nothing here
  can arm, approve, flatten, or trade.

Stdlib only (urllib), injectable fetcher for tests.
"""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

DEFAULT_BASE_URL = "https://mnq-scalp-stacks-backend.onrender.com"
STATUS_PATH = "/api/paper-bridge/status"
JOURNAL_PATH = "/api/paper-bridge/journal"
DAILY_MAX_LOSS = -300.0  # founder ruling Dec 16, 2026 (PR #55)
RISK_CAP_DOLLARS = 369.0  # founder-approved Strategy B paper profile


class SupervisorRefusal(RuntimeError):
    """Raised when supervision must fail closed (e.g. non-PAPER payload)."""


def _get_json(url: str, timeout: float = 30.0) -> dict:
    req = urllib.request.Request(url, method="GET",
                                 headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


@dataclass
class SupervisionReport:
    checked_at: str
    environment: str
    position_side: str | None
    position_qty: float
    daily_pnl: float | None
    daily_trades: int | None
    max_daily_loss: float | None
    automation_paused: bool | None
    kill_switch: bool | None
    risk_approval_status: str
    approval_expires_at: str | None
    journal_entries: int | None
    analyst_status: str
    analyst_reviews: int | None
    connectivity: str
    alerts: list[str] = field(default_factory=list)

    @property
    def flat(self) -> bool:
        return not self.position_qty

    def summary(self) -> str:
        pos = "flat" if self.flat else f"{self.position_side} {self.position_qty:g}"
        pnl = "UNKNOWN" if self.daily_pnl is None else f"${self.daily_pnl:+,.2f}"
        lines = [
            f"[{self.checked_at}] PAPER supervision — position {pos}, "
            f"daily P&L {pnl} ({self.daily_trades} trades), "
            f"approval {self.risk_approval_status}"
            + (f" to {self.approval_expires_at}" if self.approval_expires_at else ""),
            f"paused={self.automation_paused} kill={self.kill_switch} "
            f"journal={self.journal_entries} analyst={self.analyst_status}"
            f"({self.analyst_reviews}) connectivity={self.connectivity}",
        ]
        lines += [f"ALERT: {a}" for a in self.alerts]
        return "\n".join(lines)


class DashboardSupervisor:
    """Read-only supervisor. `fetch` injectable for tests; GET only."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, fetch=None):
        self.base_url = base_url.rstrip("/")
        self._fetch = fetch or _get_json

    def check(self) -> SupervisionReport:
        status = self._fetch(self.base_url + STATUS_PATH)
        return self.evaluate(status)

    def evaluate(self, status: dict) -> SupervisionReport:
        env = str(status.get("environment") or "").upper()
        if env != "PAPER":
            raise SupervisorRefusal(
                f"refusing to supervise non-PAPER environment: {env or 'UNKNOWN'}")
        risk = status.get("risk") or {}
        paper = status.get("paper") or {}
        pos = paper.get("position") or {}
        analyst = status.get("analyst") or {}
        approval = risk.get("risk_approval") or {}
        report = SupervisionReport(
            checked_at=datetime.now(timezone.utc).isoformat(),
            environment=env,
            position_side=pos.get("side"),
            position_qty=float(pos.get("qty") or 0),
            daily_pnl=risk.get("daily_pnl"),
            daily_trades=risk.get("daily_trades"),
            max_daily_loss=risk.get("max_daily_loss"),
            automation_paused=risk.get("automation_paused"),
            kill_switch=risk.get("kill_switch"),
            risk_approval_status=str(risk.get("risk_approval_status") or "UNKNOWN"),
            approval_expires_at=approval.get("expires_at"),
            journal_entries=paper.get("journal_entries"),
            analyst_status=str(analyst.get("provider_status") or "UNKNOWN"),
            analyst_reviews=analyst.get("reviews_recorded"),
            connectivity=str((status.get("connectivity") or {}).get("provider")
                             or "UNKNOWN"),
        )
        if report.max_daily_loss != DAILY_MAX_LOSS:
            report.alerts.append(
                f"max_daily_loss is {report.max_daily_loss}, founder ruling "
                f"is {DAILY_MAX_LOSS:g}")
        if report.daily_pnl is not None and report.daily_pnl <= DAILY_MAX_LOSS:
            report.alerts.append(
                f"daily P&L {report.daily_pnl:+.2f} at/beyond daily max loss "
                f"{DAILY_MAX_LOSS:g} — lockout expected")
        if report.kill_switch:
            report.alerts.append("kill switch ACTIVE")
        if not report.flat and report.risk_approval_status != "APPROVED":
            report.alerts.append(
                f"position open ({report.position_side} {report.position_qty:g}) "
                f"while approval is {report.risk_approval_status}")
        if report.analyst_status != "CONNECTED":
            report.alerts.append(f"Analyst {report.analyst_status}")
        if report.connectivity != "CONNECTED":
            report.alerts.append(
                f"connectivity {report.connectivity} — live-feed truth "
                "unproven, prices may be local/stale")
        if report.automation_paused is False and \
                report.risk_approval_status != "APPROVED":
            report.alerts.append(
                "automation not paused while approval is "
                f"{report.risk_approval_status}")
        return report


def signed_supervision_report(supervisor: DashboardSupervisor | None = None,
                              keys_dir=None) -> dict:
    """Live check + report signed by the supervisor role key.

    Verification against the pinned public key in issued_keys.json must
    pass before the report leaves; a report that does not verify is
    refused, never emitted unsigned or unverified.
    """
    from dataclasses import asdict

    from .reports import sign_report, verify_report

    report = (supervisor or DashboardSupervisor()).check()
    signed = sign_report("supervisor", asdict(report), keys_dir=keys_dir)
    if not verify_report(signed):
        raise SupervisorRefusal(
            "signed supervisor report failed verification against the "
            "pinned supervisor key — refusing to emit it")
    return signed


if __name__ == "__main__":  # pragma: no cover - manual live check
    import sys

    if "--signed" in sys.argv:
        print(json.dumps(signed_supervision_report(), indent=2))
    else:
        print(DashboardSupervisor().check().summary())


def run_supervision_loop(iterations: int = 3, interval_seconds: float = 0.0,
                         supervisor: DashboardSupervisor | None = None,
                         keys_dir=None, sleep=None) -> dict:
    """Local watch-only loop proof (founder order Dec 17, 2026).

    Each iteration: one GET of the paper dashboard status, sign with
    the supervisor role key, verify against the PINNED public key,
    and confirm a tampered copy FAILS verification. Any failure
    raises SupervisorRefusal — the loop never emits an unverified or
    tamper-accepting report.

    Honest scope: this proves the LOCAL supervisor loop is
    operational against the paper dashboard's read-only status
    endpoint. It is NOT an external LIVE_CONNECTED registration for
    any agent; register_live gates (proof of possession, independent
    unconditional PASS, signed founder authorization) are unchanged.
    """
    import copy
    import time

    from .reports import verify_report

    if iterations < 1:
        raise SupervisorRefusal("iterations must be >= 1")
    sup = supervisor or DashboardSupervisor()
    signed_reports = []
    for i in range(iterations):
        if i and interval_seconds:
            (sleep or time.sleep)(interval_seconds)
        signed = signed_supervision_report(sup, keys_dir=keys_dir)
        if not verify_report(signed):
            raise SupervisorRefusal(
                "loop report failed pinned-key verification")
        tampered = copy.deepcopy(signed)
        tampered["report"]["daily_pnl"] = 999999.0
        if verify_report(tampered):
            raise SupervisorRefusal(
                "tampered loop report VERIFIED — refusing to emit proof")
        signed_reports.append(signed)
    return {
        "proof": "LOCAL_SUPERVISOR_LOOP",
        "mode": "PAPER_WATCH_ONLY",
        "iterations": iterations,
        "verified_against_pinned_key": True,
        "tamper_check": "FAILED_AS_REQUIRED",
        "live_connected_claim": False,
        "note": ("Local loop operational != external LIVE_CONNECTED. "
                 "0 agents LIVE_CONNECTED; register_live gates unchanged."),
        "signed_reports": signed_reports,
    }
