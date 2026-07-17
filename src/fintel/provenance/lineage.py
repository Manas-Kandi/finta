from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from fintel.schemas import NormalizedFinancialFact, ProvenanceRecord


def provenance_for_fact(fact: NormalizedFinancialFact) -> ProvenanceRecord:
    digest = hashlib.sha256(
        f"{fact.fact_id}|{fact.source_document_id}|{fact.mapping_version}".encode()
    ).hexdigest()[:24]
    return ProvenanceRecord(
        provenance_id=f"prov:{digest}",
        object_type="financial_fact",
        object_id=fact.fact_id,
        source_document_id=fact.source_document_id,
        source_location=fact.source_location,
        transformations=(
            "parsed_sec_companyfacts_json",
            f"mapped_concept:{fact.source_concept}->{fact.metric}",
            f"mapping_version:{fact.mapping_version}",
        ),
        created_at=datetime.now(UTC),
    )
