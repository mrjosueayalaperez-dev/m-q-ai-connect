import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest  # noqa: E402

from mqconnect import Exchange, build_envelope, iso_ts, now_et  # noqa: E402

PAYLOAD = b"# Demo evidence\n\nA real, low-risk engineering evidence file.\n"
FUTURE = None  # computed lazily so every test gets a fresh review_by


def future_review_by() -> str:
    return iso_ts(now_et() + timedelta(days=7))


def make_envelope(**over):
    kwargs = dict(
        author="Muse",
        addressee="Zelator",
        task_type="REVIEW-REQUEST",
        subject="Review request — demo evidence file (Dec 2, 2026)",
        payload_ref="demo-evidence.md",
        payload_bytes=PAYLOAD,
        decision_asked="Return ONE verdict packet.",
        evidence_class="builder-reproduced",
        status="LOCALLY TESTED",
        review_by=future_review_by(),
        alternate_route="Re-issued under a new message_id from the archive.",
        claim_scope="packet",
    )
    kwargs.update(over)
    return build_envelope(**kwargs)


@pytest.fixture()
def exchange(tmp_path):
    return Exchange(tmp_path / "state")
