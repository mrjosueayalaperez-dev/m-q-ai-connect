"""T1 Ops Watch / T2 Ops Engineer. Read-only, simulated adapters, audit trail.
Safety invariants: PAPER ONLY, Strategy B frozen, 1 MNQ, $369/-$600,
trading_permission=False, live_order_authorization=False,
autonomous_production_modifications=False, purchases=False.
Never display unverified as operational: unknown/stale -> BLOCKED/OFFLINE.
Independent of A1-A9 trading intelligence and of AI Connect: if Connect
fails, T1 still probes and logs locally (audit file), escalation = founder.
"""
import hashlib, json, time
from dataclasses import dataclass, field, asdict

SAFETY = dict(paper_only=True, strategy_b_frozen=True, qty=1,
    max_risk_usd=369, daily_max_loss_usd=-600, trading_permission=False,
    live_order_authorization=False, autonomous_production_modifications=False,
    unauthorized_purchases=False)
ROLES = {
 "T1": dict(name="Ops Watch", es="Vigilancia de Operaciones", duties=["monitoring","health checks","incident detection","alerts"]),
 "T2": dict(name="Ops Engineer", es="Ingeniero de Operaciones", duties=["diagnostics","integration maintenance","repair proposals","recovery procedures"]),
 "T3": dict(name="Independent Technical Validator", es="Validador Técnico Independiente", duties=["independent testing","security verification","operational acceptance"]),
}
# Existing Connect/A-Team ids (verified Jan 1 2027: search_code T1 in
# m-q-ai-connect = 0 results; register uses A1-A9, Z1-Z3, G1-G3, K1, M1-M3, C1)
EXISTING_IDS = {f"A{i}" for i in range(1,10)} | {"Z1","Z2","Z3","G1","G2","G3","K1","M1","M2","M3","C1"}
assert not (set(ROLES) & EXISTING_IDS), "identifier conflict"

PROVIDERS = ["github","render","vercel","supabase","mongodb","temporal",
 "openai","ninjatrader_sim101","tradingview_paper","discord","university"]
# Honest baseline Jan 1 2027 (verified live reads that day)
BASELINE = {
 "github":("OPERATIONAL","PR gate in use; #184 merged by founder tap"),
 "render":("OPERATIONAL","backend PAPER flat paused; OOM history"),
 "vercel":("UNVERIFIED","frontend on Cloudflare Pages; Vercel role unconfirmed"),
 "supabase":("UNVERIFIED","production role unresolved; MongoDB is system of record"),
 "mongodb":("UNVERIFIED","no direct probe permission in this package"),
 "temporal":("BLOCKED","correlation 0/198, e2e 3/9, worker lag after #183"),
 "openai":("OPERATIONAL","Analyst CONNECTED gpt-6-luna, supporting-only"),
 "ninjatrader_sim101":("BLOCKED","bridge_online=false heartbeat_age=null"),
 "tradingview_paper":("BLOCKED","armed=false, no Pine alert ever received"),
 "discord":("OFFLINE","discord_configured=false"),
 "university":("OPERATIONAL","#34/#35 deployed; indexing unknown"),
}
STATES = {"OPERATIONAL","DEGRADED","BLOCKED","OFFLINE","UNVERIFIED"}

@dataclass
class Check:
    provider:str; state:str; detail:str; ts:float=field(default_factory=time.time)
    heartbeat_ts:float|None=None
    def __post_init__(self):
        assert self.state in STATES
        # stale heartbeat can never be OPERATIONAL
        if self.heartbeat_ts is not None and self.ts-self.heartbeat_ts>300 and self.state=="OPERATIONAL":
            self.state="BLOCKED"; self.detail+=" [stale heartbeat >300s]"

