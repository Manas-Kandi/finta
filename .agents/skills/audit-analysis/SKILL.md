---
name: audit-analysis
description: Audit stored financial facts or a proposed analysis for provenance coverage, duplicate conflicts, period and unit consistency, accounting reconciliation, and publication readiness. Use before publishing reports or models, after normalization, when reproducing outputs, or when a user asks to challenge unsupported financial claims.
---

# Audit Analysis

Run deterministic audit checks and block publication on material errors.

## Workflow

1. Identify the company and exact as-of scope being audited.
2. Run the warehouse audit:

   ```bash
   uv run fintel audit run --ticker TICKER
   ```

   Omit `--ticker` only for an intentional warehouse-wide audit.

3. Verify that every financial fact has a stored source document and provenance record.
4. Review duplicate identities, period alignment, units, mapping version, and accounting-equation results.
5. For a report or model, additionally verify source inventory, methodology, assumptions, limitations, unresolved questions, and reproducibility from stored inputs.
6. Return a concise pass/fail result and enumerate every blocking error. Do not rewrite failing data during the audit.

## Publication gate

- Block on missing provenance, source hash failures, conflicting duplicates, material accounting mismatches, stale current-market claims, or reported/estimated label confusion.
- Treat warnings as explicit limitations requiring disclosure.
- Require human review before replacing previously reviewed history or accepting an ambiguous mapping.
