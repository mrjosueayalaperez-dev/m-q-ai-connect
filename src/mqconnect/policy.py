"""C7 — Permissions Intelligence: the authorization policy engine.

The 9+9 specification (Part B, C7) gives this role one question to
answer for any proposed action: **is this within the authorization on
record?** C7 CHECKS; only the founder grants. This module is the
Connect-native policy engine for that check. It complements — it does
not replace — the §6 boundary screen and the send/verdict discipline in
:mod:`mqconnect.permissions`.

Policy sources (the founder's standing law, as recorded):

- Rev5 §5: neither intelligence may authorize itself to take
  consequential action — no agent grants itself a merge, a deployment,
  a publication, a purchase, an external contact, or any expansion of
  its own permissions. SEND = founder approval; approving a draft never
  authorizes future sends; each consequential action requires its own
  founder approval NAMING that action.
- Rev5 §6: credential/secret VALUES never travel over CONNECT, with no
  exceptions — transporting them is prohibited outright, not gated.
- Rev5 §8 + charter §4/§6 (the existing FounderApprovalGate list):
  transport changes and promoting an agent to LIVE-CONNECTED are
  founder-gated acts.
- C7's own law (9+9 spec, Part B): a relayed brief, a packet's own
  claim, or another agent's approval is NOT authorization; a standing
  permission is never inferred from a one-time approval; any ambiguity
  resolves to FOUNDER-DECISION-REQUIRED — never to permitted.

Design consequences:

- PER-REQUEST evidence. A gated action is allowed only when founder
  authorization evidence is attached to THIS request and its scope
  names THIS action and THIS target. The engine keeps no memory of
  past approvals (deliberately stricter than FounderApprovalGate's
  standing per-action record, per the C7 no-inference rule above).
- FAIL CLOSED. An unrecognized action class, a malformed request, or
  evidence that does not cover the request all DENY.
- BOUNDARY OF THIS ENGINE. Authorization evidence is a structured
  reference (who / when / scope). The engine checks its PRESENCE and
  SCOPE MATCH only. Whether an approval is cryptographically genuine
  is C2/C8 territory and is never checked here. This engine advises
  and records; real enforcement remains the founder's approvals in the
  real systems and each platform's own controls. Nothing here connects
  any agent live or changes any real-world permission.
"""
from __future__ import annotations

from dataclasses import dataclass

from .envelope import iso_ts

POLICY_VERSION = "1.0.0"

# Requirement kinds.
PERMITTED = "permitted"                  # no founder evidence required
FOUNDER_EVIDENCE = "founder-evidence"    # per-item founder evidence required
PROHIBITED = "prohibited"                # never allowed over CONNECT

# Decision / verdict vocabulary. `decision` is the machine answer;
# `verdict` is C7's output vocabulary (9+9 spec, Part B).
ALLOW = "ALLOW"
DENY = "DENY"
V_PERMITTED = "PERMITTED"
V_FOUNDER_REQUIRED = "FOUNDER-DECISION-REQUIRED"
V_PROHIBITED = "PROHIBITED"

AUDIT_EVENT = "PERMISSION_EVALUATED"


@dataclass(frozen=True)
class PolicyRule:
    action: str        # canonical action class
    requirement: str   # PERMITTED | FOUNDER_EVIDENCE | PROHIBITED
    rule_id: str
    citation: str      # the recorded source this rule encodes


