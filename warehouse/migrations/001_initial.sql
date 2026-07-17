CREATE TABLE companies (
    company_id VARCHAR PRIMARY KEY,
    legal_name VARCHAR NOT NULL,
    ticker VARCHAR NOT NULL,
    exchange VARCHAR NOT NULL,
    cik VARCHAR NOT NULL UNIQUE,
    currency VARCHAR NOT NULL,
    fiscal_year_end VARCHAR,
    industry_schema VARCHAR NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE raw_artifacts (
    artifact_id VARCHAR PRIMARY KEY,
    content_sha256 VARCHAR NOT NULL,
    byte_length BIGINT NOT NULL,
    relative_path VARCHAR NOT NULL,
    metadata_path VARCHAR NOT NULL
);

CREATE TABLE source_retrievals (
    retrieval_id VARCHAR PRIMARY KEY,
    artifact_id VARCHAR NOT NULL REFERENCES raw_artifacts(artifact_id),
    namespace VARCHAR NOT NULL,
    media_type VARCHAR NOT NULL,
    source_uri VARCHAR NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE source_documents (
    source_document_id VARCHAR PRIMARY KEY,
    company_id VARCHAR REFERENCES companies(company_id),
    source_uri VARCHAR NOT NULL,
    title VARCHAR NOT NULL,
    source_type VARCHAR NOT NULL,
    publisher VARCHAR NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL,
    content_sha256 VARCHAR NOT NULL,
    raw_artifact_id VARCHAR NOT NULL REFERENCES raw_artifacts(artifact_id),
    raw_artifact_path VARCHAR NOT NULL,
    published_at TIMESTAMPTZ,
    filed_at TIMESTAMPTZ,
    accession_number VARCHAR,
    form VARCHAR,
    storage_allowed BOOLEAN NOT NULL,
    redistribution_allowed BOOLEAN NOT NULL,
    supersedes_source_document_id VARCHAR
);

CREATE TABLE normalization_runs (
    normalization_run_id VARCHAR PRIMARY KEY,
    company_id VARCHAR NOT NULL REFERENCES companies(company_id),
    source_document_id VARCHAR NOT NULL REFERENCES source_documents(source_document_id),
    mapping_version INTEGER NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    status VARCHAR NOT NULL,
    unmapped_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE financial_facts (
    fact_id VARCHAR PRIMARY KEY,
    company_id VARCHAR NOT NULL REFERENCES companies(company_id),
    metric VARCHAR NOT NULL,
    value DECIMAL(38, 8) NOT NULL,
    unit VARCHAR NOT NULL,
    period_start DATE,
    period_end DATE NOT NULL,
    fiscal_year INTEGER,
    fiscal_period VARCHAR,
    frame VARCHAR,
    source_concept VARCHAR NOT NULL,
    source_document_id VARCHAR NOT NULL REFERENCES source_documents(source_document_id),
    source_location VARCHAR,
    value_kind VARCHAR NOT NULL,
    mapping_method VARCHAR NOT NULL,
    mapping_version INTEGER NOT NULL,
    confidence VARCHAR NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL,
    filed_at DATE,
    accession_number VARCHAR,
    dimensions_json JSON NOT NULL,
    supersedes_fact_id VARCHAR
);

CREATE TABLE provenance_records (
    provenance_id VARCHAR PRIMARY KEY,
    object_type VARCHAR NOT NULL,
    object_id VARCHAR NOT NULL,
    source_document_id VARCHAR NOT NULL REFERENCES source_documents(source_document_id),
    source_location VARCHAR,
    transformations_json JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE validation_runs (
    validation_run_id VARCHAR PRIMARY KEY,
    scope VARCHAR NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    passed BOOLEAN NOT NULL,
    report_json JSON NOT NULL
);

CREATE INDEX financial_facts_lookup
ON financial_facts(company_id, metric, period_end, filed_at);

CREATE INDEX source_documents_company
ON source_documents(company_id, retrieved_at);
