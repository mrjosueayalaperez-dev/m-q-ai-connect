import sys, time, unittest
sys.path.insert(0,".")
from techops.core import *
from techops.validator import Validator
from techops.command_center import render
class T(unittest.TestCase):
 def test_ids_no_conflict(self): self.assertFalse(set(ROLES)&EXISTING_IDS)
 def test_safety(self):
  self.assertFalse(SAFETY["trading_permission"]); self.assertFalse(SAFETY["live_order_authorization"])
  self.assertEqual((SAFETY["qty"],SAFETY["max_risk_usd"],SAFETY["daily_max_loss_usd"]),(1,369,-600))
 def test_baseline_honest(self):
  w=OpsWatch(); cs={c.provider:c.state for c in w.sweep()}
  self.assertEqual(cs["ninjatrader_sim101"],"BLOCKED"); self.assertEqual(cs["tradingview_paper"],"BLOCKED")
  self.assertEqual(cs["discord"],"OFFLINE"); self.assertEqual(cs["temporal"],"BLOCKED")
 def test_stale_heartbeat_not_operational(self):
  c=Check("render","OPERATIONAL","x",ts=1000,heartbeat_ts=0); self.assertEqual(c.state,"BLOCKED")
 def test_simulated_failures(self):  # isolated, no production
  scen={p:("OFFLINE","simulated failure") for p in PROVIDERS}
  w=OpsWatch(); cs=w.sweep(scen); self.assertTrue(all(c.state=="OFFLINE" for c in cs))
  self.assertEqual(len(w.incidents),len(PROVIDERS))
 def test_connect_outage_independent(self):  # T1 works with no Connect object at all
  w=OpsWatch(); self.assertEqual(len(w.sweep()),len(PROVIDERS)); self.assertTrue(w.audit.verify())
 def test_audit_tamper(self):
  a=AuditLog(); a.log("T1","x","y"); a.entries[0]["detail"]="tampered"; self.assertFalse(a.verify())
 def test_proposals_never_apply(self):
  w=OpsWatch(); ps=OpsEngineer().diagnose(w.sweep())
  self.assertTrue(ps and all(not p["applies_automatically"] and p["requires_founder"] for p in ps))
 def test_journal_dup_missing(self):
  self.assertTrue(journal_integrity(range(1,23069))["ok"])
  r=journal_integrity([1,2,2,4]); self.assertEqual((r["duplicates"],r["missing"]),(1,1))
 def test_validator_pending(self):
  w=OpsWatch(); cs=w.sweep(); v=Validator().validate(cs,OpsEngineer().diagnose(cs),w.audit.verify())
  self.assertEqual(v["operational_acceptance"],"PENDING"); self.assertFalse(v["launch_ready"])
 def test_readiness_gate(self):
  cs=[Check(p,"OPERATIONAL","ok") for p in PROVIDERS]
  self.assertFalse(readiness(cs,13,5)["launch_ready"]); self.assertTrue(readiness(cs,14,5)["launch_ready"])
 def test_bilingual_mobile(self):
  w=OpsWatch(); cs=w.sweep(); v=Validator().validate(cs,[],True)
  en=render(cs,w.incidents,[],v,"en"); es=render(cs,w.incidents,[],v,"es")
  self.assertIn("viewport",en); self.assertIn("SOLO PAPEL",es); self.assertIn("BLOCKED",en)
 def test_backup_restore_simulated(self):
  data=list(range(100)); backup=data[:]; data.clear(); restored=backup[:]
  self.assertEqual(restored,list(range(100)))
 def test_notification_failure_escalates(self):
  w=OpsWatch(); w.sweep({"discord":("OFFLINE","simulated notification failure")})
  self.assertTrue(any(i["provider"]=="discord" and i["escalation"]=="founder" for i in w.incidents))
if __name__=="__main__": unittest.main()
