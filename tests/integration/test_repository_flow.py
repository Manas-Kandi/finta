import json
from datetime import UTC, datetime
from pathlib import Path

from fintel.companies import initialize_company
from fintel.normalization import MappingRegistry, normalize_company_facts
from fintel.provenance import provenance_for_fact
from fintel.schemas import CompanyIdentity, SourceDocument, SourceType
from fintel.storage import ImmutableArtifactStore, Warehouse
from fintel.validation import audit_warehouse

ROOT = Path(__file__).resolve().parents[2]


def test_source_to_fact_to_audit_flow(tmp_path):
    migrations = ROOT / "warehouse/migrations"
    warehouse = Warehouse(tmp_path / "warehouse/financial.duckdb")
    warehouse.migrate(migrations)
    company = CompanyIdentity(
        company_id="sec:1045810",
        legal_name="Example Semiconductor Corporation",
        ticker="EXM",
        exchange="NASDAQ",
        cik="0001045810",
    )
    initialize_company(company, companies_path=tmp_path / "companies", warehouse=warehouse)

    content = (ROOT / "tests/fixtures/sec/companyfacts_sample.json").read_bytes()
    retrieved_at = datetime(2025, 2, 20, 18, tzinfo=UTC)
    artifacts = ImmutableArtifactStore(tmp_path / "data/raw")
    artifact = artifacts.put(
        content,
        namespace="sec",
        source_uri="fixture://companyfacts",
        media_type="application/json",
        retrieved_at=retrieved_at,
    )
    warehouse.insert_artifact(artifact)
    source_document = SourceDocument(
        source_document_id="source:companyfacts",
        company_id=company.company_id,
        source_uri="fixture://companyfacts",
        title="Offline SEC Company Facts fixture",
        source_type=SourceType.SEC_API,
        publisher="U.S. Securities and Exchange Commission",
        retrieved_at=retrieved_at,
        content_sha256=artifact.content_sha256,
        raw_artifact_id=artifact.artifact_id,
        raw_artifact_path=artifact.relative_path,
    )
    warehouse.insert_source_document(source_document)

    result = normalize_company_facts(
        json.loads(content),
        company_id=company.company_id,
        source_document_id=source_document.source_document_id,
        retrieved_at=retrieved_at,
        registry=MappingRegistry.from_yaml(ROOT / "config/metric-mappings.yaml"),
    )
    assert warehouse.insert_facts(result.facts) == 6
    assert warehouse.insert_provenance(provenance_for_fact(fact) for fact in result.facts) == 6
    assert audit_warehouse(warehouse, company.company_id).passed

    with warehouse.connect() as connection:
        source_count = connection.execute("SELECT count(*) FROM source_documents").fetchone()[0]
        fact_count = connection.execute("SELECT count(*) FROM financial_facts").fetchone()[0]
        provenance_count = connection.execute("SELECT count(*) FROM provenance_records").fetchone()[
            0
        ]
        retrieval_count = connection.execute("SELECT count(*) FROM source_retrievals").fetchone()[0]
    assert (source_count, fact_count, provenance_count, retrieval_count) == (1, 6, 6, 1)
