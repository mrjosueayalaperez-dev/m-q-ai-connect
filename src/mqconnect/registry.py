"""Agent registry and identity for M&Q AI CONNECT.

The roster is the real one: the 15 agents across 3 teams registered in
the M&Q AI Command Dashboard on Nov 18, 2026 (source of record:
``~/workspace/pa-deploy/populate_command_registry.py``, rehearsed
locally and verified live; every agent was registered there as
"Configured — not connected"). Registration here carries exactly that
meaning and no more (spec §1: REGISTERED ≠ CONNECTED ≠ OPERATIONAL ≠
AUTONOMOUS).

Status discipline (charter §5): every agent carries exactly one rung of
the ladder — REGISTERED / BUILT / LOCALLY TESTED / LIVE-CONNECTED /
OPERATIONALLY TESTED / INDEPENDENTLY EVALUATED. No agent grades itself:
the INDEPENDENTLY EVALUATED rung cannot be recorded by the agent it
describes, and no rung may be skipped.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .identity import b64d, public_key_fingerprint

# Public keys that have actually been issued, recorded next to this
# module (public data — safe to commit; private keys never enter the
# repo). An agent absent from this file, or listed with status
# UNISSUED, has no verifiable identity yet: authorship of its packets
# cannot be authenticated, and the registry says so plainly.
_ISSUED_KEYS_PATH = Path(__file__).with_name("issued_keys.json")

# Ladder persistence (built Dec 12, 2026): rung + evidence records are
# durable in ladder_state.json beside this module, applied at
# construction over the hardcoded defaults. Absent file = defaults
# only (Muse LOCALLY TESTED with recorded evidence; everyone else
# REGISTERED). Writing is explicit via save_ladder_state(); the file
# is committed as the record, like issued_keys.json.
_LADDER_STATE_PATH = Path(__file__).with_name("ladder_state.json")


def _load_ladder_state() -> dict:
    if not _LADDER_STATE_PATH.exists():
        return {}
    return json.loads(_LADDER_STATE_PATH.read_text(encoding="utf-8"))


def _load_issued_keys() -> dict:
    if not _ISSUED_KEYS_PATH.exists():
        return {}
    return json.loads(_ISSUED_KEYS_PATH.read_text(encoding="utf-8"))

LADDER = (
    "REGISTERED",
    "BUILT",
    "LOCALLY TESTED",
    "LIVE-CONNECTED",
    "OPERATIONALLY TESTED",
    "INDEPENDENTLY EVALUATED",
)

TEAMS = [
    {
        "slug": "mq-a-team",
        "name": "M&Q A-Team",
        "description": "The founder's core agent team.",
        "project_scope": "M&Q AI CONNECT",
    },
    {
        "slug": "mnq-bot-team",
        "name": "MNQ Bot Team",
        "description": "Scoped bots for MNQ Scalp Stacks.",
        "project_scope": "MNQ Scalp Stacks",
    },
    {
        "slug": "zenzap-experiment",
        "name": "Zenzap Experiment",
        "description": "Supervised internal bot-team experiment (sample data only).",
        "project_scope": "Bot Team Experiment",
    },
]

_TEAM_SCOPE = {t["slug"]: t["project_scope"] for t in TEAMS}

# slug, display name, envelope author name (only Muse/Zelator/Moose may
# author Rev5 envelopes — schema enum), role, description, owner project,
# team slug, assignment, capabilities, notes.
_AGENT_ROWS = [
    ("muse", "Muse", "Muse", "Chief of Staff",
     "Coordination, delivery, monitoring and verification across the M&Q ecosystem.",
     "M&Q AI CONNECT", "mq-a-team", "Chief of Staff", ["coordination"], ""),
    ("moose", "Moose", "Moose", "Lead Developer",
     "Lead development: M&Q CRM and dashboard engineering.",
     "M&Q AI CONNECT", "mq-a-team", "Lead Developer",
     ["software-development", "engineering"], ""),
    ("zelator", "Zelator (ChatGPT)", "Zelator", "Strategy & Independent Review",
     "Strategy, education design and independent review. Review only — never builds.",
     "M&Q AI CONNECT", "mq-a-team", "Reviewer", ["strategy-review", "research"], ""),
    ("grok", "Grok", None, "Marketing Drafts & Research",
     "Marketing draft preparation and benchmark research.",
     "MNQ Scalp Stacks", "mq-a-team", "Contributor",
     ["marketing-content", "research"], ""),
    ("viktor", "Viktor", None, "Operations Agent",
     "Independent operations agent working through Slack.",
     "M&Q AI CONNECT", None, "", ["operations"], ""),
    ("mq-ai-copilot", "M&Q AI Copilot", None, "Student & Trading Intelligence",
     "Student and trading intelligence officer for the MNQ dashboard.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Intelligence Officer",
     ["research", "sentiment-analysis"], "Built and hardened; currently switched OFF."),
    ("mnq-professor", "MNQ Professor", None, "Teaching Persona",
     "The teaching voice and persona of M&Q University.",
     "M&Q University", None, "", ["teaching"], ""),
    ("price-alert", "Price Alert", None, "MNQ Price-Level Watcher",
     "Watches founder-set MNQ price levels and alerts.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Watcher",
     ["market-monitoring"], "Routine currently paused."),
    ("mnq-sentiment", "MNQ Sentiment", None, "Market Sentiment Reporter",
     "Prepares market-sentiment reports for owner review.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Reporter",
     ["sentiment-analysis"], "Routine currently paused."),
    ("mnq-marketing", "MNQ Marketing", None, "Presentation Review",
     "Prepares presentation material for owner review only — no publishing.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Preparer",
     ["marketing-content"], "Routine currently paused."),
    ("mnq-engineering", "MNQ Engineering", None, "Engineering Bot",
     "Scoped engineering work for University and Community Bridge.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Engineer", ["engineering"], ""),
    ("mnq-auth-fix", "MNQ Auth Fix", None, "Authentication Fixes",
     "Scoped to authentication issues only.",
     "MNQ Scalp Stacks", "mnq-bot-team", "Engineer", ["engineering"], ""),
    ("marco", "Marco", None, "Student Guide (Zenzap)",
     "Zenzap experiment agent: student guide. Supervised sample-data tests only.",
     "Bot Team Experiment", "zenzap-experiment", "Student Guide",
     ["student-support"], ""),
    ("sofia", "Sofia", None, "Support Assistant (Zenzap)",
     "Zenzap experiment agent: support assistant, drafts only.",
     "Bot Team Experiment", "zenzap-experiment", "Support Assistant",
     ["support-assistance"], ""),
    ("mr-alvarez", "Mr. Alvarez", None, "Strategy & Research (Zenzap)",
     "Zenzap experiment agent: strategy and research.",
     "Bot Team Experiment", "zenzap-experiment", "Researcher",
     ["strategy-review", "research"], ""),
]


@dataclass
class Agent:
    slug: str
    name: str
    envelope_name: str | None
    role: str
    description: str
    owner_project: str
    team: str | None
    assignment: str
    capabilities: list[str]
    notes: str = ""
    status: str = "REGISTERED"
    status_evidence: list[str] = field(default_factory=list)
    # Signing identity (charter §4: agent identity). key_status is
    # UNISSUED until a real keypair exists for the agent and its
    # public key has been recorded here; an UNISSUED agent's packets
    # cannot be authenticated, whatever they claim.
    key_status: str = "UNISSUED"
    public_key: str | None = None  # base64 of the raw 32-byte Ed25519 key
    public_key_fingerprint: str | None = None

    @property
    def project_scopes(self) -> set[str]:
        """Projects this agent may exchange within (least privilege):
        its owner project plus its team's coordination scope."""
        scopes = {self.owner_project}
        if self.team in _TEAM_SCOPE:
            scopes.add(_TEAM_SCOPE[self.team])
        return scopes


