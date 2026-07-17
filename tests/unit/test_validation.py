from datetime import UTC, date, datetime
from decimal import Decimal

from fintel.schemas import (
    Confidence,
    MappingMethod,
    NormalizedFinancialFact,
    ReportingPeriod,
)
from fintel.validation import audit_facts


def make_fact(fact_id: str, metric: str, value: str) -> NormalizedFinancialFact:
    return NormalizedFinancialFact(
        fact_id=fact_id,
        company_id="sec:1",
        metric=metric,
        value=Decimal(value),
        unit="USD",
        period=ReportingPeriod(period_end=date(2024, 12, 31), fiscal_year=2024, fiscal_period="FY"),
        source_concept=f"us-gaap:{metric}",
        source_document_id="source:1",
        mapping_method=MappingMethod.EXACT,
        mapping_version=1,
        confidence=Confidence.HIGH,
        retrieved_at=datetime(2025, 1, 1, tzinfo=UTC),
        accession_number="accession:1",
    )


def test_balance_sheet_mismatch_blocks_publication():
    facts = [
        make_fact("assets", "total_assets", "100"),
        make_fact("liabilities", "total_liabilities", "70"),
        make_fact("equity", "shareholders_equity", "20"),
    ]
    report = audit_facts(facts)
    assert not report.passed
    assert {issue.code for issue in report.issues} == {"balance_sheet_mismatch"}


def test_conflicting_duplicate_blocks_publication():
    first = make_fact("fact:1", "revenue", "100")
    second = first.model_copy(update={"fact_id": "fact:2", "value": Decimal("101")})
    report = audit_facts([first, second])
    assert not report.passed
    assert {issue.code for issue in report.issues} == {"conflicting_duplicate"}
