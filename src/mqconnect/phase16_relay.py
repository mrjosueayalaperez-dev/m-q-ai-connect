"""Prepare a *local, unsigned* Rev5 engineering packet draft.

Connect never reads MNQ memory/journal or student data. The founder-approved
release is metadata only; the receiving Connect process cannot recheck the
current MNQ chain or prove live connection. Never calls Exchange.send,
registry mutation, transport, KeyStore, or learning/publishing paths.
"""
from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from .envelope import build_envelope, validate_envelope
from .identity import ed25519_verify
from .permissions import screen_packet, can_send
from .registry import AgentRegistry
from .identity import b64e, public_key_fingerprint
from .phase16_contract import (
    CoordinationError, require, canonical, validate_release, stamp, now_utc, LIMITS, public_key,
)
PROJECT_SCOPE="M&Q AI CONNECT"
AUTHORS=("Muse","Moose")
ADDRESSEES=("Muse","Moose","Zelator","Founder")

def prepare_relay(release,issued,trusted,*,author,addressee,registry=None,now=None):
    now=now or now_utc()
    require(author in AUTHORS and addressee in ADDRESSEES and author!=addressee,
            "only distinct canonical Rev5 parties may prepare this engineering draft")
    validate_release(release,issued,trusted,ed25519_verify,now)
    registry=registry or AgentRegistry()
    sender=registry.by_envelope_name(author)
    receiver=None if addressee=="Founder" else registry.by_envelope_name(addressee)
    require(sender is not None and (receiver is not None or addressee=="Founder"),
            "unregistered Rev5 envelope party")
    require(can_send(sender,receiver,PROJECT_SCOPE).allowed,"Rev5 shared project scope denied")
    require(sender.key_status=="ISSUED","Rev5 author has no issued key")
    sender_key=public_key(issued.get(author.lower()))
    require(sender.public_key==b64e(sender_key) and sender.public_key_fingerprint==public_key_fingerprint(sender_key),
            "Rev5 registry author pin disagrees with supplied issued records")
    # No new key or live registration; author must already be pinned by Connect.
    # The signature covers the exact body prepared here, not arbitrary extra fields.
    payload=canonical(dict(schema="mnq.phase16.connect-review-draft.v1",
                           release=release,current_source_chain_rechecked=False,
                           external_delivery_verified=False,live_connection_verified=False,
                           **LIMITS))+b"\n"
    issued_at=stamp(release["authorization"]["issued_at"])
    message_id=f"{author.upper()}-{issued_at:%Y-%m-%d}-{uuid.uuid5(uuid.NAMESPACE_URL,'mnq.phase16/'+release['release_id']+'/'+author+'/'+addressee)}"
    envelope=build_envelope(author=author,addressee=addressee,task_type="EVIDENCE",
        subject="Phase XVI review-only engineering metadata v1",
        payload_ref=f"phase16-{release['release_id']}.json",
        payload_bytes=payload,decision_asked="NONE",
        evidence_class="founder-approved",status="BUILT",
        review_by=release["authorization"]["expires_at"],
        alternate_route="Recheck the source in the Command Center and request a fresh founder-approved release.",
        claim_scope="packet",timestamp=issued_at.isoformat(timespec="seconds"),message_id=message_id)
    require(validate_envelope(envelope).ok,"Rev5 envelope invalid")
    require(not screen_packet(envelope,payload),"Rev5 section 6 boundary screen refused packet")
    return dict(envelope=envelope,payload=payload,project_scope=PROJECT_SCOPE,
                state="LOCAL_DRAFT_NOT_SENT_NOT_SIGNED",source_freshness_verified=False,
                external_delivery_verified=False,live_connection_verified=False,**LIMITS)

def load_json(path):
    raw=Path(path).read_bytes()
    require(len(raw)<=2_000_000,"oversized input")
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,"duplicate JSON field");out[k]=v
        return out
    def invalid(_):raise CoordinationError("nonfinite JSON value")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--release",required=True);p.add_argument("--author",choices=AUTHORS,required=True)
    p.add_argument("--addressee",choices=ADDRESSEES,required=True);p.add_argument("--out-dir",required=True)
    args=p.parse_args(argv)
    try:
        here=Path(__file__).resolve().parent
        issued,trusted=load_json(here/"issued_keys.json"),load_json(here/"trusted_keys.json")
        result=prepare_relay(load_json(args.release),issued,trusted,author=args.author,addressee=args.addressee)
        out=Path(args.out_dir)
        require(not out.exists(),"choose a new draft directory")
        out.mkdir(parents=False)
        (out/"envelope.json").write_bytes(canonical(result["envelope"])+b"\n")
        (out/"payload.json").write_bytes(result["payload"])
        (out/"status.json").write_bytes(canonical({k:v for k,v in result.items() if k not in ("envelope","payload")})+b"\n")
        print(result["state"])
        return 0
    except (CoordinationError,ValueError,OSError,TypeError) as exc:
        p.exit(2,"Phase XVI relay refused: "+str(exc)+"\n")

if __name__=="__main__":raise SystemExit(main())
