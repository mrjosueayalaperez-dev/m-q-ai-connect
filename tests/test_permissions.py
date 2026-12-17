"""Boundary screen (§6), send/verdict authorization, founder gate."""
from mqconnect import FounderApprovalGate, can_send, can_verdict, screen_text
from mqconnect.registry import AgentRegistry


def test_screen_detects_secret_shapes():
    cases = [
        "mongodb+srv://user:passw0rd@cluster.example.net/db",
        "postgres://user:passw0rd@db.example.net/app",
        "-----BEGIN PRIVATE KEY-----",
        "AKIAIOSFODNN7EXAMPLE",
        "token: sk-abcdefghijklmnopqrstuvwxyz0123456789",
        "ghp_" + "a" * 36,
        "password: hunter2",
        "MONGO_URL=mongodb://internal-value",
        "card 4242 4242 4242 4242",
    ]
    for text in cases:
        hits = screen_text(text)
        assert hits, f"no hit for {text[:24]!r}"
        # A finding must never echo the full secret back.
        for hit in hits:
            assert "passw0rd" not in hit.excerpt_masked
            assert "hunter2" not in hit.excerpt_masked


def test_screen_clean_engineering_text():
    clean = (
        "Test run: 47 collected, 47 passed. Payload SHA-256 "
        "97d3adc120338a1404749646135a0c1c9b83d8c74707771c84ffa8e9efc3abd4 "
        "matches the record. Variable names mentioned: MONGO_URL, DB_NAME "
        "(names only — no values)."
    )
    assert screen_text(clean) == []


def test_can_send_scope_rules():
    reg = AgentRegistry()
    Muse, zelator = reg.by_slug("muse"), reg.by_slug("zelator")
    marco, price = reg.by_slug("marco"), reg.by_slug("price-alert")
    assert can_send(Muse, zelator, "M&Q AI CONNECT").allowed
    # Cross-project: a Zenzap experiment agent holds no MNQ scope.
    assert not can_send(marco, price, "MNQ Scalp Stacks").allowed
    # And the MNQ bot holds no Zenzap scope.
    assert not can_send(price, marco, "Bot Team Experiment").allowed


def test_can_verdict_rules():
    reg = AgentRegistry()
    Muse, zelator, moose = reg.by_slug("muse"), reg.by_slug("zelator"), reg.by_slug("moose")
    assert can_verdict(zelator, Muse).allowed          # independent reviewer
    assert not can_verdict(zelator, zelator).allowed    # never its own work
    assert not can_verdict(moose, Muse).allowed       # no reviewer capability
    assert not can_verdict(Muse, zelator).allowed     # Muse is not the reviewer


def test_founder_gate():
    gate = FounderApprovalGate()
    assert not gate.check("deployment").allowed
    gate.record("deployment", founder_words="Deploy it.", date="2026-12-02")
    assert gate.check("deployment").allowed
    # A different gated action is still ungated.
    assert not gate.check("merge").allowed
