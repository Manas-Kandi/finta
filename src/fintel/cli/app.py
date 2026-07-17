from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer

from fintel.companies import initialize_company, load_company
from fintel.connectors import SecClient
from fintel.ingestion import ingest_sec_company
from fintel.normalization import MappingRegistry, normalize_company_facts
from fintel.provenance import provenance_for_fact
from fintel.schemas import CompanyIdentity, SourceDocument, SourceType
from fintel.settings import Settings
from fintel.storage import ImmutableArtifactStore, Warehouse
from fintel.validation import audit_facts, audit_warehouse

app = typer.Typer(help="Auditable public-company financial research.", no_args_is_help=True)
db_app = typer.Typer(help="Manage the analytical warehouse.", no_args_is_help=True)
company_app = typer.Typer(help="Manage persistent company coverage.", no_args_is_help=True)
sec_app = typer.Typer(help="Retrieve and preserve SEC source data.", no_args_is_help=True)
normalize_app = typer.Typer(help="Normalize source financial facts.", no_args_is_help=True)
audit_app = typer.Typer(help="Run provenance and consistency audits.", no_args_is_help=True)
app.add_typer(db_app, name="db")
app.add_typer(company_app, name="company")
app.add_typer(sec_app, name="sec")
app.add_typer(normalize_app, name="normalize")
app.add_typer(audit_app, name="audit")


def _services() -> tuple[Settings, Warehouse, ImmutableArtifactStore]:
    settings = Settings.from_root()
    warehouse = Warehouse(settings.warehouse_path)
    warehouse.migrate(settings.migrations_path)
    return settings, warehouse, ImmutableArtifactStore(settings.raw_data_path)


@db_app.command("init")
def db_init() -> None:
    settings = Settings.from_root()
    Warehouse(settings.warehouse_path).migrate(settings.migrations_path)
    typer.echo(f"Initialized {settings.warehouse_path}")


@company_app.command("init")
def company_init(
    ticker: str,
    cik: str = typer.Option(..., help="SEC Central Index Key."),
    name: str = typer.Option(..., help="Legal company name."),
    exchange: str = typer.Option(..., help="Primary listing exchange."),
    currency: str = typer.Option("USD"),
    fiscal_year_end: str | None = typer.Option(None),
    industry_schema: str = typer.Option("general_operating_company"),
) -> None:
    settings, warehouse, _ = _services()
    company = CompanyIdentity(
        company_id=f"sec:{cik.strip().lstrip('0') or '0'}",
        legal_name=name,
        ticker=ticker,
        exchange=exchange,
        cik=cik,
        currency=currency,
        fiscal_year_end=fiscal_year_end,
        industry_schema=industry_schema,
    )
    path = initialize_company(company, companies_path=settings.companies_path, warehouse=warehouse)
    typer.echo(f"Initialized {company.ticker} at {path}")


@sec_app.command("ingest")
def sec_ingest(ticker: str) -> None:
    settings, warehouse, artifacts = _services()
    if not settings.sec_contact:
        raise typer.BadParameter("Set SEC_CONTACT to a descriptive identity with an email address")
    company = load_company(ticker, companies_path=settings.companies_path)
    with SecClient(settings.sec_contact) as client:
        result = ingest_sec_company(
            company, client=client, artifacts=artifacts, warehouse=warehouse
        )
    for payload in result.payloads:
        typer.echo(
            f"Preserved {payload.kind}: {payload.artifact.artifact_id} "
            f"({payload.artifact.byte_length} bytes)"
        )


@normalize_app.command("companyfacts")
def normalize_companyfacts(
    ticker: str,
    source: Annotated[Path, typer.Argument(exists=True, readable=True)],
    source_uri: str = typer.Option("offline://sec-companyfacts"),
) -> None:
    settings, warehouse, artifacts = _services()
    company = load_company(ticker, companies_path=settings.companies_path)
    content = source.read_bytes()
    retrieved_at = datetime.now(UTC)
    artifact = artifacts.put(
        content,
        namespace="sec",
        source_uri=source_uri,
        media_type="application/json",
        retrieved_at=retrieved_at,
    )
    warehouse.insert_artifact(artifact)
    source_document_id = f"sec-api:{company.cik}:companyfacts:{artifact.content_sha256[:16]}"
    document = SourceDocument(
        source_document_id=source_document_id,
        company_id=company.company_id,
        source_uri=source_uri,
        title=f"{company.legal_name} SEC Company Facts",
        source_type=SourceType.SEC_API,
        publisher="U.S. Securities and Exchange Commission",
        retrieved_at=retrieved_at,
        content_sha256=artifact.content_sha256,
        raw_artifact_id=artifact.artifact_id,
        raw_artifact_path=artifact.relative_path,
    )
    warehouse.insert_source_document(document)
    registry = MappingRegistry.from_yaml(settings.mappings_path)
    result = normalize_company_facts(
        json.loads(content),
        company_id=company.company_id,
        source_document_id=source_document_id,
        retrieved_at=retrieved_at,
        registry=registry,
    )
    audit = audit_facts(result.facts)
    if not audit.passed:
        warehouse.insert_validation_report(audit, company.company_id)
        typer.echo(audit.model_dump_json(indent=2), err=True)
        raise typer.Exit(code=2)
    inserted = warehouse.insert_facts(result.facts)
    warehouse.insert_provenance(provenance_for_fact(fact) for fact in result.facts)
    warehouse.insert_validation_report(audit, company.company_id)
    typer.echo(
        f"Inserted {inserted} facts; {len(result.unmapped)} concepts unmapped; "
        f"{result.rejected_records} records rejected"
    )


@audit_app.command("run")
def audit_run(ticker: str | None = typer.Option(None)) -> None:
    settings, warehouse, _ = _services()
    company_id = None
    if ticker:
        company_id = load_company(ticker, companies_path=settings.companies_path).company_id
    report = audit_warehouse(warehouse, company_id)
    warehouse.insert_validation_report(report, company_id or "warehouse")
    typer.echo(report.model_dump_json(indent=2))
    if not report.passed:
        raise typer.Exit(code=2)


if __name__ == "__main__":
    app()
