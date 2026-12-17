"""Registry: the real 15-agent / 3-team roster and ladder discipline."""
import pytest

from mqconnect import AgentRegistry, RegistryError


def test_roster_is_the_real_one():
    reg = AgentRegistry()
    assert len(reg.agents) == 15
    assert set(reg.teams) == {"mq-a-team", "mnq-bot-team", "zenzap-experiment"}
    assert {a.slug for a in reg.team_agents("mq-a-team")} == {
        "muse", "moose", "zelator", "grok",
    }
    assert {a.slug for a in reg.team_agents("mnq-bot-team")} == {
        "mq-ai-copilot", "price-alert", "mnq-sentiment",
        "mnq-marketing", "mnq-engineering", "mnq-auth-fix",
    }
    assert {a.slug for a in reg.team_agents("zenzap-experiment")} == {
        "marco", "sofia", "mr-alvarez",
    }
    unteamed = {a.slug for a in reg.agents.values() if a.team is None}
    assert unteamed == {"viktor", "mnq-professor"}


def test_default_statuses_are_registered():
    reg = AgentRegistry()
    for slug, agent in reg.agents.items():
        if slug == "muse":
            # The one evidence-backed exception, documented in registry.py.
            assert agent.status == "LOCALLY TESTED"
            assert agent.status_evidence
        else:
            assert agent.status == "REGISTERED", slug
    # Nobody is connected, operational, or independently evaluated.
    assert not any(
        a.status in ("LIVE-CONNECTED", "OPERATIONALLY TESTED", "INDEPENDENTLY EVALUATED")
        for a in reg.agents.values()
    )


def test_ladder_discipline():
    reg = AgentRegistry()
    with pytest.raises(RegistryError):
        reg.set_status("moose", "LOCALLY TESTED", actor="muse", evidence="tests passed")
    with pytest.raises(RegistryError):
        reg.set_status("moose", "BUILT", actor="muse", evidence="")
    agent = reg.set_status("moose", "BUILT", actor="muse", evidence="implementation exists in repo")
    assert agent.status == "BUILT"
    # Independent evaluation can never be self-recorded.
    reg.set_status("moose", "LOCALLY TESTED", actor="muse", evidence="suite green")
    reg.set_status("moose", "LIVE-CONNECTED", actor="founder", evidence="placeholder step")
    reg.set_status("moose", "OPERATIONALLY TESTED", actor="founder", evidence="placeholder step")
    with pytest.raises(RegistryError):
        reg.set_status("moose", "INDEPENDENTLY EVALUATED", actor="moose", evidence="I checked myself")
    agent = reg.set_status("moose", "INDEPENDENTLY EVALUATED", actor="zelator", evidence="reviewer reproduced")
    assert agent.status == "INDEPENDENTLY EVALUATED"
