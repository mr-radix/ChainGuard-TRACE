# Contributing

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
cd web && npm ci --ignore-scripts && cd ..
```

## Running Tests and Linters

```bash
.venv/bin/pytest tests/ -q
.venv/bin/ruff check src/chainguard_trace api tests/unit tests/leakage tests/contract tests/integration tests/regression
.venv/bin/mypy src/chainguard_trace api --ignore-missing-imports
cd web && npm run build
```

## Rules for Changes

- **Guard Tests:** Never remove or weaken tests covering data leakage, evidence schema contracts, provenance, claims sync, copy lint, security, unknown-key rejection, or abstention.
- **Claims and Numbers:** Never edit headline metrics by hand. Regenerate manifests (`scripts/reproduce_all.py`) and derived assets (`scripts/generate_web_claims.py`, `scripts/generate_docs_portal.py`, `scripts/generate_paper.py`).
- **Protocol Amendments:** Append dated amendments to `PROTOCOL.md` before running new experiments.
- **Commit Messages:** Use imperative, specific subjects (e.g., `fix(api): reject unknown keys on score rows`).

## Reporting Problems

Open an issue using `.github/ISSUE_TEMPLATE/` for bugs or questions. For security vulnerabilities or takedown requests, use the private contact in [SECURITY.md](SECURITY.md) or [docs/ethics.md](docs/ethics.md).