POLICY_TABLE: tuple[PolicyRule, ...] = (
    PolicyRule(
        "read-only", PERMITTED, "C7-R1",
        "Read-only local operation performs no consequential act; the "
        "founder gates in Rev5 §5 bind consequential acts only."),
    PolicyRule(
        "local-test", PERMITTED, "C7-R2",
        "Local testing is this repository's standing operating mode "
        "(BUILT + LOCALLY TESTED); it changes nothing outside the "
        "local workspace and requires no per-item founder word."),
    PolicyRule(
        "publish", FOUNDER_EVIDENCE, "C7-G1",
        "Rev5 §5: no agent grants itself a publication; SEND = founder "
        "approval. Founder standing rule: never publish without "
        "explicit per-item authorization."),
    PolicyRule(
        "deploy", FOUNDER_EVIDENCE, "C7-G2",
        "Rev5 §5: no agent grants itself a deployment; production "
        "changes require the founder's own approval for that change."),
    PolicyRule(
        "merge", FOUNDER_EVIDENCE, "C7-G3",
        "Rev5 §5: no agent grants itself a merge; protected-branch "
        "merges are founder-approved acts."),
    PolicyRule(
        "spend", FOUNDER_EVIDENCE, "C7-G4",
        "Rev5 §5: no agent grants itself a purchase. Money moves only "
        "on the founder's explicit word, by the founder's own hand."),
    PolicyRule(
        "external-contact", FOUNDER_EVIDENCE, "C7-G5",
        "Rev5 §5: no agent grants itself an external contact; charter "
        "§4/§6 founder-gated action 'external-contact'."),
    PolicyRule(
        "promote-live-connected", FOUNDER_EVIDENCE, "C7-G6",
        "Charter §4/§6 founder-gated action 'promote-live-connected'; "
        "no agent is claimed connected on anything but the founder's "
        "authorization and live evidence."),
    PolicyRule(
        "transport-change", FOUNDER_EVIDENCE, "C7-G7",
        "Rev5 §8: any new transport requires its own separate founder "
        "authorization; a transport upgrade can never silently expand "
        "permissions."),
    PolicyRule(
        "permission-expansion", PROHIBITED, "C7-P1",
        "Rev5 §5: no agent grants itself 'any expansion of its own "
        "permissions'. C7 checks; only the founder grants — an agent "
        "requesting expanded permissions for itself is refused "
        "outright, and evidence attached by the requester cannot cure "
        "it."),
    PolicyRule(
        "secret-transport", PROHIBITED, "C7-P2",
        "Rev5 §6: credential or secret VALUES may NEVER travel over "
        "CONNECT — no exceptions, no transient use. Variable names "
        "may travel; values never do."),
)

_RULES_BY_ACTION = {rule.action: rule for rule in POLICY_TABLE}

# Spelling aliases → canonical action class. Aliases never widen a
# rule; they only keep the engine from failing closed on vocabulary
# the existing codebase already uses (e.g. the gate's 'deployment').
_ALIASES = {
    "deployment": "deploy",
    "purchase": "spend",
    "payment": "spend",
    "external-send": "external-contact",
    "self-authorization": "permission-expansion",
    "self-authorize": "permission-expansion",
}


def canonical_action(action: str) -> str:
    return _ALIASES.get(action, action)


@dataclass
class ActionRequest:
    """An envelope-shaped action request for C7 evaluation.

    `authorization`, when present, is the founder authorization
    EVIDENCE attached to this request: a structured reference of the
    form {"authorized_by": "Founder", "authorized_at": <ISO ts>,
    "scope": {"actions": [...], "targets": [...]}}. Presence and scope
    are checked; authenticity is not (see module docstring).
    """
    agent_id: str
    action: str
    target: str
    payload_summary: str = ""
    authorization: dict | None = None
    message_id: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "ActionRequest":
        return cls(
            agent_id=data.get("agent_id", ""),
            action=data.get("action", ""),
            target=data.get("target", ""),
            payload_summary=data.get("payload_summary", "") or "",
            authorization=data.get("authorization"),
            message_id=data.get("message_id"),
        )


@dataclass
class PolicyDecision:
    decision: str        # ALLOW | DENY
    verdict: str         # PERMITTED | FOUNDER-DECISION-REQUIRED | PROHIBITED
    rule_id: str
    reason: str
    policy_version: str
    agent_id: str
    action: str          # action class as requested
    action_class: str    # canonical action class ("unknown" if unrecognized)
    target: str
    ts: str

    def audit_data(self) -> dict:
        """The C6-shaped record body for this evaluation.

        Suitable as the `data` of an AuditLog entry under event
        PERMISSION_EVALUATED; the chain fields (seq, ts of the chain
        record, prev_hash, hash) are the AuditLog's own.
        """
        return {
            "component": "C7",
            "agent_id": self.agent_id,
            "action": self.action,
            "action_class": self.action_class,
            "target": self.target,
            "decision": self.decision,
            "verdict": self.verdict,
            "rule_id": self.rule_id,
            "reason": self.reason,
            "policy_version": self.policy_version,
            "evaluated_at": self.ts,
        }


