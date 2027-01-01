"""T3 Independent Technical Validator. Deliberately imports only SAFETY
constants, shares no state with T1/T2, re-derives verdicts from raw checks."""
from .core import SAFETY, PROVIDERS
class Validator:
    id="T3"
    def validate(self, checks, proposals, audit_ok, days_green=0, sessions=0):
        findings=[]
        if SAFETY["trading_permission"] or SAFETY["live_order_authorization"]:
            findings.append("FAIL safety flags")
        seen={c.provider for c in checks}
        if seen!=set(PROVIDERS): findings.append(f"FAIL coverage missing={set(PROVIDERS)-seen}")
        for c in checks:
            if c.state=="OPERATIONAL" and c.heartbeat_ts and c.ts-c.heartbeat_ts>300:
                findings.append(f"FAIL stale-as-operational {c.provider}")
        for p in proposals:
            if p.get("applies_automatically"): findings.append("FAIL autonomous repair")
        if not audit_ok: findings.append("FAIL audit chain")
        blocked=[c.provider for c in checks if c.state!="OPERATIONAL"]
        launch = not findings and not blocked and days_green>=14 and sessions>=5
        return dict(validator="T3", findings=findings, blocked=blocked,
            operational_acceptance="PASS" if launch else "PENDING",
            launch_ready=launch,
            note="Architecture PASS != operational acceptance; Zelator final review")
