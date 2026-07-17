from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import Decimal

from fintel.schemas import NormalizedFinancialFact, ValidationIssue, ValidationReport
from fintel.storage import Warehouse


def _report(issues: list[ValidationIssue]) -> ValidationReport:
    created_at = datetime.now(UTC)
    fingerprint = "|".join(f"{issue.code}:{issue.object_id}:{issue.message}" for issue in issues)
    digest = hashlib.sha256(f"{created_at.isoformat()}|{fingerprint}".encode()).hexdigest()[:24]
    return ValidationReport(
        validation_run_id=f"validation:{digest}", created_at=created_at, issues=tuple(issues)
    )


def audit_facts(facts: Iterable[NormalizedFinancialFact]) -> ValidationReport:
    fact_list = list(facts)
    issues: list[ValidationIssue] = []
    identities: dict[tuple[object, ...], list[NormalizedFinancialFact]] = defaultdict(list)
    by_period: dict[tuple[str, object, str], dict[str, Decimal]] = defaultdict(dict)

    for fact in fact_list:
        if not fact.source_document_id or not fact.source_concept:
            issues.append(
                ValidationIssue(
                    code="missing_provenance",
                    severity="error",
                    message="Normalized fact lacks a source document or source concept",
                    object_id=fact.fact_id,
                )
            )
        identity = (
            fact.company_id,
            fact.metric,
            fact.period.period_start,
            fact.period.period_end,
            fact.unit,
            tuple(sorted(fact.dimensions.items())),
            fact.accession_number,
        )
        identities[identity].append(fact)
        by_period[(fact.company_id, fact.period.period_end, fact.unit)][fact.metric] = fact.value

    for duplicates in identities.values():
        values = {fact.value for fact in duplicates}
        if len(values) > 1:
            issues.append(
                ValidationIssue(
                    code="conflicting_duplicate",
                    severity="error",
                    message="Multiple values share the same fact identity",
                    object_id=duplicates[0].fact_id,
                    details={"fact_ids": [fact.fact_id for fact in duplicates]},
                )
            )

    for (company_id, period_end, unit), metrics in by_period.items():
        if {"total_assets", "total_liabilities", "shareholders_equity"} <= metrics.keys():
            difference = metrics["total_assets"] - (
                metrics["total_liabilities"] + metrics["shareholders_equity"]
            )
            tolerance = max(abs(metrics["total_assets"]) * Decimal("0.00001"), Decimal("1"))
            if abs(difference) > tolerance:
                issues.append(
                    ValidationIssue(
                        code="balance_sheet_mismatch",
                        severity="error",
                        message="Assets do not equal liabilities plus equity",
                        details={
                            "company_id": company_id,
                            "period_end": str(period_end),
                            "unit": unit,
                            "difference": str(difference),
                        },
                    )
                )
        if {"revenue", "cost_of_revenue", "gross_profit"} <= metrics.keys():
            difference = metrics["revenue"] - metrics["cost_of_revenue"] - metrics["gross_profit"]
            tolerance = max(abs(metrics["revenue"]) * Decimal("0.00001"), Decimal("1"))
            if abs(difference) > tolerance:
                issues.append(
                    ValidationIssue(
                        code="gross_profit_mismatch",
                        severity="error",
                        message="Revenue minus cost of revenue does not equal gross profit",
                        details={
                            "company_id": company_id,
                            "period_end": str(period_end),
                            "unit": unit,
                            "difference": str(difference),
                        },
                    )
                )

    return _report(issues)


def audit_warehouse(warehouse: Warehouse, company_id: str | None = None) -> ValidationReport:
    fact_scope = " AND f.company_id = ?" if company_id else ""
    source_scope = " AND s.company_id = ?" if company_id else ""
    parameters = [company_id] if company_id else []
    issues: list[ValidationIssue] = []
    with warehouse.connect() as connection:
        missing_sources = connection.execute(
            "SELECT f.fact_id FROM financial_facts f "
            "LEFT JOIN source_documents s ON s.source_document_id = f.source_document_id "
            f"WHERE s.source_document_id IS NULL{fact_scope}",
            parameters,
        ).fetchall()
        missing_provenance = connection.execute(
            "SELECT f.fact_id FROM financial_facts f "
            "LEFT JOIN provenance_records p ON p.object_id = f.fact_id "
            f"WHERE p.provenance_id IS NULL{fact_scope}",
            parameters,
        ).fetchall()
        missing_artifacts = connection.execute(
            "SELECT s.source_document_id FROM source_documents s "
            "LEFT JOIN raw_artifacts a ON a.artifact_id = s.raw_artifact_id "
            "AND a.content_sha256 = s.content_sha256 "
            f"WHERE a.artifact_id IS NULL{source_scope}",
            parameters,
        ).fetchall()
    for (fact_id,) in missing_sources:
        issues.append(
            ValidationIssue(
                code="warehouse_missing_source",
                severity="error",
                message="Financial fact has no stored source document",
                object_id=fact_id,
            )
        )
    for (fact_id,) in missing_provenance:
        issues.append(
            ValidationIssue(
                code="warehouse_missing_provenance",
                severity="error",
                message="Financial fact has no provenance record",
                object_id=fact_id,
            )
        )
    for (source_document_id,) in missing_artifacts:
        issues.append(
            ValidationIssue(
                code="warehouse_missing_raw_artifact",
                severity="error",
                message="Source document has no hash-matched raw artifact",
                object_id=source_document_id,
            )
        )
    return _report(issues)
