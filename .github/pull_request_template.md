## Summary
Describe the change and why it is needed.

## Checks Run
- [ ] `.venv/bin/pytest tests/ -q`
- [ ] `.venv/bin/ruff check src/chainguard_trace api tests/unit tests/leakage tests/contract tests/integration tests/regression`
- [ ] `.venv/bin/mypy src/chainguard_trace api --ignore-missing-imports`
- [ ] `cd web && npm run build`

## Claims & Docs Impact
- [ ] Claims / manifest numbers unchanged (or regenerated via `scripts/generate_web_claims.py`)
- [ ] Documentation updated where behavior changed