class AuditLog:
    """Append-only hash-chained audit trail (local, Connect-independent)."""
    def __init__(self): self.entries=[]; self._prev="GENESIS"
    def log(self, actor, event, detail):
        e=dict(ts=time.time(),actor=actor,event=event,detail=detail,prev=self._prev)
        e["hash"]=hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()
        self._prev=e["hash"]; self.entries.append(e); return e
    def verify(self):
        prev="GENESIS"
        for e in self.entries:
            if e["prev"]!=prev: return False
            h=hashlib.sha256(json.dumps({k:v for k,v in e.items() if k!="hash"},sort_keys=True).encode()).hexdigest()
            if h!=e["hash"]: return False
            prev=e["hash"]
        return True

class Adapter:
    """Read-only adapter. simulated=True where no permission; never writes,
    never orders, never uses credentials (none accepted by design)."""
    def __init__(self, provider, simulated=True, probe=None):
        assert provider in PROVIDERS
        self.provider=provider; self.simulated=simulated; self.probe=probe
    def check(self, scenario=None):
        if scenario:  # simulated failure injection (isolated tests only)
            return Check(self.provider, scenario[0], scenario[1])
        if self.probe: return self.probe()
        s,d=BASELINE[self.provider]
        return Check(self.provider,s,d+(" [simulated adapter]" if self.simulated else ""))

class OpsWatch:  # T1
    id="T1"
    def __init__(self, adapters=None, audit=None):
        self.adapters=adapters or [Adapter(p) for p in PROVIDERS]
        self.audit=audit or AuditLog(); self.incidents=[]
    def sweep(self, scenarios=None):
        scenarios=scenarios or {}
        checks=[a.check(scenarios.get(a.provider)) for a in self.adapters]
        for c in checks:
            self.audit.log("T1","check",f"{c.provider}={c.state}: {c.detail}")
            if c.state in ("BLOCKED","OFFLINE"):
                inc=dict(provider=c.provider,state=c.state,detail=c.detail,
                         severity="SEV2" if c.state=="BLOCKED" else "SEV3",
                         escalation="founder", ts=c.ts)
                self.incidents.append(inc); self.audit.log("T1","incident",json.dumps(inc))
        return checks

REPAIR_PLAYBOOK = {
 "ninjatrader_sim101":"Screenshot ShadowStage1/outbox addon_heartbeat; verify Sim101+Global Sim; host-agent link. No orders.",
 "tradingview_paper":"Founder pastes rotated secret Long 11/Short 14, save/add/alert NOT_ARMED proof. No arming.",
 "discord":"Founder regenerates webhook, pastes in Render env himself, non-trading test.",
 "temporal":"Verify worker commit/heartbeat post-#183; correlation wiring PR; disk/Mongo decision by founder.",
 "render":"Check health/OOM; verify flat/paused after any deploy; rollback runbook.",
 "mongodb":"Backup inventory + restore drill in isolated env; journal seq/dup check.",
}
class OpsEngineer:  # T2 — proposals only, never applies
    id="T2"
    def __init__(self, audit=None): self.audit=audit or AuditLog()
    def diagnose(self, checks):
        out=[]
        for c in checks:
            if c.state!="OPERATIONAL":
                p=dict(provider=c.provider,state=c.state,
                    proposal=REPAIR_PLAYBOOK.get(c.provider,"Investigate read-only; PR proposal only, founder merges."),
                    applies_automatically=False, requires_founder=True)
                out.append(p); self.audit.log("T2","repair_proposal",json.dumps(p))
        return out

def journal_integrity(seqs):
    seqs=list(seqs); dup=len(seqs)-len(set(seqs))
    missing=(max(seqs)-min(seqs)+1-len(set(seqs))) if seqs else 0
    return dict(count=len(seqs),duplicates=dup,missing=missing,ok=(dup==0 and missing==0))

def readiness(checks, days_green=0, sessions=0):
    green=all(c.state=="OPERATIONAL" for c in checks)
    return dict(all_operational=green, days_green=days_green, sessions=sessions,
        launch_ready=bool(green and days_green>=14 and sessions>=5),
        note="14 consecutive days incl >=5 sessions required; not launch-ready otherwise")
__all__=["SAFETY","ROLES","EXISTING_IDS","PROVIDERS","BASELINE","Check","AuditLog","Adapter","OpsWatch","OpsEngineer","journal_integrity","readiness"]
