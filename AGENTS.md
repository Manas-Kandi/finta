# Financial Intelligence Project Rules

## Scope

- Treat this repository as an auditable financial-research system, not a conversational answer store.
- Keep U.S. public non-financial operating companies within the initial product boundary.
- Preserve existing user work and keep changes narrowly tied to the requested workflow.

## Source discipline

- Retain a source record for every external factual claim.
- Prefer regulatory filings and company-published material over summaries.
- Store retrieved bytes before parsing or normalization.
- Record retrieval time, publication or filing time, reporting period, publisher, URI, and content hash.
- Never replace raw data or silently replace a previously stored fact. Create a new version and link it to the superseded record.
- Treat licensed transcripts, estimates, research, and news according to their storage and redistribution terms.

## Financial calculations

- Run material calculations in tested Python or SQL.
- Report units, currency, fiscal period, and sign convention.
- Reconcile statements before publishing a model or report.
- Fail publication when material reconciliation, provenance, period-alignment, or unit checks fail.
- Represent assumptions explicitly; do not hide constants inside formulas.

## Analysis

- Label reported, calculated, estimated, inferred, and analyst-assumption values separately.
- Separate evidence from interpretation and include material counterarguments.
- State data limitations, unresolved conflicts, and assumptions that drive the conclusion.
- Do not provide individualized investment advice or place trades.

## Workflow

- Use project skills for repeatable procedures and Python/SQL for deterministic work.
- Use subagents only for bounded investigations whose inputs and required outputs are explicit.
- Require structured summaries from subagents; do not use agent prose as stored financial truth.
- Run `uv run pytest` and `uv run ruff check .` after code changes when dependencies are available.

## Publication gate

Every published analysis must include an as-of date, source inventory, methodology, assumptions, limitations, unresolved questions, and audit result. Every important number must trace to a stored source or an executable calculation.
