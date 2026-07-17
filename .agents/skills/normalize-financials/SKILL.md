---
name: normalize-financials
description: Convert preserved SEC XBRL Company Facts into versioned canonical financial facts with periods, units, concepts, mapping methods, and provenance. Use when a user asks to standardize statements, import Company Facts, update historical financials, or review unmapped XBRL concepts.
---

# Normalize Financials

Apply the versioned mapping registry and store only facts that pass deterministic checks.

## Workflow

1. Confirm the company is initialized and the input is a preserved or explicitly supplied SEC Company Facts JSON payload.
2. Inspect `config/metric-mappings.yaml` and note its mapping version.
3. Run the offline/reproducible normalization entry point:

   ```bash
   uv run fintel normalize companyfacts TICKER PATH_TO_COMPANYFACTS_JSON --source-uri SOURCE_URI
   ```

4. Review the mapped count, unmapped concepts, rejected records, and audit result.
5. Propose company-specific or canonical mapping changes for ambiguous concepts. Do not silently add them.
6. Re-run normalization after an approved mapping change. The changed mapping version must produce new fact identities.

## Rules

- Preserve original namespace, concept, unit, period, filing date, accession, and frame.
- Treat dimensions as part of fact identity.
- Never invent a missing value or coerce an invalid period.
- Keep unmapped concepts visible for review.
- Do not publish facts if the command exits with the audit-failure status.
- A restatement or amended filing creates a new version linked through supersession; it does not overwrite history.