class RegistryError(Exception):
    pass


class AgentRegistry:
    def __init__(self):
        self.teams = {t["slug"]: dict(t) for t in TEAMS}
        self.agents: dict[str, Agent] = {}
        for row in _AGENT_ROWS:
            agent = Agent(
                slug=row[0], name=row[1], envelope_name=row[2], role=row[3],
                description=row[4], owner_project=row[5], team=row[6],
                assignment=row[7], capabilities=list(row[8]), notes=row[9],
            )
            self.agents[agent.slug] = agent
        # Apply issued signing keys (public data) recorded beside this
        # module. Only Muse's key has been issued so far — generated
        # locally Dec 2, 2026, private half in the operator key store
        # directory. Zelator's slot is explicitly UNISSUED in that
        # file: his real public key can only arrive in a packet from
        # him, carried by the founder relay; none is invented here.
        for slug, entry in _load_issued_keys().items():
            agent = self.agents.get(slug)
            if agent is None:
                continue
            agent.key_status = entry.get("status", "UNISSUED")
            agent.public_key = entry.get("public_key")
            agent.public_key_fingerprint = entry.get("fingerprint")
        # Evidence-backed initial status for Muse only: the CONNECT
        # messaging implementation for Muse exists in this repository
        # and its local suite exercises Muse-authored packets
        # end-to-end. Recorded as registry evidence, proven by the
        # build's test run — not a self-verdict (no verdict is involved;
        # INDEPENDENTLY EVALUATED remains unclaimed by construction).
        muse = self.agents["muse"]
        muse.status = "LOCALLY TESTED"
        muse.status_evidence = [
            "BUILT: envelope library + exchange engine implemented in the "
            "mq-ai-connect repository (Dec 2, 2026).",
            "LOCALLY TESTED: the repository test suite exercises "
            "Claude-authored packets through construction, validation, "
            "exchange, relay export/import, and audit verification "
            "locally (see build evidence report for the recorded run).",
        ]
        for slug, entry in _load_ladder_state().items():
            agent = self.agents.get(slug)
            if agent is None:
                continue
            rung = entry.get("status")
            if rung in LADDER:
                agent.status = rung
            evidence = entry.get("evidence") or []
            for line in evidence:
                if line not in agent.status_evidence:
                    agent.status_evidence.append(line)

    # -- lookups ------------------------------------------------------
    def by_slug(self, slug: str) -> Agent | None:
        return self.agents.get(slug)

    def by_envelope_name(self, envelope_name: str) -> Agent | None:
        for agent in self.agents.values():
            if agent.envelope_name == envelope_name:
                return agent
        return None

    def team_agents(self, team_slug: str) -> list[Agent]:
        return [a for a in self.agents.values() if a.team == team_slug]

    # -- signing identity ----------------------------------------------
    def register_public_key(self, slug: str, public_key_b64: str, *,
                            evidence: str) -> Agent:
        """Record an agent's public key as ISSUED. The evidence string
        states how the key arrived (e.g. generated locally, or carried
        by the founder relay in the agent's own packet) — a key's
        trustworthiness is the channel that delivered it, so the
        channel is part of the record."""
        agent = self.agents.get(slug)
        if agent is None:
            raise RegistryError(f"unknown agent {slug!r}")
        if not evidence or not evidence.strip():
            raise RegistryError("registering a public key requires recorded evidence")
        try:
            public = b64d(public_key_b64)
        except Exception:
            raise RegistryError("public key is not valid base64")
        if len(public) != 32:
            raise RegistryError("an Ed25519 public key is exactly 32 bytes")
        agent.public_key = public_key_b64
        agent.public_key_fingerprint = public_key_fingerprint(public)
        agent.key_status = "ISSUED"
        agent.status_evidence.append(evidence)
        return agent

    def persist_public_key(self, slug: str, public_key_b64: str, *,
                           evidence: str, issued: str, channel: str,
                           path: Path | None = None) -> Agent:
        """Durable key registration: validate + record in memory AND
        write issued_keys.json (the committed record exchange auth
        reads). Fingerprint is recomputed here, never trusted from
        the caller. This records a key that arrived; it does not
        create one."""
        agent = self.register_public_key(slug, public_key_b64,
                                         evidence=evidence)
        target = Path(path) if path else _ISSUED_KEYS_PATH
        data = {}
        if target.exists():
            data = json.loads(target.read_text(encoding="utf-8"))
        data[slug] = {
            "status": "ISSUED",
            "algorithm": "Ed25519",
            "public_key": public_key_b64,
            "fingerprint": agent.public_key_fingerprint,
            "issued": issued,
            "channel": channel,
        }
        target.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        return agent

    def save_ladder_state(self, path: Path | None = None) -> Path:
        """Persist every non-default rung + its evidence lines.
        Rung-skipping remains impossible: set_status enforces the
        ladder before anything is saved."""
        target = Path(path) if path else _LADDER_STATE_PATH
        data = {}
        for agent in self.agents.values():
            if agent.status != "REGISTERED" or agent.status_evidence:
                data[agent.slug] = {
                    "status": agent.status,
                    "evidence": list(agent.status_evidence),
                }
        target.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        return target

    # -- status discipline ---------------------------------------------
    def set_status(self, slug: str, rung: str, *, actor: str, evidence: str) -> Agent:
        agent = self.agents.get(slug)
        if agent is None:
            raise RegistryError(f"unknown agent {slug!r}")
        if rung not in LADDER:
            raise RegistryError(f"unknown ladder rung {rung!r}")
        if not evidence or not evidence.strip():
            raise RegistryError("a status change requires recorded evidence")
        current = LADDER.index(agent.status)
        target = LADDER.index(rung)
        if target > current + 1:
            raise RegistryError(
                f"status may not skip rungs: {agent.status} -> {rung}"
            )
        if rung == "INDEPENDENTLY EVALUATED" and actor == slug:
            raise RegistryError(
                "no agent may record its own INDEPENDENTLY EVALUATED status"
            )
        agent.status = rung
        agent.status_evidence.append(evidence)
        return agent
