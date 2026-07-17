from __future__ import annotations

from pathlib import Path

import yaml

from fintel.schemas import CompanyIdentity
from fintel.storage import Warehouse


def initialize_company(
    company: CompanyIdentity, *, companies_path: Path, warehouse: Warehouse
) -> Path:
    warehouse.upsert_company(company)
    company_path = companies_path / company.ticker / "company.yaml"
    company_path.parent.mkdir(parents=True, exist_ok=True)
    payload = company.model_dump(mode="json")
    serialized = yaml.safe_dump(payload, sort_keys=False)
    if company_path.exists():
        existing = CompanyIdentity.model_validate(yaml.safe_load(company_path.read_text()))
        if existing != company:
            raise ValueError(f"{company_path} already contains different company data")
        return company_path
    company_path.write_text(serialized)
    for directory in (
        "sources",
        "filings",
        "financials",
        "model",
        "valuation",
        "events",
        "theses",
        "reports",
        "charts",
        "notes",
    ):
        (company_path.parent / directory).mkdir(exist_ok=True)
    return company_path


def load_company(ticker: str, *, companies_path: Path) -> CompanyIdentity:
    path = companies_path / ticker.upper() / "company.yaml"
    if not path.exists():
        raise FileNotFoundError(f"company is not initialized: {ticker.upper()}")
    return CompanyIdentity.model_validate(yaml.safe_load(path.read_text()))
