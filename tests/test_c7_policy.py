"""C7 Permissions policy engine (9+9 spec Part B, C7; Rev5 §5/§6/§8).

The engine checks authorization on record; only the founder grants.
Gated actions need per-request founder evidence whose scope names the
action and covers the target; everything unrecognized denies.
"""
from mqconnect import (
    POLICY_VERSION,
    ActionRequest,
    AuditLog,
    PermissionsPolicyEngine,
    evaluate_action,
    read_records,
    verify_chain,
)
from mqconnect.policy import AUDIT_EVENT, POLICY_TABLE

ENGINE = PermissionsPolicyEngine()


def founder_evidence(actions, targets):
    return {
        "authorized_by": "Founder",
        "authorized_at": "2026-12-08T09:15:00-05:00",
        "scope": {"actions": list(actions), "targets": list(targets)},
    }


def req(**over):
    base = dict(
        agent_id="Muse",
        action="read-only",
        target="connect-registry",
        payload_summary="Read the agent registry state.",
    )
    base.update(over)
    return base


def test_read_only_action_allowed():
    d = ENGINE.evaluate(req())
    assert d.decision == "ALLOW"
    assert d.verdict == "PERMITTED"
    assert d.rule_id == "C7-R1"


def test_local_test_action_allowed():
    d = ENGINE.evaluate(req(action="local-test", target="mq-ai-connect-suite"))
    assert d.decision == "ALLOW"
    assert d.verdict == "PERMITTED"


def test_publish_without_evidence_denied():
    d = ENGINE.evaluate(req(action="publish", target="mnq-university-page"))
    assert d.decision == "DENY"
    assert d.verdict == "FOUNDER-DECISION-REQUIRED"
    assert "no founder authorization evidence" in d.reason


def test_publish_with_out_of_scope_evidence_denied():
    ev = founder_evidence(["publish"], ["some-other-page"])
    d = ENGINE.evaluate(req(action="publish", target="mnq-university-page",
                            authorization=ev))
    assert d.decision == "DENY"
    assert "does not cover target" in d.reason


def test_publish_with_wrong_action_scope_denied():
    ev = founder_evidence(["deploy"], ["mnq-university-page"])
    d = ENGINE.evaluate(req(action="publish", target="mnq-university-page",
                            authorization=ev))
    assert d.decision == "DENY"
    assert "does not name action" in d.reason


def test_unknown_action_class_denied():
    d = ENGINE.evaluate(req(action="teleport", target="anywhere"))
    assert d.decision == "DENY"
    assert d.verdict == "FOUNDER-DECISION-REQUIRED"
    assert d.rule_id == "C7-DEFAULT"
    assert d.action_class == "unknown"


def test_deploy_with_matching_founder_evidence_allowed():
    ev = founder_evidence(["deploy"], ["mnq-dashboard-backend"])
    d = ENGINE.evaluate(req(action="deploy", target="mnq-dashboard-backend",
                            authorization=ev))
    assert d.decision == "ALLOW"
    assert d.verdict == "PERMITTED"
    assert d.rule_id == "C7-G2"


def test_deployment_alias_uses_deploy_rule():
    ev = founder_evidence(["deploy"], ["mnq-dashboard-backend"])
    d = ENGINE.evaluate(req(action="deployment",
                            target="mnq-dashboard-backend",
                            authorization=ev))
    assert d.decision == "ALLOW"
    assert d.action_class == "deploy"


def test_non_founder_evidence_is_not_authorization():
    ev = founder_evidence(["publish"], ["mnq-university-page"])
    ev["authorized_by"] = "Zelator"
    d = ENGINE.evaluate(req(action="publish", target="mnq-university-page",
                            authorization=ev))
    assert d.decision == "DENY"
    assert "is not the Founder" in d.reason


def test_wildcard_scope_does_not_satisfy_a_gate():
    ev = founder_evidence(["*"], ["*"])
    d = ENGINE.evaluate(req(action="merge", target="dashboard-main",
                            authorization=ev))
    assert d.decision == "DENY"
    assert "wildcard" in d.reason


def test_prohibited_classes_deny_even_with_evidence():
    ev = founder_evidence(["secret-transport", "permission-expansion"],
                          ["connect-relay"])
    for action in ("secret-transport", "permission-expansion"):
        d = ENGINE.evaluate(req(action=action, target="connect-relay",
                                authorization=ev))
        assert d.decision == "DENY"
        assert d.verdict == "PROHIBITED"


def test_malformed_request_denied():
    d = ENGINE.evaluate({"agent_id": "Muse", "action": "publish"})
    assert d.decision == "DENY"
    assert d.rule_id == "C7-DEFAULT"


def test_engine_is_stateless_no_standing_permission():
    ev = founder_evidence(["deploy"], ["mnq-dashboard-backend"])
    first = ENGINE.evaluate(req(action="deploy",
                                target="mnq-dashboard-backend",
                                authorization=ev))
    assert first.decision == "ALLOW"
    # The identical request WITHOUT evidence attached denies: the
    # earlier approval is never inferred into a standing permission.
    second = ENGINE.evaluate(req(action="deploy",
                                 target="mnq-dashboard-backend"))
    assert second.decision == "DENY"


def test_policy_version_stamped_on_every_decision():
    cases = [
        req(),
        req(action="local-test", target="suite"),
        req(action="publish", target="page"),
        req(action="deploy", target="backend",
            authorization=founder_evidence(["deploy"], ["backend"])),
        req(action="teleport", target="anywhere"),
        req(action="secret-transport", target="relay"),
    ]
    for case in cases:
        d = ENGINE.evaluate(case)
        assert d.policy_version == POLICY_VERSION
        assert d.audit_data()["policy_version"] == POLICY_VERSION


def test_audit_record_shape_and_chain(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    ENGINE.evaluate_and_log(req(), log)
    ENGINE.evaluate_and_log(req(action="publish", target="page"), log)
    records = read_records(log.path)
    assert [r["event"] for r in records] == [AUDIT_EVENT, AUDIT_EVENT]
    data = records[0]["data"]
    for key in ("component", "agent_id", "action", "action_class",
                "target", "decision", "verdict", "rule_id", "reason",
                "policy_version", "evaluated_at"):
        assert key in data, f"audit record missing {key}"
    assert data["component"] == "C7"
    assert records[1]["data"]["decision"] == "DENY"
    ok, bad_seq, detail = verify_chain(log.path)
    assert ok, detail
    assert bad_seq is None


def test_action_request_dataclass_round_trip():
    r = ActionRequest.from_dict(req(action="merge", target="dashboard-main"))
    d = evaluate_action(r)
    assert d.decision == "DENY"  # gated, no evidence attached
    assert d.action_class == "merge"


def test_policy_table_covers_the_founder_gates():
    actions = {rule.action for rule in POLICY_TABLE}
    for gated in ("publish", "deploy", "merge", "spend",
                  "external-contact", "promote-live-connected",
                  "transport-change"):
        assert gated in actions
    for open_class in ("read-only", "local-test"):
        assert open_class in actions
