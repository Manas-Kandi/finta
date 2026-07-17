from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import yaml

from fintel.schemas import (
    Confidence,
    MappingMethod,
    NormalizedFinancialFact,
    RawFinancialFact,
    ReportingPeriod,
)


class MappingRegistry:
    def __init__(self, version: int, mappings: dict[str, dict[str, str]]) -> None:
        if version < 1:
            raise ValueError("mapping version must be at least 1")
        self.version = version
        self.mappings = mappings

    @classmethod
    def from_yaml(cls, path: Path) -> MappingRegistry:
        payload = yaml.safe_load(path.read_text())
        return cls(version=int(payload["version"]), mappings=payload["namespaces"])

    def resolve(self, namespace: str, concept: str) -> str | None:
        return self.mappings.get(namespace, {}).get(concept)


@dataclass(frozen=True)
class UnmappedConcept:
    namespace: str
    concept: str
    label: str | None
    description: str | None


@dataclass(frozen=True)
class NormalizationResult:
    facts: tuple[NormalizedFinancialFact, ...]
    unmapped: tuple[UnmappedConcept, ...]
    rejected_records: int


def _parse_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _raw_fact(namespace: str, concept: str, unit: str, record: dict[str, Any]) -> RawFinancialFact:
    try:
        value = Decimal(str(record["val"]))
    except (InvalidOperation, KeyError) as exc:
        raise ValueError(f"invalid value for {namespace}:{concept}") from exc
    end = _parse_date(record.get("end"))
    if end is None:
        raise ValueError(f"missing period end for {namespace}:{concept}")
    return RawFinancialFact(
        namespace=namespace,
        concept=concept,
        value=value,
        unit=unit,
        period=ReportingPeriod(
            period_start=_parse_date(record.get("start")),
            period_end=end,
            fiscal_year=record.get("fy"),
            fiscal_period=record.get("fp"),
            frame=record.get("frame"),
        ),
        accession_number=record.get("accn"),
        filed_at=_parse_date(record.get("filed")),
        form=record.get("form"),
    )


def _fact_id(
    company_id: str,
    metric: str,
    raw: RawFinancialFact,
    source_document_id: str,
    mapping_version: int,
) -> str:
    identity = {
        "company_id": company_id,
        "metric": metric,
        "value": str(raw.value),
        "unit": raw.unit,
        "start": raw.period.period_start.isoformat() if raw.period.period_start else None,
        "end": raw.period.period_end.isoformat(),
        "accession": raw.accession_number,
        "source_document_id": source_document_id,
        "mapping_version": mapping_version,
        "concept": f"{raw.namespace}:{raw.concept}",
    }
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24]
    return f"fact:{digest}"


def normalize_company_facts(
    payload: dict[str, Any],
    *,
    company_id: str,
    source_document_id: str,
    retrieved_at: datetime,
    registry: MappingRegistry,
) -> NormalizationResult:
    normalized: list[NormalizedFinancialFact] = []
    unmapped: list[UnmappedConcept] = []
    rejected = 0

    for namespace, concepts in payload.get("facts", {}).items():
        for concept, definition in concepts.items():
            metric = registry.resolve(namespace, concept)
            if metric is None:
                unmapped.append(
                    UnmappedConcept(
                        namespace=namespace,
                        concept=concept,
                        label=definition.get("label"),
                        description=definition.get("description"),
                    )
                )
                continue
            for unit, records in definition.get("units", {}).items():
                for record in records:
                    try:
                        raw = _raw_fact(namespace, concept, unit, record)
                    except ValueError:
                        rejected += 1
                        continue
                    normalized.append(
                        NormalizedFinancialFact(
                            fact_id=_fact_id(
                                company_id,
                                metric,
                                raw,
                                source_document_id,
                                registry.version,
                            ),
                            company_id=company_id,
                            metric=metric,
                            value=raw.value,
                            unit=raw.unit,
                            period=raw.period,
                            source_concept=f"{namespace}:{concept}",
                            source_document_id=source_document_id,
                            source_location=f"facts.{namespace}.{concept}.units.{unit}",
                            mapping_method=MappingMethod.EXACT,
                            mapping_version=registry.version,
                            confidence=Confidence.HIGH,
                            retrieved_at=retrieved_at,
                            filed_at=raw.filed_at,
                            accession_number=raw.accession_number,
                        )
                    )

    normalized.sort(key=lambda fact: (fact.metric, fact.period.period_end, fact.fact_id))
    unmapped.sort(key=lambda item: (item.namespace, item.concept))
    return NormalizationResult(tuple(normalized), tuple(unmapped), rejected)
