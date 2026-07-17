# Stage 1: Auditable SEC Foundation

## Boundary

Stage 1 establishes the source-to-fact chain for U.S. public, non-financial operating companies. It does not include forecasting, valuation, transcripts, paid market data, scheduled monitoring, or a custom web client.

## Invariants

1. Retrieved bytes are stored before parsing.
2. Raw artifacts are content-addressed and immutable.
3. Retrieval observations are preserved separately even when response bytes are unchanged.
4. Normalized facts retain source concept, source document, period, unit, mapping method, and mapping version.
5. New facts may supersede old facts; they never overwrite them.
6. Publication fails when material provenance or reconciliation checks fail.
7. Live SEC requests identify the caller through `SEC_CONTACT`.

## Acceptance workflow

```text
Initialize NVDA
  -> retrieve submissions and Company Facts
  -> preserve exact response bytes
  -> normalize mapped financial facts
  -> retain unmapped concepts for review
  -> store provenance
  -> run audit checks
  -> produce a reproducible source-linked dataset
```

## Exit criteria

- Company initialization is idempotent and creates persistent repository state.
- SEC payload storage is immutable and hash-verified.
- The canonical mapper produces versioned facts from an offline Company Facts fixture.
- Every normalized fact references a source document and mapping version.
- Conflicting duplicates, missing provenance, invalid periods, and accounting mismatches are surfaced.
- The database can be recreated from migrations.
- Unit and integration tests pass without network access.
