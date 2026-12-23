"""Tests against the actual Rev5 envelope, registry, identity, boundary screen
and local in-process Exchange; fixed deterministic test seeds are NOT live keys."""
import copy
import hashlib
import json
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path

from mqconnect.envelope import validate_envelope,fingerprint_bytes
from mqconnect.exchange import Exchange
from mqconnect.identity import ed25519_public_key,ed25519_sign,ed25519_verify,b64e,public_key_fingerprint,sign_packet
from mqconnect.permissions import screen_packet
from mqconnect.registry import AgentRegistry
from mqconnect.relay import render_packet,parse_packet_markdown,parse_signature_block
from mqconnect.phase16_contract import (
    AUTH_DOMAIN,CoordinationError,canonical,digest,iso,make_plan,make_release
)
from mqconnect.phase16_relay import prepare_relay

NOW=datetime(2026,12,23,15,tzinfo=timezone.utc)
def key(label):
    return hashlib.sha256(("PHASE16-TEST-ONLY/"+label).encode()).digest()
def record(seed,identity=None):
    public=ed25519_public_key(seed)
    r=dict(status="ISSUED",algorithm="Ed25519",public_key=b64e(public),fingerprint=public_key_fingerprint(public))
    if identity:r["identity"]=identity
    return r

class RelayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.issued={s:record(key(s)) for s in ("founder","muse","moose")}
        cls.trusted={"founder":record(key("founder"),"josue-ayala-perez")}
        cls.plan=make_plan("a"*64,[dict(reference="b"*64,category="INVESTIGATE_ENTRY_TIMING",review_reference="c"*64)])
        body=dict(schema="mnq.phase16.authorization.v1",plan_id=cls.plan["plan_id"],
                  decision="AUTHORIZE_LOCAL_KNOWLEDGE_REVIEW_ONLY",issued_at=iso(NOW),
                  expires_at=iso(NOW+timedelta(minutes=30)),founder_key_fingerprint=cls.issued["founder"]["fingerprint"])
        cls.approval={**body,"signature":ed25519_sign(key("founder"),AUTH_DOMAIN+canonical(body)).hex()}
        cls.release=make_release(cls.plan,cls.approval,cls.issued,cls.trusted,ed25519_verify,NOW)
    def setUp(self):
        self.registry=AgentRegistry()
        for s in ("muse","moose"):
            self.registry.register_public_key(s,self.issued[s]["public_key"],evidence="TEST ONLY")
    def relay(self,**kw):
        opts=dict(author="Muse",addressee="Moose",registry=self.registry,now=NOW);opts.update(kw)
        return prepare_relay(self.release,self.issued,self.trusted,**opts)
    def test_actual_rev5_schema_and_boundary_screen(self):
        x=self.relay()
        self.assertTrue(validate_envelope(x["envelope"]).ok)
        self.assertFalse(screen_packet(x["envelope"],x["payload"]))
        self.assertEqual(fingerprint_bytes(x["payload"]),x["envelope"]["payload_sha256"])
        self.assertEqual(x["state"],"LOCAL_DRAFT_NOT_SENT_NOT_SIGNED")
        self.assertFalse(x["source_freshness_verified"])
    def test_payload_not_live_or_financial_data(self):
        x=self.relay();body=json.loads(x["payload"])
        self.assertFalse(body["current_source_chain_rechecked"])
        self.assertFalse(body["live_connection_verified"])
        self.assertFalse(body["tradePermission"])
        self.assertEqual(set(body["release"]["plan"]["items"][0]),{"reference","review_reference","category"})
    def test_receiving_agent_must_be_canonical_rev5_party(self):
        for who in ("A9","SCOUT","ANALYST","TEACHER","Muse"):
            with self.assertRaises(CoordinationError):self.relay(addressee=who)
    def test_reviewer_not_made_engineering_author(self):
        with self.assertRaises(CoordinationError):self.relay(author="Zelator")
    def test_expiration(self):
        with self.assertRaises(CoordinationError):self.relay(now=NOW+timedelta(hours=1))
    def test_registry_author_pin_mismatch(self):
        self.registry.register_public_key("muse",record(key("wrong"))["public_key"],evidence="TEST ONLY")
        with self.assertRaises(CoordinationError):self.relay()
    def test_forged_signature_refused(self):
        r=copy.deepcopy(self.release);r["authorization"]["signature"]="00"*64
        r["release_id"]=digest({k:v for k,v in r.items() if k!="release_id"})
        with self.assertRaises(CoordinationError):prepare_relay(r,self.issued,self.trusted,author="Muse",addressee="Moose",registry=self.registry,now=NOW)
    def test_deterministic_message_id_and_payload(self):
        a=self.relay();b=self.relay(now=NOW+timedelta(minutes=1));self.assertEqual(a["envelope"],b["envelope"]);self.assertEqual(a["payload"],b["payload"])
    def test_relay_markdown_and_local_authenticated_exchange(self):
        x=self.relay()
        signature=sign_packet(key("muse"),signer="Muse",agent_slug="muse",envelope=x["envelope"],payload_bytes=x["payload"])
        markdown=render_packet(x["envelope"],x["payload"],simulated=True,signature=signature)
        env,body=parse_packet_markdown(markdown)
        self.assertEqual(env,x["envelope"]);self.assertEqual(body,x["payload"])
        self.assertEqual(parse_signature_block(markdown),signature)
        with tempfile.TemporaryDirectory() as tmp:
            exchange=Exchange(Path(tmp),require_signatures=True)
            exchange.registry=self.registry
            result=exchange.receive(env,payload_bytes=body,signature=signature,now=NOW,
                                    simulated=True,project_scope=x["project_scope"])
            self.assertEqual(result["status"],"VALIDATED")
            self.assertTrue(result["simulated"])
            tampered=exchange.receive(env,payload_bytes=body,signature=signature,now=NOW,simulated=True)
            self.assertEqual(tampered["status"],"REJECTED")
    def test_unauthorized_extra_metadata_refused(self):
        r=copy.deepcopy(self.release);r["plan"]["items"][0]["raw_market_data"]=123
        with self.assertRaises(CoordinationError):prepare_relay(r,self.issued,self.trusted,author="Muse",addressee="Moose",registry=self.registry,now=NOW)

if __name__=="__main__":unittest.main()
