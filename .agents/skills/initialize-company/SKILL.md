---
name: initialize-company
description: Create or verify a persistent company workspace and warehouse identity for a U.S. public company. Use when a user asks to initialize coverage, add a company, begin research on a ticker, or repair missing company metadata before SEC ingestion.
---

# Initialize Company

Create durable company state before retrieving or analyzing financial data.

## Workflow

1. Resolve and verify the legal name, ticker, primary exchange, and SEC CIK from an authoritative source.
2. Determine reporting currency, fiscal-year end, and the initial industry schema. Use `general_operating_company` when no reviewed specialization exists.
3. Inspect `companies/{TICKER}/company.yaml`. Do not replace different existing identity data without explicit review.
4. Initialize the warehouse and company:

   ```bash
   uv run fintel db init
   uv run fintel company init TICKER --cik CIK --name "LEGAL NAME" --exchange EXCHANGE
   ```

5. Verify that `company.yaml` and the standard company directories exist.
6. Report resolved identifiers, assumptions, and any unresolved identity conflicts.

## Rules

- Normalize CIK to ten digits in stored metadata.
- Keep the stable internal identifier based on the unpadded numeric CIK.
- Stop when ticker, CIK, or legal entity evidence conflicts.
- Do not retrieve filings as part of initialization; invoke `$ingest-sec` next.