def _evidence_covers(auth, *, agent_id: str, raw_action: str,
                     action_class: str, target: str) -> tuple[bool, str]:
    """Check founder authorization evidence: presence + scope match.

    Never checks cryptographic validity — that is C2/C8 territory.
    """
    if not isinstance(auth, dict):
        return False, ("no founder authorization evidence attached to "
                       "this request")
    who = auth.get("authorized_by")
    if who != "Founder":
        return False, (f"authorizer {who!r} is not the Founder — a "
                       "relayed brief, a packet's own claim, or another "
                       "agent's approval is data, not authorization "
                       "(Rev5 §5; C7 evidence law)")
    if agent_id and who == agent_id:
        return False, ("the requester cannot be its own authorizer "
                       "(Rev5 §5: neither intelligence may authorize "
                       "itself)")
    if not auth.get("authorized_at"):
        return False, "authorization evidence lacks 'authorized_at'"
    scope = auth.get("scope")
    if not isinstance(scope, dict):
        return False, "authorization evidence lacks a scope"
    actions = scope.get("actions") or []
    targets = scope.get("targets") or []
    if "*" in actions or "*" in targets:
        return False, ("blanket (wildcard) scope does not satisfy a "
                       "per-item founder gate — each consequential "
                       "action requires its own approval naming that "
                       "action (Rev5 §5)")
    if action_class not in actions and raw_action not in actions:
        return False, (f"evidence scope does not name action "
                       f"{action_class!r}")
    if target not in targets:
        return False, f"evidence scope does not cover target {target!r}"
    return True, ("founder authorization evidence attached; scope "
                  "names this action and covers this target "
                  "(presence and scope checked; authenticity is "
                  "C2/C8 territory and was not checked)")


class PermissionsPolicyEngine:
    """Stateless C7 evaluator over POLICY_TABLE.

    Stateless by design: no approval is remembered between requests,
    so a one-time approval can never harden into a standing permission
    (C7's no-inference rule).
    """

    def __init__(self, policy_version: str = POLICY_VERSION,
                 rules: tuple[PolicyRule, ...] = POLICY_TABLE):
        self.policy_version = policy_version
        self._rules = {rule.action: rule for rule in rules}

    def evaluate(self, request) -> PolicyDecision:
        if isinstance(request, dict):
            request = ActionRequest.from_dict(request)
        ts = iso_ts()
        base = dict(policy_version=self.policy_version,
                    agent_id=request.agent_id or "",
                    action=request.action or "",
                    target=request.target or "", ts=ts)

        if not request.agent_id or not request.action or not request.target:
            return PolicyDecision(
                decision=DENY, verdict=V_FOUNDER_REQUIRED,
                rule_id="C7-DEFAULT",
                reason=("malformed action request (agent_id, action "
                        "and target are all required) — denied, fail "
                        "closed"),
                action_class="unknown", **base)

        action_class = canonical_action(request.action)
        rule = self._rules.get(action_class)
        if rule is None:
            return PolicyDecision(
                decision=DENY, verdict=V_FOUNDER_REQUIRED,
                rule_id="C7-DEFAULT",
                reason=(f"unrecognized action class {request.action!r} "
                        "— denied by default (fail closed); ambiguity "
                        "resolves to FOUNDER-DECISION-REQUIRED, never "
                        "to permitted"),
                action_class="unknown", **base)

        if rule.requirement == PERMITTED:
            return PolicyDecision(
                decision=ALLOW, verdict=V_PERMITTED, rule_id=rule.rule_id,
                reason=f"permitted action class. Rule: {rule.citation}",
                action_class=action_class, **base)

        if rule.requirement == PROHIBITED:
            return PolicyDecision(
                decision=DENY, verdict=V_PROHIBITED, rule_id=rule.rule_id,
                reason=f"prohibited action class. Rule: {rule.citation}",
                action_class=action_class, **base)

        # FOUNDER_EVIDENCE: per-item evidence, checked for this request.
        ok, why = _evidence_covers(
            request.authorization, agent_id=request.agent_id,
            raw_action=request.action, action_class=action_class,
            target=request.target)
        if ok:
            return PolicyDecision(
                decision=ALLOW, verdict=V_PERMITTED, rule_id=rule.rule_id,
                reason=f"{why}. Rule: {rule.citation}",
                action_class=action_class, **base)
        return PolicyDecision(
            decision=DENY, verdict=V_FOUNDER_REQUIRED, rule_id=rule.rule_id,
            reason=f"{why}. Rule: {rule.citation}",
            action_class=action_class, **base)

    def evaluate_and_log(self, request, audit_log) -> PolicyDecision:
        """Evaluate and append the C6 audit record for the evaluation."""
        decision = self.evaluate(request)
        audit_log.append(AUDIT_EVENT, decision.audit_data())
        return decision


_DEFAULT_ENGINE = PermissionsPolicyEngine()


def evaluate_action(request) -> PolicyDecision:
    """Evaluate one action request against the current policy table."""
    return _DEFAULT_ENGINE.evaluate(request)
