"""M&Q AI CONNECT — shared intelligence coordination layer.

Envelope discipline under the adopted Rev5 specification: structured,
fingerprinted packets; an exchange engine with explicit statuses and
recorded rejections; a hash-chained audit log; a 15-agent registry
under strict status discipline; and the founder relay as the only
transport. No trading code paths. No credentials. No live connections
are claimed by this package.
"""
from .supervisor import DashboardSupervisor, SupervisionReport, SupervisorRefusal
from .audit import AuditLog, read_records, verify_chain
from .connect_audit import (
    CHAIN_BROKEN,
    CHAIN_INTACT,
    ConnectAuditChain,
)
from .connect_registry import (
    KEY_ISSUED,
    KEY_UNISSUED,
    LIVE_CONNECTED,
    LOCALLY_REGISTERED,
    SPECIFIED,
    ConnectRegistry,
    ConnectRegistryError,
)
from .envelope import (
    EnvelopeInvalid,
    ValidationResult,
    build_envelope,
    fingerprint_bytes,
    fingerprint_file,
    iso_ts,
    new_message_id,
    now_et,
    semantic_errors,
    validate_envelope,
)
from .envelope_validation import (
    INVALID as ENVELOPE_INVALID,
    OUT_OF_SCOPE as ENVELOPE_OUT_OF_SCOPE,
    UNVERIFIABLE as ENVELOPE_UNVERIFIABLE,
    VALID as ENVELOPE_VALID,
    CheckResult,
    EnvelopeValidation,
    validate_and_record,
    validate_packet,
)
from .exchange import BoundaryViolation, DuplicateError, Exchange
from .learning import (
    EVIDENCE_LADDER,
    PROPOSAL_STAMP,
    PROPOSAL_STATUS,
    BoundaryRefusal,
    EvidenceRecord,
    LearningError,
    ProposalMalformed,
    ProposalRefused,
    evaluate as evaluate_learning,
    propose_lesson,
    status_rollup,
    track_weaknesses,
    validate_proposal,
    write_proposal,
)
from .identity import (
    DEFAULT_KEYS_DIR,
    KeyStore,
    KeyStoreError,
    ed25519_public_key,
    ed25519_sign,
    ed25519_verify,
    public_key_fingerprint,
    sign_packet,
    verify_packet_signature,
)
from .permissions import (
    FounderApprovalGate,
    can_send,
    can_verdict,
    screen_packet,
    screen_text,
)
from .policy import (
    POLICY_TABLE,
    POLICY_VERSION,
    ActionRequest,
    PermissionsPolicyEngine,
    PolicyDecision,
    evaluate_action,
)
from .registry import LADDER, AgentRegistry, RegistryError
from .relay import (
    FileRelayTransport,
    parse_packet_markdown,
    parse_signature_block,
    render_packet,
)
from .simulated import SimulatedCounterparty
from .twoway import (
    build_test2_envelope,
    build_test2_payload,
    prepare_two_way_test,
    render_test2_packet,
)
from .verdicts import build_verdict

__all__ = [
    "AuditLog", "read_records", "verify_chain",
    "CHAIN_BROKEN", "CHAIN_INTACT", "ConnectAuditChain",
    "KEY_ISSUED", "KEY_UNISSUED", "LIVE_CONNECTED", "LOCALLY_REGISTERED",
    "SPECIFIED", "ConnectRegistry", "ConnectRegistryError",
    "EnvelopeInvalid", "ValidationResult", "build_envelope",
    "ENVELOPE_VALID", "ENVELOPE_INVALID", "ENVELOPE_OUT_OF_SCOPE",
    "ENVELOPE_UNVERIFIABLE", "CheckResult", "EnvelopeValidation",
    "validate_packet", "validate_and_record",
    "fingerprint_bytes", "fingerprint_file", "iso_ts", "new_message_id",
    "now_et", "semantic_errors", "validate_envelope",
    "BoundaryViolation", "DuplicateError", "Exchange",
    "DEFAULT_KEYS_DIR", "KeyStore", "KeyStoreError",
    "ed25519_public_key", "ed25519_sign", "ed25519_verify",
    "public_key_fingerprint", "sign_packet", "verify_packet_signature",
    "FounderApprovalGate", "can_send", "can_verdict", "screen_packet",
    "screen_text",
    "POLICY_TABLE", "POLICY_VERSION", "ActionRequest",
    "PermissionsPolicyEngine", "PolicyDecision", "evaluate_action",
    "LADDER", "AgentRegistry", "RegistryError",
    "FileRelayTransport", "parse_packet_markdown", "parse_signature_block",
    "render_packet",
    "SimulatedCounterparty", "build_verdict",
    "EVIDENCE_LADDER", "PROPOSAL_STAMP", "PROPOSAL_STATUS",
    "BoundaryRefusal", "EvidenceRecord", "LearningError",
    "ProposalMalformed", "ProposalRefused", "evaluate_learning",
    "propose_lesson", "status_rollup", "track_weaknesses",
    "validate_proposal", "write_proposal",
    "build_test2_envelope", "build_test2_payload", "prepare_two_way_test",
    "render_test2_packet",
    "DashboardSupervisor", "SupervisionReport", "SupervisorRefusal",
]
