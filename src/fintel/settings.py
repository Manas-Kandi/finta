from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    project_root: Path
    warehouse_path: Path
    raw_data_path: Path
    companies_path: Path
    mappings_path: Path
    migrations_path: Path
    sec_contact: str | None

    @classmethod
    def from_root(cls, root: Path | None = None) -> Settings:
        project_root = (root or Path.cwd()).resolve()
        warehouse = os.getenv("FINTEL_WAREHOUSE", "warehouse/financial.duckdb")
        return cls(
            project_root=project_root,
            warehouse_path=project_root / warehouse,
            raw_data_path=project_root / "data" / "raw",
            companies_path=project_root / "companies",
            mappings_path=project_root / "config" / "metric-mappings.yaml",
            migrations_path=project_root / "warehouse" / "migrations",
            sec_contact=os.getenv("SEC_CONTACT"),
        )
