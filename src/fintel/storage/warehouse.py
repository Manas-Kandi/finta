from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import duckdb

from fintel.schemas import (
    CompanyIdentity,
    NormalizedFinancialFact,
    ProvenanceRecord,
    SourceDocument,
    ValidationReport,
)
from fintel.storage.artifacts import StoredArtifact


class Warehouse:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> duckdb.DuckDBPyConnection:
        return duckdb.connect(str(self.path))

    def migrate(self, migrations_path: Path) -> None:
        with self.connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(version VARCHAR PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT current_timestamp)"
            )
            applied = {
                row[0]
                for row in connection.execute("SELECT version FROM schema_migrations").fetchall()
            }
            for migration in sorted(migrations_path.glob("*.sql")):
                if migration.name in applied:
                    continue
                connection.execute("BEGIN TRANSACTION")
                try:
                    connection.execute(migration.read_text())
                    connection.execute(
                        "INSERT INTO schema_migrations(version) VALUES (?)", [migration.name]
                    )
                    connection.execute("COMMIT")
                except Exception:
                    connection.execute("ROLLBACK")
                    raise

    def upsert_company(self, company: CompanyIdentity) -> None:
        with self.connect() as connection:
            existing = connection.execute(
                "SELECT legal_name, ticker, exchange, cik, currency, fiscal_year_end, "
                "industry_schema FROM companies WHERE company_id = ?",
                [company.company_id],
            ).fetchone()
            values = (
                company.legal_name,
                company.ticker,
                company.exchange,
                company.cik,
                company.currency,
                company.fiscal_year_end,
                company.industry_schema,
            )
            if existing is not None and tuple(existing) != values:
                raise ValueError(f"company {company.company_id} already exists with different data")
            connection.execute(
                "INSERT OR IGNORE INTO companies VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, current_timestamp)",
                [company.company_id, *values],
            )

    def insert_artifact(self, artifact: StoredArtifact) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO raw_artifacts VALUES (?, ?, ?, ?, ?)",
                [
                    artifact.artifact_id,
                    artifact.content_sha256,
                    artifact.byte_length,
                    artifact.relative_path,
                    artifact.metadata_path,
                ],
            )
            connection.execute(
                "INSERT OR IGNORE INTO source_retrievals VALUES (?, ?, ?, ?, ?, ?)",
                [
                    artifact.retrieval_id,
                    artifact.artifact_id,
                    artifact.namespace,
                    artifact.media_type,
                    artifact.source_uri,
                    artifact.retrieved_at,
                ],
            )

    def insert_source_document(self, document: SourceDocument) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO source_documents VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    document.source_document_id,
                    document.company_id,
                    document.source_uri,
                    document.title,
                    document.source_type.value,
                    document.publisher,
                    document.retrieved_at,
                    document.content_sha256,
                    document.raw_artifact_id,
                    document.raw_artifact_path,
                    document.published_at,
                    document.filed_at,
                    document.accession_number,
                    document.form,
                    document.storage_allowed,
                    document.redistribution_allowed,
                    None,
                ],
            )

    def insert_facts(self, facts: Iterable[NormalizedFinancialFact]) -> int:
        rows = [
            [
                fact.fact_id,
                fact.company_id,
                fact.metric,
                str(fact.value),
                fact.unit,
                fact.period.period_start,
                fact.period.period_end,
                fact.period.fiscal_year,
                fact.period.fiscal_period,
                fact.period.frame,
                fact.source_concept,
                fact.source_document_id,
                fact.source_location,
                fact.value_kind.value,
                fact.mapping_method.value,
                fact.mapping_version,
                fact.confidence.value,
                fact.retrieved_at,
                fact.filed_at,
                fact.accession_number,
                json.dumps(fact.dimensions, sort_keys=True),
                fact.supersedes_fact_id,
            ]
            for fact in facts
        ]
        if not rows:
            return 0
        with self.connect() as connection:
            before = connection.execute("SELECT count(*) FROM financial_facts").fetchone()[0]
            connection.executemany(
                "INSERT OR IGNORE INTO financial_facts VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
            after = connection.execute("SELECT count(*) FROM financial_facts").fetchone()[0]
        return after - before

    def insert_provenance(self, records: Iterable[ProvenanceRecord]) -> int:
        rows = [
            [
                record.provenance_id,
                record.object_type,
                record.object_id,
                record.source_document_id,
                record.source_location,
                json.dumps(record.transformations),
                record.created_at,
            ]
            for record in records
        ]
        if not rows:
            return 0
        with self.connect() as connection:
            before = connection.execute("SELECT count(*) FROM provenance_records").fetchone()[0]
            connection.executemany(
                "INSERT OR IGNORE INTO provenance_records VALUES (?, ?, ?, ?, ?, ?, ?)", rows
            )
            after = connection.execute("SELECT count(*) FROM provenance_records").fetchone()[0]
        return after - before

    def insert_validation_report(self, report: ValidationReport, scope: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO validation_runs VALUES (?, ?, ?, ?, ?)",
                [
                    report.validation_run_id,
                    scope,
                    report.created_at,
                    report.passed,
                    report.model_dump_json(),
                ],
            )
