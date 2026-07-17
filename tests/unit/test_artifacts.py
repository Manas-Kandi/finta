from datetime import UTC, datetime, timedelta

import pytest

from fintel.storage import ImmutableArtifactStore


def test_artifacts_are_content_addressed_and_idempotent(tmp_path):
    store = ImmutableArtifactStore(tmp_path / "data" / "raw")
    retrieved_at = datetime(2025, 2, 20, tzinfo=UTC)

    first = store.put(
        b'{"hello":"world"}',
        namespace="sec",
        source_uri="https://data.sec.gov/example.json",
        media_type="application/json",
        retrieved_at=retrieved_at,
    )
    second = store.put(
        b'{"hello":"world"}',
        namespace="sec",
        source_uri="https://data.sec.gov/example.json",
        media_type="application/json",
        retrieved_at=retrieved_at,
    )

    assert first.artifact_id == second.artifact_id
    assert first.content_sha256 == second.content_sha256
    assert store.read(first) == b'{"hello":"world"}'

    later = store.put(
        b'{"hello":"world"}',
        namespace="sec",
        source_uri="https://data.sec.gov/example.json",
        media_type="application/json",
        retrieved_at=retrieved_at + timedelta(days=1),
    )
    assert later.artifact_id == first.artifact_id
    assert later.retrieval_id != first.retrieval_id
    assert later.metadata_path != first.metadata_path


def test_artifacts_reject_empty_content(tmp_path):
    store = ImmutableArtifactStore(tmp_path / "data" / "raw")
    with pytest.raises(ValueError, match="must not be empty"):
        store.put(
            b"",
            namespace="sec",
            source_uri="https://data.sec.gov/empty.json",
            media_type="application/json",
        )
