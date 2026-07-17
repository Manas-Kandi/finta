from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class StoredArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    artifact_id: str
    retrieval_id: str
    namespace: str
    content_sha256: str
    byte_length: int
    media_type: str
    source_uri: str
    retrieved_at: datetime
    relative_path: str
    metadata_path: str


class ImmutableArtifactStore:
    """Content-addressed raw storage that never mutates existing bytes."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def put(
        self,
        content: bytes,
        *,
        namespace: str,
        source_uri: str,
        media_type: str,
        retrieved_at: datetime | None = None,
    ) -> StoredArtifact:
        if not content:
            raise ValueError("raw artifact content must not be empty")
        if not namespace or "/" in namespace or ".." in namespace:
            raise ValueError("namespace must be a simple non-empty name")

        retrieved_at = retrieved_at or datetime.now(UTC)
        digest = hashlib.sha256(content).hexdigest()
        artifact_id = f"sha256:{digest}"
        retrieval_digest = hashlib.sha256(
            f"{artifact_id}|{source_uri}|{retrieved_at.isoformat()}".encode()
        ).hexdigest()
        directory = self.root / namespace / digest[:2]
        content_path = directory / f"{digest}.bin"
        metadata_path = directory / f"{digest}.{retrieval_digest[:16]}.json"
        directory.mkdir(parents=True, exist_ok=True)

        if content_path.exists():
            if content_path.read_bytes() != content:
                raise RuntimeError(f"hash collision or corrupted artifact: {content_path}")
        else:
            with content_path.open("xb") as handle:
                handle.write(content)

        artifact = StoredArtifact(
            artifact_id=artifact_id,
            retrieval_id=f"retrieval:{retrieval_digest[:24]}",
            namespace=namespace,
            content_sha256=digest,
            byte_length=len(content),
            media_type=media_type,
            source_uri=source_uri,
            retrieved_at=retrieved_at,
            relative_path=str(content_path.relative_to(self.root.parent.parent)),
            metadata_path=str(metadata_path.relative_to(self.root.parent.parent)),
        )
        serialized = artifact.model_dump_json(indent=2).encode()
        if metadata_path.exists():
            existing = StoredArtifact.model_validate_json(metadata_path.read_text())
            if existing != artifact:
                raise RuntimeError(f"corrupted artifact metadata: {metadata_path}")
        else:
            with metadata_path.open("xb") as handle:
                handle.write(serialized)
        return artifact

    def read(self, artifact: StoredArtifact) -> bytes:
        path = self.root.parent.parent / artifact.relative_path
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if digest != artifact.content_sha256:
            raise RuntimeError(f"artifact hash verification failed: {path}")
        return content

    def load_metadata(self, metadata_path: Path) -> StoredArtifact:
        return StoredArtifact.model_validate(json.loads(metadata_path.read_text()))
