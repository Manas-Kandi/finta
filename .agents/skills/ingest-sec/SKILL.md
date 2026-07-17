---
name: ingest-sec
description: Retrieve and immutably preserve SEC submissions metadata and XBRL Company Facts for an initialized company. Use when a user asks to collect SEC data, update filing inputs, ingest filings, or refresh regulatory source material.
---

# Ingest SEC

Preserve exact SEC response bytes and their metadata before downstream parsing.

## Workflow

1. Confirm `companies/{TICKER}/company.yaml` exists. Invoke `$initialize-company` if it does not.
2. Require `SEC_CONTACT` to contain a descriptive application identity and contact email.
3. Run:

   ```bash
   uv run fintel sec ingest TICKER
   ```

4. Verify each response has a content-addressed artifact under `data/raw/sec/`, a SHA-256 hash, retrieval timestamp, URI, and matching warehouse record.
5. Report the artifact identifiers and byte counts. Treat a repeated hash as an idempotent retrieval, not a new version.

## Rules

- Store bytes before parsing.
- Never edit or replace a raw artifact.
- Use SEC data APIs for submissions and Company Facts in Stage 1.
- Do not claim that an API payload contains a filing section or table it does not contain.
- Stop on HTTP errors, invalid JSON, identity mismatch, or hash verification failure.
- Do not bypass SEC caller-identification requirements.
