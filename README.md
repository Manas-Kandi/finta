# Financial Intelligence

Repository-centered financial research with immutable sources, versioned facts, deterministic calculations, and publication gates.

The first executable milestone covers company initialization, SEC source preservation, core XBRL normalization, provenance storage, and audit checks. It deliberately starts with U.S. non-financial operating companies.

## Setup

```bash
uv sync --dev
cp .env.example .env
uv run fintel db init
uv run fintel company init NVDA --cik 0001045810 --name "NVIDIA Corporation" --exchange NASDAQ
```

Use a descriptive `SEC_CONTACT` before live SEC retrieval:

```bash
uv run fintel sec ingest NVDA --cik 0001045810
```

## Verification

```bash
uv run pytest
uv run ruff check .
```

See [docs/stage-1.md](docs/stage-1.md) for the milestone boundary and acceptance criteria.
