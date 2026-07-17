import json
from datetime import UTC, datetime
from pathlib import Path

from fintel.normalization import MappingRegistry, normalize_company_facts
from fintel.validation import audit_facts

ROOT = Path(__file__).resolve().parents[2]


def test_companyfacts_normalization_preserves_lineage():
    payload = json.loads((ROOT / "tests/fixtures/sec/companyfacts_sample.json").read_text())
    registry = MappingRegistry.from_yaml(ROOT / "config/metric-mappings.yaml")
    retrieved_at = datetime(2025, 2, 20, 18, tzinfo=UTC)

    result = normalize_company_facts(
        payload,
        company_id="sec:1045810",
        source_document_id="sec-api:0001045810:companyfacts:fixture",
        retrieved_at=retrieved_at,
        registry=registry,
    )

    assert len(result.facts) == 6
    assert len(result.unmapped) == 1
    assert result.rejected_records == 0
    revenue = next(fact for fact in result.facts if fact.metric == "revenue")
    assert revenue.source_concept == ("us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")
    assert revenue.mapping_version == 1
    assert revenue.accession_number == "0000000000-25-000001"
    assert revenue.period.fiscal_year == 2024
    assert audit_facts(result.facts).passed


def test_fact_ids_change_with_mapping_version():
    payload = json.loads((ROOT / "tests/fixtures/sec/companyfacts_sample.json").read_text())
    retrieved_at = datetime(2025, 2, 20, 18, tzinfo=UTC)
    registry_one = MappingRegistry.from_yaml(ROOT / "config/metric-mappings.yaml")
    registry_two = MappingRegistry(2, registry_one.mappings)
    kwargs = {
        "payload": payload,
        "company_id": "sec:1045810",
        "source_document_id": "sec-api:0001045810:companyfacts:fixture",
        "retrieved_at": retrieved_at,
    }

    first = normalize_company_facts(registry=registry_one, **kwargs)
    second = normalize_company_facts(registry=registry_two, **kwargs)

    assert {fact.fact_id for fact in first.facts}.isdisjoint(
        {fact.fact_id for fact in second.facts}
    )
