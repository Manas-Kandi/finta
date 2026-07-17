from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceType(StrEnum):
    REGULATORY_FILING = "regulatory_filing"
    SEC_API = "sec_api"
    COMPANY_IR = "company_ir"
    GOVERNMENT_DATA = "government_data"
    MARKET_DATA = "market_data"
    NEWS = "news"
    OTHER = "other"


class MappingMethod(StrEnum):
    EXACT = "exact_mapping"
    COMPANY_OVERRIDE = "company_override"
    RULE = "rule_based"
    MANUAL_REVIEW = "manual_review"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ValueKind(StrEnum):
    REPORTED = "reported"
    CALCULATED = "calculated"
    ESTIMATED = "estimated"
    INFERRED = "inferred"
    ANALYST_ASSUMPTION = "analyst_assumption"


class CompanyIdentity(StrictModel):
    company_id: str
    legal_name: str
    ticker: str
    exchange: str
    cik: str
    currency: str = "USD"
    fiscal_year_end: str | None = None
    industry_schema: str = "general_operating_company"

    @field_validator("ticker", "exchange", "currency")
    @classmethod
    def uppercase(cls, value: str) -> str:
        return value.upper()

    @field_validator("cik")
    @classmethod
    def normalize_cik(cls, value: str) -> str:
        digits = value.strip().lstrip("0") or "0"
        if not digits.isdigit() or len(digits) > 10:
            raise ValueError("CIK must contain at most 10 digits")
        return digits.zfill(10)


class SourceDocument(StrictModel):
    source_document_id: str
    company_id: str | None = None
    source_uri: str
    title: str
    source_type: SourceType
    publisher: str
    retrieved_at: datetime
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_artifact_id: str
    raw_artifact_path: str
    published_at: datetime | None = None
    filed_at: datetime | None = None
    accession_number: str | None = None
    form: str | None = None
    storage_allowed: bool = True
    redistribution_allowed: bool = True


class ReportingPeriod(StrictModel):
    period_start: date | None = None
    period_end: date
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    frame: str | None = None

    @model_validator(mode="after")
    def valid_range(self) -> ReportingPeriod:
        if self.period_start is not None and self.period_start > self.period_end:
            raise ValueError("period_start must not be after period_end")
        return self


class RawFinancialFact(StrictModel):
    namespace: str
    concept: str
    value: Decimal
    unit: str
    period: ReportingPeriod
    accession_number: str | None = None
    filed_at: date | None = None
    form: str | None = None
    dimensions: dict[str, str] = Field(default_factory=dict)


class NormalizedFinancialFact(StrictModel):
    fact_id: str
    company_id: str
    metric: str
    value: Decimal
    unit: str
    period: ReportingPeriod
    source_concept: str
    source_document_id: str
    source_location: str | None = None
    value_kind: ValueKind = ValueKind.REPORTED
    mapping_method: MappingMethod
    mapping_version: int = Field(ge=1)
    confidence: Confidence
    retrieved_at: datetime
    filed_at: date | None = None
    accession_number: str | None = None
    dimensions: dict[str, str] = Field(default_factory=dict)
    supersedes_fact_id: str | None = None


class ProvenanceRecord(StrictModel):
    provenance_id: str
    object_type: Literal["financial_fact", "calculation", "claim", "report_statement"]
    object_id: str
    source_document_id: str
    source_location: str | None = None
    transformations: tuple[str, ...] = ()
    created_at: datetime


class ValidationIssue(StrictModel):
    code: str
    severity: Literal["info", "warning", "error"]
    message: str
    object_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ValidationReport(StrictModel):
    validation_run_id: str
    created_at: datetime
    issues: tuple[ValidationIssue, ...] = ()

    @property
    def passed(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)
