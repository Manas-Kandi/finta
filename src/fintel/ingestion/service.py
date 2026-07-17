from __future__ import annotations

from dataclasses import dataclass

from fintel.connectors import SecClient, SecPayload
from fintel.schemas import CompanyIdentity, SourceDocument, SourceType
from fintel.storage import ImmutableArtifactStore, StoredArtifact, Warehouse


@dataclass(frozen=True)
class IngestedPayload:
    kind: str
    artifact: StoredArtifact
    document: SourceDocument


@dataclass(frozen=True)
class IngestionResult:
    payloads: tuple[IngestedPayload, ...]


def _preserve(
    *,
    kind: str,
    company: CompanyIdentity,
    payload: SecPayload,
    artifacts: ImmutableArtifactStore,
    warehouse: Warehouse,
) -> IngestedPayload:
    artifact = artifacts.put(
        payload.content,
        namespace="sec",
        source_uri=payload.uri,
        media_type=payload.media_type,
        retrieved_at=payload.retrieved_at,
    )
    document = SourceDocument(
        source_document_id=(f"sec-api:{company.cik}:{kind}:{artifact.content_sha256[:16]}"),
        company_id=company.company_id,
        source_uri=payload.uri,
        title=f"{company.legal_name} SEC {kind}",
        source_type=SourceType.SEC_API,
        publisher="U.S. Securities and Exchange Commission",
        retrieved_at=payload.retrieved_at,
        content_sha256=artifact.content_sha256,
        raw_artifact_id=artifact.artifact_id,
        raw_artifact_path=artifact.relative_path,
    )
    warehouse.insert_artifact(artifact)
    warehouse.insert_source_document(document)
    return IngestedPayload(kind=kind, artifact=artifact, document=document)


def ingest_sec_company(
    company: CompanyIdentity,
    *,
    client: SecClient,
    artifacts: ImmutableArtifactStore,
    warehouse: Warehouse,
) -> IngestionResult:
    payloads = (
        _preserve(
            kind="submissions",
            company=company,
            payload=client.submissions(company.cik),
            artifacts=artifacts,
            warehouse=warehouse,
        ),
        _preserve(
            kind="companyfacts",
            company=company,
            payload=client.company_facts(company.cik),
            artifacts=artifacts,
            warehouse=warehouse,
        ),
    )
    return IngestionResult(payloads=payloads)
